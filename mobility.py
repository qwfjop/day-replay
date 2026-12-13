"""GPS-only daily budgets and direct journeys between detected stops."""
from collections import Counter, defaultdict
from datetime import timedelta
from bisect import bisect_left, bisect_right

import pandas as pd
import pydeck as pdk
import streamlit as st

MAX_GAP = 600


def summarize(days, visits, names):
    trips, budgets = [], []
    for day in sorted(d for d in days if d is not None):
        # Merge overlapping uploads by timestamp. Never count the same second twice.
        points = {p.timestamp: p.coordinate for segment in days[day]
                  for p in segment if p.kind == "path" and p.timestamp}
        times = sorted(points)
        stays = sorted(visits[day], key=lambda item: item[0].start)
        spent = Counter()
        end = None
        for stop, key in stays:
            start = max(end, stop.start) if end else stop.start
            if start < stop.end:
                spent[names[key]] += (stop.end - start).total_seconds()
            end = max(start, stop.end)
        for (a, origin), (b, target) in zip(stays, stays[1:]):
            if origin == target or a.end >= b.start:
                continue
            interior = times[bisect_right(times, a.end):bisect_left(times, b.start)]
            stamps = [a.end, *interior, b.start]
            if any((y-x).total_seconds() > MAX_GAP for x, y in zip(stamps, stamps[1:])):
                continue
            path = [a.coordinate, *(points[t] for t in interior), b.coordinate]
            trips.append({"출발지": names[origin], "도착지": names[target], "날짜": day,
                          "출발": a.end.strftime("%H:%M"), "도착": b.start.strftime("%H:%M"),
                          "소요 시간(분)": (b.start-a.end).total_seconds()/60,
                          "path": [[lon, lat] for lat, lon in path]})
        moving = 0
        i = 0
        for start, finish in zip(times, times[1:]):
            seconds = (finish-start).total_seconds()
            if seconds > MAX_GAP or points[start] == points[finish]:
                continue
            while i < len(stays) and stays[i][0].end <= start:
                i += 1
            if i == len(stays) or stays[i][0].start >= finish:
                moving += seconds
        dwell = sum(spent.values())
        budgets.append({"날짜": day, "체류": dwell/60, "이동 추정": moving/60,
                        "기록 부족": max(0, 86400-dwell-moving)/60, "places": spent})
    return trips, budgets


def show_trips(trips):
    st.caption("같은 날 연속으로 방문한 두 장소 사이를 비교해요. 중간에 10분 넘게 기록이 끊긴 이동은 제외했어요.")
    if not trips:
        st.info("비교할 이동이 없어요. 체류 시간이나 군집 범위를 조절해 보세요.")
        return
    frame = pd.DataFrame(trips)
    left, right = st.columns(2)
    origin = left.selectbox("출발지", frame["출발지"].value_counts().index.tolist())
    frame = frame[frame["출발지"] == origin]
    target = right.selectbox("도착지", frame["도착지"].value_counts().index.tolist())
    frame = frame[frame["도착지"] == target].reset_index(drop=True)
    minutes = frame["소요 시간(분)"]
    a, b, c = st.columns(3)
    a.metric("이동 횟수", f"{len(frame)}회")
    b.metric("중앙값", f"{minutes.median():.1f}분")
    c.metric("최단 ~ 최장", f"{minutes.min():.1f} ~ {minutes.max():.1f}분")
    if len(frame) >= 10:
        deadline = st.time_input("도착하고 싶은 시각", value=pd.Timestamp("09:00").time())
        if deadline:
            departure = pd.Timestamp.combine(frame.iloc[0]["날짜"], deadline) - timedelta(minutes=minutes.quantile(.9))
            st.write(f"지난 이동 시간의 90백분위수를 기준으로 {departure:%H:%M}에 출발하면 돼요. 실시간 교통은 반영하지 않아요.")
    index = st.selectbox("지도에서 볼 이동", list(frame.index),
                         format_func=lambda i: f"{frame.at[i, '날짜']} · {frame.at[i, '출발']} → {frame.at[i, '도착']}")
    paths = frame["path"].tolist()
    layers = [pdk.Layer("PathLayer", [{"path": p} for p in paths], get_path="path",
                        get_color=[120,130,150,130], width_min_pixels=3),
              pdk.Layer("PathLayer", [{"path": paths[index]}], get_path="path",
                        get_color=[37,99,235], width_min_pixels=5),
              pdk.Layer("ScatterplotLayer", [{"pos": paths[index][0], "rgb": [0,150,80]},
                                              {"pos": paths[index][-1], "rgb": [220,60,40]}],
                        get_position="pos", get_fill_color="rgb", radius_min_pixels=6)]
    view = pdk.data_utils.compute_view([point for path in paths for point in path])
    st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view), height=380)
    st.caption("초록은 출발, 빨강은 도착이에요. 파란 선은 선택한 이동, 회색은 다른 날의 이동이에요. 기록점 사이는 직선으로 이었어요.")
    st.dataframe(frame.drop(columns=["path", "출발지", "도착지"]).round(1), hide_index=True)


def show_budget(budgets):
    if not budgets:
        st.info("시간이 담긴 GPS 기록이 필요해요.")
        return
    frame = pd.DataFrame(budgets).set_index("날짜")
    st.caption("하루 24시간 중 체류지 밖에서 위치가 바뀐 시간은 이동으로 추정해요. 10분 넘는 공백과 기록 전후는 기록 부족으로 남겨요.")
    st.bar_chart(frame.drop(columns="places") / 60, stack=True, y_label="시간")
    day = st.selectbox("하루 자세히 보기", list(frame.index))
    row = frame.loc[day]
    for col, label in zip(st.columns(3), ("체류", "이동 추정", "기록 부족")):
        h, m = divmod(round(row[label]), 60)
        col.metric(label, f"{h}시간 {m}분")
    if row["places"]:
        st.dataframe([{"장소": name, "체류 시간(분)": round(sec/60, 1)}
                      for name, sec in row["places"].most_common()], hide_index=True)
