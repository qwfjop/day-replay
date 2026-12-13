"""GPS-only daily budgets and direct journeys between detected stops."""

import json
from pathlib import Path
from collections import Counter, defaultdict
from datetime import timedelta
from bisect import bisect_left, bisect_right

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
import pydeck as pdk
import streamlit as st

MAX_GAP = 600


def summarize(days, visits, names, transfer_minutes=0):
    trips, budgets = [], []
    for day in sorted(d for d in days if d is not None):
        # Merge overlapping uploads by timestamp. Never count the same second twice.
        points = {
            p.timestamp: p.coordinate
            for segment in days[day]
            for p in segment
            if p.kind == "path" and p.timestamp
        }
        times = sorted(points)
        stays = sorted(visits[day], key=lambda item: item[0].start)
        spent = Counter()
        end = None
        for stop, key in stays:
            start = max(end, stop.start) if end else stop.start
            if start < stop.end:
                spent[names[key]] += (stop.end - start).total_seconds()
            end = max(start, stop.end)
        anchors = [(s, k) for s, k in stays if s.duration_seconds >= transfer_minutes * 60]
        for (a, origin), (b, target) in zip(anchors, anchors[1:]):
            if origin == target or a.end >= b.start:
                continue
            interior = times[bisect_right(times, a.end) : bisect_left(times, b.start)]
            stamps = [a.end, *interior, b.start]
            if any((y - x).total_seconds() > MAX_GAP for x, y in zip(stamps, stamps[1:])):
                continue
            path = [a.coordinate, *(points[t] for t in interior), b.coordinate]
            trips.append(
                {
                    "출발지": names[origin],
                    "도착지": names[target],
                    "날짜": day,
                    "출발": a.end.strftime("%H:%M"),
                    "도착": b.start.strftime("%H:%M"),
                    "소요 시간(분)": (b.start - a.end).total_seconds() / 60,
                    "path": [[lon, lat] for lat, lon in path],
                }
            )
        moving = 0
        i = 0
        for start, finish in zip(times, times[1:]):
            seconds = (finish - start).total_seconds()
            if seconds > MAX_GAP or points[start] == points[finish]:
                continue
            while i < len(stays) and stays[i][0].end <= start:
                i += 1
            if i == len(stays) or stays[i][0].start >= finish:
                moving += seconds
        dwell = sum(spent.values())
        budgets.append(
            {
                "날짜": day,
                "체류": dwell / 60,
                "이동 추정": moving / 60,
                "기록 부족": max(0, 86400 - dwell - moving) / 60,
                "places": spent,
            }
        )
    return trips, budgets


def show_trips(trips):
    st.caption(
        "경유지 연결을 켜면 20분 이상 머문 곳끼리 비교해요. 같은 날 기록 중 10분 넘게 끊긴 이동은 제외했어요."
    )
    if not trips:
        st.info("비교할 이동이 없어요. 체류 시간이나 군집 범위를 조절해 보세요.")
        return
    frame = pd.DataFrame(trips)
    # Lead with a frequent morning trip so transfers can be compared immediately.
    morning = frame[(frame["출발"] >= "05:00") & (frame["출발"] < "11:00")]
    pairs = (morning if len(morning) else frame).value_counts(["출발지", "도착지"])
    start, finish = pairs.index[0]
    left, right = st.columns(2)
    origins = frame["출발지"].value_counts().index.tolist()
    origin = left.selectbox("출발지", origins, index=origins.index(start))
    frame = frame[frame["출발지"] == origin]
    targets = frame["도착지"].value_counts().index.tolist()
    target = right.selectbox("도착지", targets, index=targets.index(finish) if origin == start else 0)
    frame = frame[frame["도착지"] == target].reset_index(drop=True)
    frame["경로"] = route_labels(frame["path"].tolist())
    stats = route_stats(frame)
    stats["가까이 지난 역"] = station_hints(frame)
    st.dataframe(stats.round(1), hide_index=True)
    st.caption(
        "경로별로 절반 이상이 150m 이내를 지난 역 중 다른 경로와 차이가 큰 곳을 표시해요. 승하차 여부는 알 수 없어요. 역 위치 · © OpenStreetMap contributors"
    )
    reliable = stats[stats["횟수"] >= 5]
    if len(reliable) > 1:
        fastest = reliable.loc[reliable["중앙값(분)"].idxmin()]
        stable = reliable.loc[reliable["표준편차(분)"].idxmin()]
        st.write(
            f"5회 이상 이동한 경로 중 중앙값이 가장 짧은 건 {fastest['경로']}({fastest['중앙값(분)']:.1f}분), "
            f"소요 시간 차이가 가장 작은 건 {stable['경로']}(표준편차 {stable['표준편차(분)']:.1f}분)예요."
        )
    st.caption(
        "각 이동을 거리순 32점으로 맞추고 경로 간 제곱평균제곱근 거리 500m를 기준으로 묶었어요. 같은 길을 다른 수단으로 이동하면 한 경로로 보일 수 있어요."
    )
    selected = st.selectbox("비교할 경로", ["전체", *stats["경로"]])
    if selected != "전체":
        frame = frame[frame["경로"] == selected].reset_index(drop=True)
    minutes = frame["소요 시간(분)"]
    st.caption(
        f"선택한 구간에서 총 {minutes.sum()/60:.1f}시간을 보냈어요. 경유지에서 기다린 시간도 포함해요."
    )
    st.bar_chart(frame["출발"].str[:2].value_counts().sort_index(), x_label="출발 시각", y_label="횟수")
    a, b, c = st.columns(3)
    a.metric("이동 횟수", f"{len(frame)}회")
    b.metric("중앙값", f"{minutes.median():.1f}분")
    c.metric("최단 ~ 최장", f"{minutes.min():.1f} ~ {minutes.max():.1f}분")
    if len(frame) >= 10:
        deadline = st.time_input("도착하고 싶은 시각", value=pd.Timestamp("09:00").time())
        if deadline:
            departure = pd.Timestamp.combine(frame.iloc[0]["날짜"], deadline) - timedelta(
                minutes=minutes.quantile(0.9)
            )
            prefix = "전날 " if departure.date() < frame.iloc[0]["날짜"] else ""
            st.write(
                f"지난 이동 시간의 90백분위수로 계산한 출발 시각은 {prefix}{departure:%H:%M}이에요. 실시간 교통은 반영하지 않아요."
            )
    index = st.selectbox(
        "지도에서 볼 이동",
        list(frame.index),
        format_func=lambda i: f"{frame.at[i, '날짜']} · {frame.at[i, '출발']} → {frame.at[i, '도착']}",
    )
    paths = frame["path"].tolist()
    palette = [[236, 127, 36], [0, 151, 135], [169, 93, 195], [165, 95, 60]]
    colors = {name: palette[i % len(palette)] for i, name in enumerate(stats["경로"])}
    layers = [
        pdk.Layer(
            "PathLayer",
            [{"path": p, "rgb": colors[k]} for p, k in zip(paths, frame["경로"])],
            get_path="path",
            get_color="rgb",
            width_min_pixels=3,
        ),
        pdk.Layer(
            "PathLayer",
            [{"path": paths[index]}],
            get_path="path",
            get_color=[37, 99, 235],
            width_min_pixels=5,
        ),
        pdk.Layer(
            "ScatterplotLayer",
            [
                {"pos": paths[index][0], "rgb": [0, 150, 80]},
                {"pos": paths[index][-1], "rgb": [220, 60, 40]},
            ],
            get_position="pos",
            get_fill_color="rgb",
            radius_min_pixels=6,
        ),
    ]
    view = pdk.data_utils.compute_view([point for path in paths for point in path])
    st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view), height=380)
    st.caption(
        "초록은 출발, 빨강은 도착이에요. 파란 선은 선택한 이동, 나머지는 경로별 색으로 표시했어요. 기록점 사이는 직선으로 이었어요."
    )
    st.dataframe(frame.drop(columns=["path", "출발지", "도착지"]).round(1), hide_index=True)


def show_budget(budgets):
    if not budgets:
        st.info("시간이 담긴 GPS 기록이 필요해요.")
        return
    frame = pd.DataFrame(budgets).set_index("날짜")
    st.caption(
        "하루 24시간 중 체류지 밖에서 위치가 바뀐 시간은 이동으로 추정해요. 10분 넘는 공백과 기록 전후는 기록 부족으로 남겨요."
    )
    unit = st.radio("보기", ["일별", "주별", "월별"], horizontal=True)
    groups = period_labels(frame, unit)
    totals = frame.drop(columns="places").groupby(groups).sum()
    st.bar_chart(totals / 60, stack=True, y_label="시간")
    st.caption("선택한 기간 내 기록이 있는 날짜만 합산해요. 표의 단위는 시간이에요.")
    places = pd.DataFrame(list(frame["places"]), index=frame.index).fillna(0) / 3600
    if not places.empty:
        st.dataframe(places.groupby(groups).sum().T.round(2), width="stretch")
    comparison = (
        frame.drop(columns="places")
        .groupby(["주말" if d.weekday() >= 5 else "평일" for d in frame.index])
        .mean()
        / 60
    )
    st.write("하루 평균 시간")
    st.dataframe(comparison.round(2))
    day = st.selectbox("하루 자세히 보기", list(frame.index))
    row = frame.loc[day]
    for col, label in zip(st.columns(3), ("체류", "이동 추정", "기록 부족")):
        h, m = divmod(round(row[label]), 60)
        col.metric(label, f"{h}시간 {m}분")
    if row["places"]:
        st.dataframe(
            [
                {"장소": name, "체류 시간(분)": round(sec / 60, 1)}
                for name, sec in row["places"].most_common()
            ],
            hide_index=True,
        )


def period_labels(frame, unit):
    dates = pd.DatetimeIndex(frame.index)
    if unit == "월별":
        return dates.strftime("%Y-%m")
    if unit == "주별":
        dates = dates.to_period("W").start_time
    return dates.strftime("%Y-%m-%d")


def project(path):
    xy = np.array(path, dtype=float)
    return (xy - xy[0]) * [111320 * np.cos(np.radians(xy[:, 1].mean())), 111320]


def route_labels(paths):
    """Compare absolute routes in a common local metric projection."""
    if len(paths) < 2:
        return ["경로 1"] * len(paths)
    ref = paths[0][0]
    samples = []
    for path in paths:
        xy = project([ref, *path])[1:]
        distances = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
        grid = np.linspace(0, distances[-1], 32)
        samples.append(np.concatenate([np.interp(grid, distances, col) for col in xy.T]))
    labels = AgglomerativeClustering(
        n_clusters=None, linkage="average", distance_threshold=500 * np.sqrt(32)
    ).fit_predict(samples)
    order = {k: i for i, (k, _) in enumerate(Counter(labels).most_common(), 1)}
    return [f"경로 {order[k]}" for k in labels]


def route_stats(frame):
    return (
        frame.groupby("경로")["소요 시간(분)"]
        .agg(
            **{
                "횟수": "size",
                "중앙값(분)": "median",
                "90백분위(분)": lambda x: x.quantile(0.9),
                "표준편차(분)": "std",
            }
        )
        .reset_index()
    )


def show_overview(rows, trips, budgets, visits, names):
    if not budgets or not rows:
        st.info("날짜와 체류 기록이 있는 위치 데이터가 필요해요.")
        return
    data = pd.DataFrame(budgets).set_index("날짜")
    first, last = data.index[0], data.index[-1]
    st.caption(
        f"{first} ~ {last} · 기록 {len(data)}일 · 하루 평균 기록 범위 {100-data['기록 부족'].mean()/14.4:.1f}%"
    )
    longest = max(rows, key=lambda r: r["총 체류 시간 (분)"])
    st.write(
        f"가장 자주 간 곳은 **{rows[0]['장소명']}** ({rows[0]['방문 횟수']}회), "
        f"가장 오래 머문 곳은 **{longest['장소명']}** ({longest['총 체류 시간 (분)']/60:.1f}시간)이에요."
    )
    useful = data[data["기록 부족"] <= 720]
    weekdays = useful.groupby(pd.DatetimeIndex(useful.index).weekday)["이동 추정"].agg(
        ["median", "size"]
    )
    weekdays = weekdays[weekdays["size"] >= 3]
    if len(weekdays) > 1:
        k = weekdays["median"].idxmax()
        st.write(
            f"이동 시간이 가장 긴 요일은 {'월화수목금토일'[k]}요일이에요. "
            f"{int(weekdays.loc[k,'size'])}일 기준 중앙값은 {weekdays.loc[k,'median']:.0f}분이에요."
        )
    if len(useful) >= 7:
        median = useful["이동 추정"].median()
        mad = (useful["이동 추정"] - median).abs().median()
        peak = useful["이동 추정"].idxmax()
        if useful.loc[peak, "이동 추정"] > median + max(30, 3 * mad):
            st.write(
                f"{peak}에는 {useful.loc[peak,'이동 추정']:.0f}분 이동했어요. "
                f"평소 중앙값 {median:.0f}분보다 길어요 ({len(useful)}일 비교)."
            )
    st.caption("요일과 평소 이동 시간은 12시간 이상 기록된 날로 비교해요.")
    if trips:
        repeated = []
        for (a, b), group in pd.DataFrame(trips).groupby(["출발지", "도착지"]):
            if len(group) >= 5:
                repeated.append(
                    {
                        "출발": a,
                        "도착": b,
                        "횟수": len(group),
                        "중앙값(분)": group["소요 시간(분)"].median(),
                        "표준편차(분)": group["소요 시간(분)"].std(),
                    }
                )
        if repeated:
            st.subheader("소요 시간이 일정한 구간")
            st.caption(
                "20분 이상 머문 두 장소 사이를 5번 이상 이동한 경우만 표준편차가 작은 순서로 보여줘요."
            )
            st.dataframe(
                pd.DataFrame(repeated).sort_values("표준편차(분)").head().round(1), hide_index=True
            )
    seen, habits, monthly = set(), defaultdict(set), []
    for month, frame in data.groupby(period_labels(data, "월별")):
        locations, weights = [], []
        before = len(seen)
        for d in frame.index:
            for stop, key in visits[d]:
                seen.add(key)
                locations.append(stop.coordinate[::-1])
                weights.append(stop.duration_seconds)
                habits[(key, d.weekday(), stop.start.hour)].add(d)
        radius = None
        if locations:
            xy = project(locations)
            center = np.average(xy, axis=0, weights=weights)
            radius = np.sqrt(np.average(((xy - center) ** 2).sum(axis=1), weights=weights)) / 1000
        monthly.append(
            {
                "월": month,
                "기록일": len(frame),
                "처음 본 장소": len(seen) - before,
                "생활 반경(km)": radius,
                "하루 평균 이동(분)": frame["이동 추정"].mean(),
                "하루 평균 공백(분)": frame["기록 부족"].mean(),
            }
        )
    st.subheader("월별 생활 반경")
    st.dataframe(pd.DataFrame(monthly).round(2), hide_index=True)
    st.caption(
        "생활 반경은 체류 시간으로 가중한 중심에서 각 장소까지 거리의 제곱평균제곱근이에요. 처음 방문한 곳은 선택 기간 안에서만 세요."
    )
    patterns = sorted(habits.items(), key=lambda x: -len(x[1]))
    shown = [(k, ds) for k, ds in patterns if len(ds) >= 3 and k[2] != 0][:5]
    if shown:
        st.subheader("자주 반복한 방문")
        for (key, weekday, hour), days in shown:
            st.write(f"{'월화수목금토일'[weekday]}요일 {hour}시대 · {names[key]} · {len(days)}일")


def station_hints(frame):
    from scipy.spatial import cKDTree

    stations = json.loads(Path(__file__).with_name("sample_data").joinpath("stations.json").read_text())
    scale = np.array([88400, 111320])
    tree = cKDTree(np.array([row[:2] for row in stations]) * scale)
    rates = {}
    for route, group in frame.groupby("경로"):
        hits = Counter()
        for path in group["path"]:
            matches = tree.query_ball_point(np.array(path[1:-1]).reshape(-1, 2) * scale, 150)
            hits.update({stations[j][2] for nearby in matches for j in nearby})
        rates[route] = {name: count / len(group) for name, count in hits.items()}
    result = []
    for route, freq in rates.items():

        def contrast(name):
            return freq[name] - max((r.get(name, 0) for k, r in rates.items() if k != route), default=0)

        candidates = sorted(n for n in freq if freq[n] >= 0.5 and contrast(n) > 0.25)
        result.append(max(candidates, key=contrast) + "역" if candidates else "—")
    return result
