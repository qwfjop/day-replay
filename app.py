"""Day Replay — Location History Explorer."""

from bisect import bisect_left, bisect_right
import calendar
import csv
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
import hashlib
from html import escape
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from io import BytesIO, StringIO
from itertools import groupby
import json
import math
import os
from pathlib import Path
from threading import Event, Lock, Thread
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from xml.etree.ElementTree import ParseError
from zipfile import ZipFile
from random import Random
from zoneinfo import ZoneInfo

import altair as alt
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException
import pandas as pd
import pydeck as pdk
from scipy.spatial import ConvexHull
import streamlit as st
from resources import RESOURCES



from sklearn.cluster import DBSCAN, HDBSCAN
from collections import Counter, defaultdict
from base64 import b64decode
from functools import lru_cache
import lzma
import numpy as np
from sklearn.cluster import AgglomerativeClustering


@st.cache_resource(show_spinner=False)
def asset(name):
    """Read bundled data in memory. Nothing is extracted to the user's disk."""
    encoded = RESOURCES[name]
    return lzma.decompress(b64decode(encoded))


# Movement prediction
@st.cache_resource(show_spinner=False)
def load_model():
    """모델과 메타데이터를 한 번만 읽는다. 파일이나 xgboost를 쓸 수 없으면 None을 돌려준다."""
    try:
        import xgboost as xgb

        booster = xgb.Booster()
        booster.load_model(bytearray(asset("transport_xgb.json")))
    except Exception:
        return None
    metadata = json.loads(asset("transport_metadata.json"))
    return booster, metadata


@lru_cache(maxsize=1)
def load_metrics():
    return json.loads(asset("transport_metrics.json"))


def haversine_m(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    value = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000.0 * np.arcsin(np.sqrt(np.clip(value, 0.0, 1.0)))


def window_features(points, metadata):
    """(초 단위 시각, 위도, 경도) 목록을 학습 노트북과 같은 1분 창 특징 표로 바꾼다."""
    frame = pd.DataFrame(points, columns=["t", "lat", "lon"]).drop_duplicates("t").sort_values("t")
    if len(frame) < 2:
        return pd.DataFrame()
    t, lat, lon = frame["t"].to_numpy(), frame["lat"].to_numpy(), frame["lon"].to_numpy()

    # 연속한 두 기록점 사이를 한 구간(edge)으로 보고 거리·속도·방향을 계산한다.
    dt = np.diff(t)
    distance = haversine_m(lat[:-1], lon[:-1], lat[1:], lon[1:])
    speed = distance / np.where(dt > 0, dt, np.nan) * 3.6
    y = np.sin(np.radians(lon[1:] - lon[:-1])) * np.cos(np.radians(lat[1:]))
    x = (np.cos(np.radians(lat[:-1])) * np.sin(np.radians(lat[1:]))
         - np.sin(np.radians(lat[:-1])) * np.cos(np.radians(lat[1:])) * np.cos(np.radians(lon[1:] - lon[:-1])))
    edges = pd.DataFrame({
        "mid": t[:-1] + dt / 2,
        "dt": dt,
        "distance": distance,
        "speed": speed,
        "bearing": (np.degrees(np.arctan2(y, x)) + 360.0) % 360.0,
        "start_lat": lat[:-1], "start_lon": lon[:-1], "end_lat": lat[1:], "end_lon": lon[1:],
    })
    max_gap = metadata["maximum_edge_gap_seconds"]
    edges = edges[(edges["dt"] >= 1) & (edges["dt"] <= max_gap)
                  & np.isfinite(edges["speed"]) & (edges["speed"] <= metadata["maximum_edge_speed_kmh"])]
    edges = edges.reset_index(drop=True)
    if edges.empty:
        return pd.DataFrame()

    # 바로 앞 구간과 이어져 있을 때만 가속도와 방향 변화를 구한다.
    prev_dt = edges["mid"].diff()
    continuous = (prev_dt > 0) & (prev_dt <= max_gap)
    edges["accel"] = (edges["speed"].diff().abs() / prev_dt).where(continuous)
    turn = (edges["bearing"].diff() + 180.0) % 360.0 - 180.0
    edges["turn"] = turn.abs().where(continuous)
    edges["window"] = (edges["mid"] // metadata["window_seconds"]).astype(int)

    features = edges.groupby("window").agg(
        speed_mean_kmh=("speed", "mean"),
        speed_median_kmh=("speed", "median"),
        speed_std_kmh=("speed", "std"),
        speed_p90_kmh=("speed", lambda values: values.quantile(0.90)),
        speed_max_kmh=("speed", "max"),
        distance_sum_m=("distance", "sum"),
        duration_s=("dt", "sum"),
        stop_fraction=("speed", lambda values: float((values < 1.0).mean())),
        abs_accel_mean_kmh_s=("accel", "mean"),
        bearing_change_mean_deg=("turn", "mean"),
        n_edges=("speed", "size"),
        first_lat=("start_lat", "first"), first_lon=("start_lon", "first"),
        last_lat=("end_lat", "last"), last_lon=("end_lon", "last"),
    ).reset_index()
    features["straightness"] = (
        haversine_m(features["first_lat"], features["first_lon"], features["last_lat"], features["last_lon"])
        / features["distance_sum_m"].replace(0, np.nan)
    ).clip(0.0, 1.0)
    features = features[(features["n_edges"] >= metadata["minimum_edges_per_window"])
                        & features["straightness"].notna()].copy()
    for column in ["speed_std_kmh", "abs_accel_mean_kmh_s", "bearing_change_mean_deg"]:
        features[column] = features[column].fillna(0.0)
    return features


@lru_cache(maxsize=512)
def predict_windows(points):
    """1분 창마다 (창 시작 초, 기록 시간 초, 예측 이동수단, 이동 거리 m) 목록을 돌려준다. 모델이 없으면 None."""
    loaded = load_model()
    if loaded is None:
        return None
    booster, metadata = loaded
    features = window_features(points, metadata)
    if features.empty:
        return ()

    import xgboost as xgb

    columns = metadata["feature_columns_in_order"]
    matrix = xgb.DMatrix(features[columns].to_numpy(dtype=float), feature_names=columns)
    class_ids = booster.predict(matrix).argmax(axis=1)
    names = [metadata["class_id_to_name"][str(class_id)] for class_id in class_ids]
    starts = features["window"] * metadata["window_seconds"]
    return tuple(zip(starts.tolist(), features["duration_s"].tolist(), names, features["distance_sum_m"].tolist()))


# Visits, trips and time budgets
MAX_GAP = 600


def summarize(days, visits, names, transfer_minutes=0, intervals=None):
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
                if intervals is not None:
                    intervals.append((start, stop.end, key))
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
                if intervals is not None:
                    intervals.append((start, finish, None))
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


def duration_text(minutes):
    hours, mins = divmod(round(minutes), 60)
    return f"{hours}시간 {mins}분" if hours else f"{mins}분"


def compare_alternative(frame, reliable):
    if len(reliable) < 2:
        st.caption("경로가 두 개 이상이고 각각 5번 이상 이동하면 예상 시간 차이를 계산해요.")
        return
    options = reliable.sort_values("중앙값(분)", ascending=False)["경로"].tolist()
    with st.expander("다른 경로를 탔다면?", expanded=True):
        a, b = st.columns(2)
        origin = a.selectbox("기존 경로", options)
        other = b.selectbox("대체 경로", [x for x in options if x != origin][::-1])
        data = frame.assign(주말=frame["날짜"].map(lambda d:d.weekday()>=5),
                            시간대=frame["출발"].str[:2].astype(int)//4)
        first = data[data["경로"] == origin]
        second = data[data["경로"] == other]
        col = "소요 시간(분)"
        for fields in [["주말","시간대"],["주말"],[]]:
            if fields:
                groups = second.groupby(fields)[col]
                medians = groups.median()[groups.size()>=5]
                sample = first.join(medians.rename("대체"), on=fields).dropna(subset=["대체"])
            else:
                sample = first.assign(대체=second[col].median())
            if len(sample)>=5:
                break
        delta = sample[col]-sample["대체"]
        days = (max(frame["날짜"])-min(frame["날짜"])).days+1
        total = delta.sum()
        direction = "절약" if total>=0 else "추가"
        st.metric(f"{len(sample)}회 예상 {direction} 시간",duration_text(abs(total)))
        basis = ["전체", "평일·주말별", "평일·주말과 4시간대별"][len(fields)]
        st.caption(f"{min(frame['날짜'])} ~ {max(frame['날짜'])} · {basis} 대체 경로 중앙값 적용 · 기존 {len(first)}회 중 {len(sample)}회 비교")
        st.write(f"한 번당 차이의 중간 50%는 {delta.quantile(.25):+.1f} ~ {delta.quantile(.75):+.1f}분이에요. 양수는 절약한 시간이에요.")
        if days>=28:
            st.caption(f"같은 이동 빈도와 시간 차이를 가정하면 30일에 {duration_text(abs(total)*30/days)}, 1년에 {duration_text(abs(total)*365/days)} {direction}하는 셈이에요.")


def departure_plan(frame, minutes):
    if len(frame)<10:
        st.caption("선택한 경로에 이동 기록이 10개 이상이면 출발 시각을 계산해요.")
        return
    deadline = st.time_input("도착 목표",value=pd.Timestamp("09:00").time())
    options = {"평소처럼":.5,"여유 있게":.8,"충분히 여유 있게":.9}
    choice = st.radio("시간 여유",list(options),index=1,horizontal=True)
    allowance = math.ceil(minutes.quantile(options[choice]))
    departure = pd.Timestamp.combine(frame.iloc[0]["날짜"],deadline)-timedelta(minutes=allowance)
    prefix = "전날 " if departure.date()<frame.iloc[0]["날짜"] else ""
    st.metric("추천 출발 시각",f"{prefix}{departure:%H:%M}")
    st.caption(f"과거 소요 시간의 {options[choice]:.0%} 지점 · {allowance}분 안에 도착한 기록 {(minutes<=allowance).sum()}/{len(minutes)}회 ({(minutes<=allowance).mean():.0%}) · 실시간 교통 제외")
    st.bar_chart(frame["도착"].str[:2].value_counts().sort_index(),x_label="실제 도착 시각",y_label="횟수")


def weekly_heatmap(intervals, days, names):
    if not intervals:
        return
    st.subheader("요일과 시간대별 생활 패턴")
    choices = {"이동":None,"기록 부족":"gap",**{v:k for k,v in names.items()}}
    selected = choices[st.selectbox("살펴볼 시간", list(choices))]
    totals = Counter()
    counts = Counter(d.weekday() for d in days if d is not None)
    for start, finish, key in intervals:
        if selected != "gap" and key != selected:
            continue
        while start<finish:
            end = min(finish,start.replace(minute=0,second=0,microsecond=0)+timedelta(hours=1))
            totals[start.weekday(),start.hour]+=(end-start).total_seconds()/60
            start=end
    rows=[]
    for weekday,n in sorted(counts.items()):
        for hour in range(24):
            value=totals[weekday,hour]/n
            rows.append({"요일":"월화수목금토일"[weekday],"시각":hour,"평균 분":round(60-value if selected=="gap" else value,1),"기록일":n})
    chart=alt.Chart(pd.DataFrame(rows)).mark_rect(cornerRadius=2).encode(
        x=alt.X("시각:O",axis=alt.Axis(labelAngle=0)),y=alt.Y("요일:N",sort=list("월화수목금토일")),
        color=alt.Color("평균 분:Q",scale=alt.Scale(domain=[0,60],scheme="tealblues")),
        tooltip=["요일","시각","평균 분","기록일"])
    st.altair_chart(chart.properties(height=190),width="stretch")
    st.caption("선택 기간의 요일별 기록일 수로 나눈 평균이에요. 한 시간에 최대 60분까지 표시해요.")


@st.cache_data(ttl=86400,show_spinner=False)
def rainfall(lat,lon,start,end):
    params=urlencode(dict(latitude=lat,longitude=lon,start_date=start,end_date=end,
                          daily="precipitation_sum",timezone="Asia/Seoul"))
    with urlopen("https://archive-api.open-meteo.com/v1/archive?"+params,timeout=4) as response:
        data=json.load(response)["daily"]
    return dict(zip(data["time"],data["precipitation_sum"]))


def weather_panel(frame):
    with st.expander("비가 온 날은 더 오래 걸렸을까?"):
        st.caption("출발 지역의 일 강수량 기준 · [Open-Meteo](https://open-meteo.com/) · CC BY 4.0 · 샘플은 가상 이동이라 실제 날씨와의 관계를 해석하기 어려워요.")
        if not st.checkbox("출발지 평균 좌표(소수점 한 자리)와 기간을 Open-Meteo로 보내 조회",key="weather-"+dataset_key()):
            return
        if frame["날짜"].nunique()<10:
            st.info("서로 다른 날짜가 10일 이상 필요해요.")
            return
        daily=frame.groupby("날짜")["소요 시간(분)"].median()
        lon,lat=np.mean([p[0] for p in frame.path],axis=0).round(1)
        try:
            rain=rainfall(float(lat),float(lon),min(daily.index),max(daily.index))
        except (OSError,ValueError,KeyError,TypeError,HTTPException):
            st.info("날씨 기록을 가져올 수 없어요. 날짜와 네트워크 연결을 확인해 주세요.")
            return
        values=pd.Series([rain.get(d.isoformat()) for d in daily.index],index=daily.index,dtype=float)
        wet,dry=daily[values>=1],daily[values<1]
        if min(len(wet),len(dry))<5:
            st.info(f"하루 강수량 1mm 이상 {len(wet)}일, 미만 {len(dry)}일이에요. 각각 5일 이상이면 비교해요.")
            return
        st.write(f"일별 소요 시간 중앙값 · 1mm 이상 {len(wet)}일 {wet.median():.1f}분 · 1mm 미만 {len(dry)}일 {dry.median():.1f}분")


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

    left_col, right_col = st.columns([1.05, 1.35], gap="medium")
    with left_col:
        left, right = st.columns(2)
        origins = frame["출발지"].value_counts().index.tolist()
        origin = left.selectbox("출발지", origins, index=origins.index(start))
        frame = frame[frame["출발지"] == origin]
        targets = frame["도착지"].value_counts().index.tolist()
        target = right.selectbox("도착지", targets, index=targets.index(finish) if origin == start else 0)
        frame = frame[frame["도착지"] == target].reset_index(drop=True)
        threshold = st.slider("같은 경로로 묶을 거리 (m)",100,1500,500,50,help="값이 작을수록 작은 우회도 다른 경로로 구분해요.")
        frame["경로"] = route_labels(frame["path"].tolist(),threshold)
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
        with st.expander("경로는 어떻게 구분하나요?"):
            st.write(f"각 이동을 거리순으로 32점에 맞춰요. 대응하는 점 사이 거리의 제곱평균제곱근을 구하고, 그룹 간 평균 거리가 {threshold}m 미만인 가까운 경로부터 합쳐요. 교통수단이 달라도 이동 경로가 비슷하면 함께 묶여요.")
        compare_alternative(frame,reliable)
        selection_key = f"route-choice-{dataset_key()}-{origin}-{target}-{threshold}"
        selected = st.selectbox("비교할 경로", ["전체", *stats["경로"]], key=selection_key)
        if selected != "전체":
            frame = frame[frame["경로"] == selected].reset_index(drop=True)
        minutes = frame["소요 시간(분)"]
        st.caption(
            f"선택한 구간에서 총 {minutes.sum()/60:.1f}시간을 보냈어요. 경유지에서 기다린 시간도 포함해요."
        )
        a, b, c = st.columns(3)
        a.metric("이동 횟수", f"{len(frame)}회")
        b.metric("중앙값", f"{minutes.median():.1f}분")
        c.metric("최단 ~ 최장", f"{minutes.min():.1f} ~ {minutes.max():.1f}분")
        departure_plan(frame,minutes)
        weather_panel(frame)
        representative = int((minutes-minutes.median()).abs().idxmin())
        index = st.selectbox(
            "지도에서 볼 이동", index=representative, help="처음에는 소요 시간이 중앙값에 가장 가까운 이동을 보여줘요.",
            options=list(frame.index),
            format_func=lambda i: f"{frame.at[i, '날짜']} · {frame.at[i, '출발']} → {frame.at[i, '도착']}",
        )

    with right_col:
        st.subheader("이동 경로 지도")
        paths = frame["path"].tolist()
        palette = [[236, 127, 36], [0, 151, 135], [169, 93, 195], [165, 95, 60]]
        colors = {name: palette[i % len(palette)] for i, name in enumerate(stats["경로"])}
        layers = [
            pdk.Layer(
                "PathLayer",
                [{"path": p, "rgb": colors[k], "route": k} for p, k in zip(paths, frame["경로"])],
                id="routes", pickable=True,
                get_path="path",
                get_color="rgb",
                width_min_pixels=3,
            ),
            pdk.Layer(
                "PathLayer",
                [{"path": paths[index]}], id="active-path",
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
                id="endpoints", get_position="pos",
                get_fill_color="rgb",
                radius_min_pixels=6,
            ),
        ]
        view = pdk.data_utils.compute_view([point for path in paths for point in path], view_proportion=0.88)
        map_key = f"route-map-{selection_key}-{selected}"
        def choose_path():
            picked = st.session_state[map_key]["selection"]["objects"].get("routes", [])
            if picked:
                st.session_state[selection_key] = picked[0]["route"]

        st.pydeck_chart(
            pdk.Deck(
                layers=layers,
                initial_view_state=view,
                map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
            ),
            height=640, key=map_key, on_select=choose_path, selection_mode="single-object",
        )
        st.caption(
            "지도의 선을 누르면 해당 경로를 골라 볼 수 있어요. 초록은 출발, 빨강은 도착이에요. 파란 선은 선택한 이동, 나머지는 경로별 색으로 표시했어요. 위치 사이는 직선으로 이었어요."
        )

    st.bar_chart(frame["출발"].str[:2].value_counts().sort_index(), x_label="출발 시각", y_label="횟수")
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


def route_labels(paths, threshold=500):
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
        n_clusters=None, linkage="average", distance_threshold=threshold * np.sqrt(32)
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
        a,b = st.columns(2)
        a.metric("장소 간 이동 시간",duration_text(sum(t["소요 시간(분)"] for t in trips)))
        b.metric("이동 횟수",f"{len(trips)}회")
        st.caption("20분 이상 머문 장소 사이의 이동과 경유 시간을 합산했어요.")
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
        "생활 반경은 체류 시간으로 가중한 중심에서 각 장소까지 거리의 제곱평균제곱근(RMS)이에요. 처음 방문한 곳은 선택 기간 안에서만 세요."
        if is_tech_mode()
        else "생활 반경은 주로 머무는 중심에서 얼마나 넓게 활동하는지 나타내는 평균 거리예요. 처음 방문한 곳은 선택한 기간 안에서만 세요."
    )
    patterns = sorted(habits.items(), key=lambda x: -len(x[1]))
    shown = [(k, ds) for k, ds in patterns if len(ds) >= 3 and k[2] != 0][:5]
    if shown:
        st.subheader("자주 반복한 방문")
        for (key, weekday, hour), days in shown:
            st.write(f"{'월화수목금토일'[weekday]}요일 {hour}시대 · {names[key]} · {len(days)}일")


def station_hints(frame):
    from scipy.spatial import cKDTree

    stations = json.loads(asset("stations.json"))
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


# ---------------------------------------------------------------------------
# Data Models, GPX Parsing & Analytics
# ---------------------------------------------------------------------------

SEOUL = ZoneInfo("Asia/Seoul")
EARTH_RADIUS_M = 6371000.0
MAX_VALID_SPEED_KMH = 150.0
NOMINATIM_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"
NOMINATIM_POLICY_URL = "https://operations.osmfoundation.org/policies/nominatim/"
PUBLIC_NOMINATIM_STOP_LIMIT = 10
KAKAO_COORD2ADDRESS_URL = "https://dapi.kakao.com/v2/local/geo/coord2address.json"
KAKAO_PROVIDER = "카카오맵"
OSM_PROVIDER = "OpenStreetMap (Nominatim)"


GOOGLE_TRANSPORT = {
    "WALKING": "Walking", "RUNNING": "Running", "CYCLING": "Cycling",
    "IN_PASSENGER_VEHICLE": "Car", "IN_CAR": "Car", "DRIVING": "Car",
    "IN_BUS": "Bus", "IN_TRAIN": "Train", "IN_SUBWAY": "Subway",
    "IN_TRAM": "Tram", "IN_FERRY": "Ferry", "SAILING": "Ferry",
    "FLYING": "Flight", "IN_MOTORCYCLE": "Motorcycle", "MOTORCYCLING": "Motorcycle",
    "IN_VEHICLE": "Transit", "IN_TRANSIT": "Transit",
}

TRANSPORT_LABELS = {
    "Walking": "🚶 도보", "Running": "🏃 달리기", "Cycling": "🚲 자전거",
    "Car": "🚗 자동차", "Transit": "🚗 차량 이동", "Bus": "🚌 버스", "Train": "🚆 기차",
    "Subway": "🚇 지하철", "Tram": "🚋 트램", "Ferry": "⛴️ 선박", "Flight": "✈️ 비행기",
    "Motorcycle": "🏍️ 오토바이",
}


@dataclass(frozen=True)
class TrackPoint:
    coordinate: tuple[float, float]
    timestamp: datetime | None
    elevation: float | None = None
    kind: str = "path"
    visit_start: datetime | None = None
    transport: str = ""
    sample: bool = False


@dataclass(frozen=True)
class Stop:
    start: datetime
    end: datetime
    duration_seconds: float
    coordinate: tuple[float, float]
    point_count: int
    visit_start: datetime | None = None
    samples: tuple = ()


@dataclass(frozen=True)
class ResolvedPlace:
    name: str
    commons_title: str = ""
    wikidata_id: str = ""
    region: str = ""


@dataclass(frozen=True)
class DayStats:
    distance_km: float
    elapsed_seconds: float
    moving_seconds: float
    stopped_seconds: float
    avg_moving_kmh: float
    max_speed_kmh: float
    mode_minutes: dict[str, float]
    legs: dict
    stops: list[Stop]


def local_time(timestamp):
    if timestamp.tzinfo is None:
        return timestamp.replace(tzinfo=SEOUL)
    return timestamp.astimezone(SEOUL)


def read_track(data):
    root = ElementTree.fromstring(data)
    if root.tag.rsplit("}", 1)[-1] != "gpx":
        raise ValueError("GPX 형식의 파일을 선택하세요.")
    segments = []
    for segment in root.findall("./{*}trk/{*}trkseg"):
        points = []
        for node in segment.findall("./{*}trkpt"):
            try:
                lat, lon = float(node.attrib["lat"]), float(node.attrib["lon"])
            except (KeyError, ValueError):
                continue
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                continue
            stamp = node.findtext("{*}time", "").strip()
            if stamp.endswith("Z"):
                stamp = stamp[:-1] + "+00:00"
            try:
                timestamp = local_time(datetime.fromisoformat(stamp)) if stamp else None
            except ValueError:
                timestamp = None
            ele_text = node.findtext("{*}ele", "").strip()
            try:
                elevation = float(ele_text) if ele_text else None
            except ValueError:
                elevation = None
            points.append(TrackPoint((lat, lon), timestamp, elevation))
        if points:
            segments.append(points)
    if not segments:
        raise ValueError("GPX 파일에서 위치 기록을 찾지 못했습니다.")
    return segments


def split_route(segments):
    days: dict[date | None, list[list[TrackPoint]]] = {}
    for segment in segments:
        for day, points in groupby(segment, key=lambda point: day_of(point.timestamp)):
            days.setdefault(day, []).append(list(points))
    return days


def day_of(timestamp):
    return timestamp.date() if timestamp is not None else None


def load_day(uploaded_files):
    tracks, errors = [], []
    if not uploaded_files:
        return tracks, errors

    if isinstance(uploaded_files, tuple) and len(uploaded_files) == 2 and isinstance(uploaded_files[0], str):
        files = [uploaded_files]
    else:
        files = list(uploaded_files)

    for name, data in files:
        try:
            reader = read_google_timeline if Path(name).suffix.lower() == ".json" else read_track
            tracks.extend(reader(data))
        except (UnicodeDecodeError, json.JSONDecodeError):
            errors.append(f"{name} · JSON 파일을 읽을 수 없습니다.")
        except ValueError as error:
            errors.append(f"{name} · {error}")
        except (ParseError, DefusedXmlException):
            errors.append(f"{name} · GPX 파일을 읽을 수 없습니다.")

    unique = list(dict.fromkeys(tuple(segment) for segment in tracks))
    latest = datetime.max.replace(tzinfo=SEOUL)
    unique.sort(key=lambda segment: next((point.timestamp for point in segment if point.timestamp), latest))
    return [list(segment) for segment in unique], errors


def google_time(value):
    if not isinstance(value, str):
        return None
    try:
        return local_time(datetime.fromisoformat(value.replace("Z", "+00:00")))
    except (ValueError, OverflowError):
        return None


def google_coordinate(value):
    if isinstance(value, dict):
        value = value.get("latLng")
    if not isinstance(value, str):
        return None
    try:
        latitude, longitude = (float(part.strip()) for part in value.removeprefix("geo:").replace("°", "").split(","))
    except ValueError:
        return None
    if -90 <= latitude <= 90 and -180 <= longitude <= 180:
        return latitude, longitude
    return None


def read_google_timeline(data):
    payload = json.loads(data.decode("utf-8-sig"))
    records = payload.get("semanticSegments") if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise ValueError("Google 지도 앱에서 내보낸 타임라인 JSON을 선택하세요.")

    paths, visits, activities = [], [], []
    transport_intervals = []
    seen_points = set()
    for record in records:
        if not isinstance(record, dict):
            continue
        start, end = google_time(record.get("startTime")), google_time(record.get("endTime"))
        path = []
        raw_path = record.get("timelinePath")
        if isinstance(raw_path, list):
            for item in raw_path:
                if not isinstance(item, dict):
                    continue
                coordinate = google_coordinate(item.get("point"))
                when = google_time(item.get("time"))
                if when is None and start is not None:
                    try:
                        when = start + timedelta(minutes=float(item["durationMinutesOffsetFromStartTime"]))
                    except (KeyError, ValueError, TypeError, OverflowError):
                        pass
                if coordinate and when is not None:
                    point = TrackPoint(coordinate, when)
                    if point not in seen_points:
                        seen_points.add(point)
                        path.append(point)
        if path:
            paths.append(sorted(path, key=lambda point: point.timestamp))

        visit = record.get("visit")
        if isinstance(visit, dict) and start and end and start <= end:
            candidate = visit.get("topCandidate")
            coordinate = google_coordinate(candidate.get("placeLocation")) if isinstance(candidate, dict) else None
            if coordinate:
                part_start = start
                while part_start.date() < end.date():
                    midnight = datetime.combine(part_start.date() + timedelta(days=1), datetime.min.time(), SEOUL)
                    last = midnight - timedelta(microseconds=1)
                    visits.append([TrackPoint(coordinate, part_start, kind="visit", visit_start=start), TrackPoint(coordinate, last, kind="visit", visit_start=start)])
                    part_start = midnight
                if part_start < end or part_start == start:
                    visits.append([TrackPoint(coordinate, part_start, kind="visit", visit_start=start), TrackPoint(coordinate, end, kind="visit", visit_start=start)])

        activity = record.get("activity")
        if isinstance(activity, dict) and start and end and start <= end:
            candidate = activity.get("topCandidate")
            activity_type = candidate.get("type") if isinstance(candidate, dict) else activity.get("type")
            transport = GOOGLE_TRANSPORT.get(activity_type.upper(), "") if isinstance(activity_type, str) else ""
            if transport:
                transport_intervals.append((start, end, transport))
            endpoints = [
                TrackPoint(coordinate, when, kind="activity", transport=transport)
                for coordinate, when in (
                    (google_coordinate(activity.get("start")), start),
                    (google_coordinate(activity.get("end")), end),
                )
                if coordinate
            ]
            if endpoints:
                activities.append(endpoints)

    if transport_intervals:
        transport_intervals.sort()
        starts = [interval[0] for interval in transport_intervals]
        for path in paths:
            for index in range(1, len(path)):
                first, last = path[index - 1], path[index]
                interval_index = bisect_right(starts, first.timestamp) - 1
                if interval_index >= 0:
                    _, end, transport = transport_intervals[interval_index]
                    if first.timestamp < last.timestamp <= end:
                        path[index] = replace(last, transport=transport)

    logged = sorted((point for path in paths for point in path), key=lambda point: point.timestamp)
    path_times = [point.timestamp for point in logged]
    for activity in activities:
        uncovered = []
        for point in activity:
            index = bisect_left(path_times, point.timestamp)
            nearby = logged[max(0, index - 1):index + 1]
            if not any(
                abs((other.timestamp - point.timestamp).total_seconds()) <= 120
                and haversine_meters(other.coordinate, point.coordinate) <= 30
                for other in nearby
            ):
                uncovered.append(point)
        if uncovered:
            paths.append(uncovered)

    segments = paths + visits
    if not segments:
        raise ValueError("Google 타임라인에서 유효한 위치 기록을 찾지 못했습니다.")
    return segments


def search_area(route_days, vertices):
    if not isinstance(vertices, list) or not 3 <= len(vertices) <= 100:
        raise ValueError("영역에는 꼭짓점이 3개 이상 필요합니다.")
    polygon = []
    for point in vertices:
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError("영역 좌표를 확인하세요.")
        try:
            lat, lon = map(float, point)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError("영역 좌표를 확인하세요.") from error
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("영역 좌표를 확인하세요.")
        polygon.append((lat, lon))
    edges = list(zip(polygon, polygon[1:] + polygon[:1]))
    if abs(sum((ax - polygon[0][0]) * (by - polygon[0][1]) - (bx - polygon[0][0]) * (ay - polygon[0][1])
               for (ax, ay), (bx, by) in edges)) < 1e-14:
        raise ValueError("너비와 높이가 있는 영역을 그려 주세요.")

    def contains(coordinate):
        lat, lon = coordinate
        inside = False
        for (a_lat, a_lon), (b_lat, b_lon) in edges:
            cross = (lat - a_lat) * (b_lon - a_lon) - (lon - a_lon) * (b_lat - a_lat)
            if abs(cross) < 1e-12 and min(a_lat, b_lat) <= lat <= max(a_lat, b_lat) and min(a_lon, b_lon) <= lon <= max(a_lon, b_lon):
                return True
            if (a_lat > lat) != (b_lat > lat):
                crossing = a_lon + (b_lon - a_lon) * (lat - a_lat) / (b_lat - a_lat)
                if lon < crossing:
                    inside = not inside
        return inside

    rows = []
    for day in sorted(day for day in route_days if day is not None):
        points = sorted(
            {point for segment in route_days[day] for point in segment if point.timestamp and contains(point.coordinate)},
            key=lambda point: (point.timestamp, point.coordinate),
        )
        if points:
            rows.append({"day": day, "start": points[0].timestamp, "end": points[-1].timestamp,
                         "count": len(points), "coordinates": list(dict.fromkeys(point.coordinate for point in points))})
    return rows


def haversine_meters(coord1, coord2):
    lat1, lon1 = map(math.radians, coord1)
    lat2, lon2 = map(math.radians, coord2)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def detect_stops(segments, max_radius_m=30.0, min_duration_s=120.0):
    stops, explicit_visits = [], []
    for segment in segments:
        if segment[0].kind == "visit":
            visit = _cluster_to_stop(segment, 0)
            if visit is not None:
                explicit_visits.append(visit)
            continue
        if segment[0].kind == "activity":
            continue
        timed = [point for point in segment if point.timestamp is not None]
        if len(timed) < 2:
            continue
        cluster = [timed[0]]
        for point in timed[1:]:
            if (0 <= (point.timestamp - cluster[-1].timestamp).total_seconds() <= MAX_GAP
                    and haversine_meters(cluster[0].coordinate, point.coordinate) <= max_radius_m):
                cluster.append(point)
            else:
                stop = _cluster_to_stop(cluster, min_duration_s)
                if stop is not None:
                    stops.append(stop)
                cluster = [point]
        stop = _cluster_to_stop(cluster, min_duration_s)
        if stop is not None:
            stops.append(stop)
    stops.sort(key=lambda stop: stop.start)
    stops = [
        stop for stop in stops
        if not any(stop.start < visit.end and visit.start < stop.end
                   and haversine_meters(stop.coordinate, visit.coordinate) <= max_radius_m
                   for visit in explicit_visits)
    ]
    return sorted(stops + explicit_visits, key=lambda stop: stop.start)


def _cluster_to_stop(cluster, min_duration_s):
    if len(cluster) < 2:
        return None
    duration = (cluster[-1].timestamp - cluster[0].timestamp).total_seconds()
    if duration < min_duration_s:
        return None
    avg_lat = sum(point.coordinate[0] for point in cluster) / len(cluster)
    avg_lon = sum(point.coordinate[1] for point in cluster) / len(cluster)
    # Keep at most five real observations nearest evenly spaced times.
    from bisect import bisect_left
    stamps = [point.timestamp for point in cluster]
    samples = []
    for i in range(min(5, len(cluster))):
        target = stamps[0] + (stamps[-1] - stamps[0]) * i / (min(5, len(cluster)) - 1)
        j = bisect_left(stamps, target)
        if j and target - stamps[j-1] < stamps[j] - target:
            j -= 1
        samples.append(tuple(round(value, 5) for value in cluster[j].coordinate))
    return Stop(
        samples=tuple(dict.fromkeys(samples)),
        start=cluster[0].timestamp,
        end=cluster[-1].timestamp,
        duration_seconds=duration,
        coordinate=(avg_lat, avg_lon),
        point_count=len(cluster),
        visit_start=cluster[0].visit_start,
    )


MODE_COLORS = {
    "Walking": "#2f9e44", "Running": "#e8590c", "Cycling": "#1098ad", "Car": "#e03131",
    "Bus": "#f08c00", "Subway": "#7048e8", "Train": "#1c7ed6",
}
MIN_LEG_SECONDS = 180
MAX_LEG_GAP_SECONDS = 120


@dataclass(frozen=True)
class Leg:
    start: datetime
    end: datetime
    mode: str
    moving_seconds: float
    distance_m: float
    coords: tuple

    @property
    def speed_kmh(self):
        return self.distance_m / self.moving_seconds * 3.6 if self.moving_seconds > 0 else 0.0

    @property
    def label(self):
        return TRANSPORT_LABELS.get(self.mode, "❔ 이동수단 미상")


def prediction_points(segment):
    timed = [p for p in segment if p.timestamp is not None]
    result = []
    for i, point in enumerate(timed):
        result.append((point.timestamp.timestamp(), *point.coordinate))
        if not point.sample or i+1 == len(timed):
            continue
        next_point = timed[i+1]
        seconds = (next_point.timestamp-point.timestamp).total_seconds()
        if 15 < seconds <= MAX_GAP and haversine_meters(point.coordinate,next_point.coordinate)>=20:
            for step in range(15,int(seconds),15):
                xy = [a+(b-a)*step/seconds for a,b in zip(point.coordinate,next_point.coordinate)]
                result.append((point.timestamp.timestamp()+step,*xy))
    return tuple(result)


def segment_legs(segment, stops=()):
    """경로를 1분마다 AI로 예측하고, 같은 이동수단이 이어지는 시간을 한 이동 구간으로 묶는다."""
    samples = prediction_points(segment)
    timed = [TrackPoint((lat,lon), datetime.fromtimestamp(t, SEOUL)) for t,lat,lon in samples]
    windows = predict_windows(samples)
    if not windows:
        return []

    # 체류 지점에 머문 시간과 겹치는 1분 창은 이동이 아니므로 뺀다.
    stays = [(stop.start.timestamp(), stop.end.timestamp()) for stop in stops]
    rows = [row for row in windows if not any(lo < row[0] + 60 and row[0] < hi for lo, hi in stays)]

    def join(legs, row, keep_mode=False):
        start, moving, mode, distance = row["start"], row["moving"], row["mode"], row["distance"]
        last = legs[-1] if legs else None
        if last and start - last["end"] <= MAX_LEG_GAP_SECONDS and (keep_mode or last["mode"] == mode):
            last["end"] = row["end"]
            last["moving"] += moving
            last["distance"] += distance
        else:
            legs.append(dict(row))

    merged = []
    for start, moving, mode, distance in rows:
        join(merged, {"start": start, "end": start + 60, "mode": mode, "moving": moving, "distance": distance})
    # 3분보다 짧게 끊긴 예측은 흔들림인 경우가 많아 바로 앞 구간에 붙인 뒤, 같은 수단끼리 다시 합친다.
    smoothed = []
    for leg in merged:
        join(smoothed, leg, keep_mode=leg["end"] - leg["start"] < MIN_LEG_SECONDS)
    final = []
    for leg in smoothed:
        join(final, leg)

    legs = []
    for leg in final:
        points = [point for point in timed if leg["start"] <= point.timestamp.timestamp() <= leg["end"]]
        if len(points) < 2:
            continue
        legs.append(Leg(points[0].timestamp, points[-1].timestamp, leg["mode"], leg["moving"],
                        leg["distance"], tuple(point.coordinate for point in points)))
    return legs


def day_legs(segments, stops):
    """날짜의 경로 구간마다 이동 구간 목록을 만든다. {경로 번호: [Leg, ...]}"""
    return {index: segment_legs(segment, stops) for index, segment in enumerate(segments) if segment[0].kind == "path"}


def flat_legs(stats):
    """경로 순서대로 모든 이동 구간을 한 줄로 늘어놓는다."""
    return [leg for index in sorted(stats.legs) for leg in stats.legs[index]]


def mode_label(mode):
    return "⏸ 정지" if mode == "Stopped" else TRANSPORT_LABELS.get(mode, "❔ 이동수단 미상")


def segment_transport(segment):
    if segment[0].kind == "activity" or len(segment) == 1:
        return TRANSPORT_LABELS.get(segment[-1].transport, "❔ 이동수단 미상")
    seconds = {}
    for leg in segment_legs(segment):
        seconds[leg.mode] = seconds.get(leg.mode, 0.0) + leg.moving_seconds
    if not seconds:
        # 기록점이 드문 구글 경로는 AI가 예측하지 못하므로 구글이 기록한 이동수단을 보인다.
        recorded = [point.transport for point in segment if point.transport]
        if recorded:
            return TRANSPORT_LABELS.get(max(set(recorded), key=recorded.count), "❔ 이동수단 미상")
        return "❔ 이동수단 미상"
    mode = max(seconds, key=seconds.get)
    if seconds[mode] < sum(seconds.values()) * 0.7:
        return "🔀 혼합 이동"
    return TRANSPORT_LABELS[mode]


def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def analyze_day(segments, stop_radius_m=30.0, stop_min_minutes=2.0):
    distance_m = 0.0
    moving_seconds = 0.0
    stopped_seconds = 0.0
    max_speed_kmh = 0.0
    all_times = []
    explicit_stays = merge_intervals(
        (segment[0].timestamp, segment[-1].timestamp)
        for segment in segments if segment[0].kind == "visit"
    )
    stay_ends = [end for _, end in explicit_stays]
    stationary_intervals = list(explicit_stays)

    for segment in segments:
        for point in segment:
            if point.timestamp is not None:
                all_times.append(point.timestamp)
        if segment[0].kind != "path":
            continue
        for prev, curr in zip(segment, segment[1:]):
            step_m = haversine_meters(prev.coordinate, curr.coordinate)
            distance_m += step_m

            if prev.timestamp is None or curr.timestamp is None:
                continue
            dt = (curr.timestamp - prev.timestamp).total_seconds()
            if dt <= 0:
                continue

            speed_kmh = (step_m / dt) * 3.6
            if speed_kmh > MAX_VALID_SPEED_KMH:
                speed_kmh = 0.0

            if speed_kmh >= 1.0:
                i = bisect_left(stay_ends, prev.timestamp)
                observed_movement = dt
                while i < len(explicit_stays) and explicit_stays[i][0] < curr.timestamp:
                    start, end = explicit_stays[i]
                    overlap = (min(end, curr.timestamp) - max(start, prev.timestamp)).total_seconds()
                    observed_movement -= max(0.0, overlap)
                    i += 1
                moving_seconds += observed_movement
                if observed_movement > 0:
                    max_speed_kmh = max(max_speed_kmh, speed_kmh)
            else:
                stationary_intervals.append((prev.timestamp, curr.timestamp))

    stopped_seconds = sum((end - start).total_seconds() for start, end in merge_intervals(stationary_intervals))

    elapsed_seconds = (max(all_times) - min(all_times)).total_seconds() if len(all_times) >= 2 else 0.0
    distance_km = distance_m / 1000.0
    avg_moving_kmh = (distance_km / (moving_seconds / 3600.0)) if moving_seconds > 0 else 0.0
    stops = detect_stops(segments, max_radius_m=stop_radius_m, min_duration_s=stop_min_minutes * 60.0)

    # 이동수단별 시간은 AI가 예측한 이동 구간으로 센다.
    legs = day_legs(segments, stops)
    mode_seconds = {"Stopped": stopped_seconds}
    for leg_list in legs.values():
        for leg in leg_list:
            mode_seconds[leg.mode] = mode_seconds.get(leg.mode, 0.0) + leg.moving_seconds
    mode_minutes = {mode: round(seconds / 60.0, 1) for mode, seconds in mode_seconds.items()}

    return DayStats(
        distance_km=distance_km,
        elapsed_seconds=elapsed_seconds,
        moving_seconds=moving_seconds,
        stopped_seconds=stopped_seconds,
        avg_moving_kmh=avg_moving_kmh,
        max_speed_kmh=max_speed_kmh,
        mode_minutes=mode_minutes,
        legs=legs,
        stops=stops,
    )


def build_markdown_log(day, stats):
    day_label = day.isoformat() if day is not None else "날짜 미상"
    lines = [
        f"# Day Replay 이동 기록 — {day_label}",
        "",
        "## 요약",
        f"- **이동 거리** {stats.distance_km:.2f} km",
        f"- **이동 시간 / 경과 시간** {stats.moving_seconds / 60:.0f}분 / {stats.elapsed_seconds / 60:.0f}분",
        f"- **이동 중 평균 속도** {stats.avg_moving_kmh:.1f} km/h (최고 {stats.max_speed_kmh:.1f} km/h)",
        f"- **체류 지점** {len(stats.stops)}곳 (정지 시간 {stats.stopped_seconds / 60:.0f}분)",
    ]
    lines.extend(["", "## 이동수단별 시간 (AI 예측)"])
    for mode, minutes in stats.mode_minutes.items():
        lines.append(f"- **{mode_label(mode)}** {minutes:.1f}분")

    lines.extend(["", "## 체류 지점"])
    if stats.stops:
        for index, stop in enumerate(stats.stops, start=1):
            mins = stop.duration_seconds / 60.0
            lat, lon = stop.coordinate
            lines.append(
                f"{index}. **{stop.start:%H:%M}–{stop.end:%H:%M}** ({mins:.0f}분) "
                f"— `{lat:.5f}, {lon:.5f}`"
            )
    else:
        lines.append("- 현재 기준에 해당하는 체류 지점이 없습니다.")

    return "\n".join(lines) + "\n"


def build_stops_csv(day, stats):
    day_label = day.isoformat() if day is not None else "Undated"
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["stop_no", "day", "start", "end", "duration_min", "lat", "lon"])
    for index, stop in enumerate(stats.stops, start=1):
        writer.writerow(
            [
                index,
                day_label,
                stop.start.strftime("%H:%M:%S"),
                stop.end.strftime("%H:%M:%S"),
                round(stop.duration_seconds / 60.0, 1),
                round(stop.coordinate[0], 6),
                round(stop.coordinate[1], 6),
            ]
        )
    return buffer.getvalue()


def export_gpx(segments):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<gpx version="1.1" creator="Day Replay"><trk>']
    export_segments = [
        part for segment in segments
        for part in ([[point] for point in segment] if segment[0].kind == "activity" else [segment])
    ]
    for segment in export_segments:
        lines.append("  <trkseg>")
        for point in segment:
            lat, lon = point.coordinate
            parts = [f'    <trkpt lat="{lat:.6f}" lon="{lon:.6f}">']
            if point.elevation is not None:
                parts.append(f"<ele>{point.elevation:.1f}</ele>")
            if point.timestamp is not None:
                parts.append(f"<time>{point.timestamp.isoformat()}</time>")
            parts.append("</trkpt>")
            lines.append("".join(parts))
        lines.append("  </trkseg>")
    lines.append("</trk></gpx>")
    return "\n".join(lines).encode("utf-8")


# ---------------------------------------------------------------------------
# Built-in Sample: Finn, September through November
# ---------------------------------------------------------------------------

SHORT_TRACKS = ('day_replay_sample_2026-12-08.gpx', 'day_replay_sample_2026-12-09.gpx', 'day_replay_sample_2026-12-10.gpx')


SAMPLES = {
    "short": "3일 · 12월 8~10일",
    "month": "1개월 · 11월",
    "finn": "3개월 · Finn의 9~11월",
}


@st.cache_data(show_spinner=False)
def november():
    rng = Random(28)
    templates = []
    for name in SHORT_TRACKS:
        points = [(datetime.fromisoformat(p.findtext("time")), float(p.get("lat")), float(p.get("lon")))
                  for p in ElementTree.fromstring(asset(name)).iter("trkpt")]
        templates.append(points)
    files = []
    for i in range(30):
        date = datetime(2026, 11, 1) + timedelta(days=i)
        weekend = date.weekday() >= 5
        source = templates[0 if weekend else (i + i // 7) % 3]
        if weekend:
            # Morning park loop, sometimes followed by a second outing.
            source = [p for p in source if p[0].hour < 8]
            if i % 2:
                source += [(t + timedelta(hours=7), lat, lon) for t, lat, lon in source]
        times = [p[0] for p in source]
        clock = date.replace(hour=times[0].hour, minute=times[0].minute, tzinfo=times[0].tzinfo)
        clock += timedelta(minutes=rng.randint(-20, 15) + (170 if weekend else 0))
        rows = ['<gpx version="1.1" creator="Day Replay"><trk><trkseg>']
        j = 0
        while j < len(source) and clock.date() == date.date():
            t, lat, lon = source[j]
            rows.append(f'<trkpt lat="{lat+rng.uniform(-.00006,.00006):.6f}" lon="{lon+rng.uniform(-.00006,.00006):.6f}"><time>{clock.isoformat()}</time></trkpt>')
            stationary = j+1 < len(times) and (times[j+1]-t).total_seconds() >= 30
            step = rng.randint(100, 340) if stationary else rng.choice([10, 15, 20, 30, 45, 75])
            if rng.random() < .004:
                step = rng.randint(720, 1500)
            k = bisect_left(times, t + timedelta(seconds=step), lo=j+1)
            if k == len(times):
                break
            seconds = (times[k]-t).total_seconds()
            clock += timedelta(seconds=round(seconds*rng.uniform(.75,1.25)))
            j = k
        rows.append('</trkseg></trk></gpx>')
        files.append((f"sample_{date.date()}.gpx", "".join(rows).encode()))
    return files


@st.cache_data(show_spinner=False)
def finn():
    # Fall 2026 sample with DDP visits.
    with ZipFile(BytesIO(asset("finn.zip"))) as archive:
        return tuple((name, archive.read(name)) for name in archive.namelist())


def sample_uploads(sample="finn"):
    if sample == "short":
        return [(name, asset(name)) for name in SHORT_TRACKS]
    return {"month": november, "finn": finn}[sample]()


def cancel_lookup():
    job = st.session_state.pop("geocode_job", None)
    if job:
        job.cancel.set()


def activate_sample(sample):
    cancel_lookup()
    segments, errors = load_day(sample_uploads(sample))
    segments = [[replace(p,sample=True) for p in seg] for seg in segments]
    st.session_state.update(active_source="sample", active_sample=sample,
                            active_segments=segments, active_errors=errors)
    st.session_state.pop("upload_signature", None)
    clear_date_selection()


def return_to_sample():
    st.session_state["home_source"] = "sample"
    activate_sample(st.session_state["active_sample"])


def upload_bytes(upload):
    return upload.name, upload.getvalue()


def format_minutes(seconds):
    return f"{seconds / 60:.0f}분"


def ensure_data_loaded():
    if "active_segments" not in st.session_state:
        activate_sample("short")
    st.session_state.setdefault("active_sample", "finn")
    st.session_state.setdefault("stop_min_minutes", 2)


def active_dataset_label():
    if st.session_state["active_source"] == "sample":
        return "샘플 · " + SAMPLES[st.session_state["active_sample"]]
    return f"업로드한 파일 {len(st.session_state['upload_signature'])}개"


def get_sorted_days(route_days):
    days = set(route_days)
    dates = sorted((d for d in days if d is not None), reverse=True)
    if None in days:
        dates.append(None)
    return dates


def dataset_key():
    signature = st.session_state.get("upload_signature")
    return hashlib.sha256(repr(signature).encode()).hexdigest() if signature else st.session_state["active_sample"]


def timeline_selection_key(day):
    return f"timeline-{dataset_key()}-{day}"


def seconds_of_day(timestamp):
    return timestamp.hour * 3600 + timestamp.minute * 60 + timestamp.second


def _route_map_version():
    digest = hashlib.sha1(
        asset("index.html") + asset("style.css") + asset("app.js")
    ).hexdigest()[:8]
    return digest


def route_map_component():
    return st.components.v2.component(
        f"day_replay_map_{_route_map_version()}",
        html=asset("index.html").decode("utf-8"),
        css=asset("ol.css").decode("utf-8") + asset("style.css").decode("utf-8"),
        js=asset("ol.js").decode("utf-8") + "\n" + asset("app.js").decode("utf-8"),
    )


def month_bar_data(route_days, active_day):
    """선택한 연·월의 날짜별 이동 거리(km) 막대 데이터를 만든다."""
    if active_day is None:
        return []
    days_in_month = calendar.monthrange(active_day.year, active_day.month)[1]
    bars = []
    for day_num in range(1, days_in_month + 1):
        d = date(active_day.year, active_day.month, day_num)
        segs = route_days.get(d, [])
        dist_m = 0.0
        for seg in segs:
            if seg and seg[0].kind != "visit":
                for prev, curr in zip(seg, seg[1:]):
                    dist_m += haversine_meters(prev.coordinate, curr.coordinate)
        bars.append(
            {
                "day_num": day_num,
                "iso": d.isoformat(),
                "km": round(dist_m / 1000.0, 2),
                "has_data": bool(segs),
                "selected": d == active_day,
                "label": f"{active_day.month}월 {day_num}일 · {dist_m / 1000.0:.1f} km" if segs else f"{active_day.month}월 {day_num}일 · 기록 없음",
            }
        )
    return bars


def month_bars_component():
    return st.components.v2.component(
        "day_replay_month_bars",
        html='<div class="mb-strip" role="list" aria-label="월별 이동 거리"></div>',
        css="""
        .mb-strip {
          display: flex; align-items: flex-end; gap: 2px;
          height: 46px; padding: 6px 2px 2px;
          border-bottom: 1px solid #e8eaed; box-sizing: border-box;
        }
        .mb-bar {
          flex: 1 1 0; min-width: 4px; border: none; padding: 0;
          border-radius: 2px 2px 0 0; background: #e8eaed;
          height: 3px; cursor: default; transition: background 0.12s ease;
        }
        .mb-bar.has-data { background: #90caf9; cursor: pointer; }
        .mb-bar.has-data:hover { background: #42a5f5; }
        .mb-bar.is-selected { background: #1a73e8; }
        """,
        js="""
        export default function render({parentElement, data, setTriggerValue}) {
          const strip = parentElement.querySelector(".mb-strip");
          if (!strip || !data || !Array.isArray(data.bars)) return;
          const bars = data.bars;
          const maxKm = Math.max(1, ...bars.map(b => b.km || 0));
          strip.textContent = "";
          for (const bar of bars) {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "mb-bar" + (bar.has_data ? " has-data" : "") + (bar.selected ? " is-selected" : "");
            btn.title = bar.label;
            btn.setAttribute("aria-label", bar.label);
            if (bar.has_data) {
              const pct = Math.max(16, Math.round((bar.km / maxKm) * 100));
              btn.style.height = pct + "%";
              btn.addEventListener("click", () => setTriggerValue("day", bar.iso));
            } else {
              btn.disabled = true;
            }
            strip.appendChild(btn);
          }
        }
        """,
    )


def select_area_day(row, day):
    st.session_state["area_requested_day"] = row["day"]
    st.session_state["area_focus"] = row
    st.session_state[timeline_selection_key(day)] = None
    st.session_state[timeline_selection_key(row["day"])] = None


def show_map(route_days, day, stats, selection, timeline_items=None):
    stops = stats.stops
    legs = flat_legs(stats)
    identity = dataset_key()
    if st.session_state.get("area_dataset") != identity:
        st.session_state["area_dataset"] = identity
        for key in ("area_rows", "area_vertices", "area_focus", "area_error"):
            st.session_state.pop(key, None)

    segments = route_days.get(day, [])
    routes = [
        {"coords": [point.coordinate for point in segment] if segment[0].kind != "visit" else [],
         "endpoints": segment[0].kind == "activity"}
        for segment in segments
    ]
    bounds = [point.coordinate for segment in segments for point in segment]
    if not bounds:
        st.info("지도에 표시할 위치가 없습니다.")
        return
    timed = sorted({
        (seconds_of_day(point.timestamp), *point.coordinate)
        for segment in segments if segment[0].kind != "visit" for point in segment if point.timestamp
    })
    visits = []
    bands = []
    for index, segment in enumerate(segments):
        times = [seconds_of_day(point.timestamp) for point in segment if point.timestamp]
        if not times:
            continue
        start, end = min(times), max(times)
        if segment[0].kind == "visit":
            visits.append([start, end, *segment[0].coordinate])
        elif segment[0].kind == "path" and not stats.legs.get(index):
            bands.append([start, end, False, None])
    # 이동 구간은 이동수단 색으로 지도 선과 시간 막대에 함께 칠한다.
    moves = [[seconds_of_day(leg.start), seconds_of_day(leg.end), leg.label, round(leg.speed_kmh)] for leg in legs]
    bands.extend([lo, hi, False, MODE_COLORS[leg.mode]] for (lo, hi, _, _), leg in zip(moves, legs))
    bands.extend([seconds_of_day(stop.start), seconds_of_day(stop.end), True, None] for stop in stops)
    legend = list({leg.label: MODE_COLORS[leg.mode] for leg in legs}.items())
    first = min(([timed[0][0]] if timed else []) + [visit[0] for visit in visits], default=None)

    focus, focus_key = None, "overview"
    area_focus = st.session_state.get("area_focus")
    if selection:
        kind, index = selection.split(":")
        index = int(index)
        if kind == "stop" and index < len(stops):
            stop = stops[index]
            focus = {"kind": kind, "index": index, "coords": [stop.coordinate], "second": seconds_of_day(stop.start)}
        elif kind == "leg" and index < len(legs):
            leg = legs[index]
            focus = {"kind": kind, "index": index, "coords": list(leg.coords), "second": seconds_of_day(leg.start)}
        elif kind == "track" and index < len(segments):
            segment = segments[index]
            begin = next((point.timestamp for point in segment if point.timestamp), None)
            focus = {"kind": kind, "index": index, "coords": routes[index]["coords"],
                     "second": seconds_of_day(begin) if begin else None}
        focus_key = selection
    elif area_focus and area_focus["day"] == day:
        focus = {"kind": "area", "coords": area_focus["coordinates"], "second": seconds_of_day(area_focus["start"])}
        focus_key = f"area:{st.session_state.get('area_revision', 0)}"

    result = route_map_component()(
        key=f"route_map_{_route_map_version()}",
        data={
            "dataset": identity, "dayKey": f"{identity}:{day}:{[(stop.start.isoformat(), stop.end.isoformat()) for stop in stops]}",
            "routes": routes, "stops": [stop.coordinate for stop in stops],
            "bounds": bounds, "timed": timed, "visits": visits, "bands": bands, "first": first,
            "legs": [{"coords": list(leg.coords), "color": MODE_COLORS[leg.mode]} for leg in legs],
            "moves": moves, "legend": legend,
            "timelineItems": timeline_items or [],
            "focus": focus, "focusKey": focus_key, "vertices": st.session_state.get("area_vertices", []),
        },
        on_area_change=lambda: None,
        on_overview_change=lambda: None,
    )
    if result.get("overview"):
        st.session_state["area_focus"] = None
        st.session_state["clear_timeline_selection"] = day
        st.rerun()
    area = result.get("area")
    if isinstance(area, dict):
        vertices = area.get("vertices")
        st.session_state["area_focus"] = None
        st.session_state["area_error"] = None
        st.session_state["area_vertices"] = vertices
        st.session_state["area_revision"] = st.session_state.get("area_revision", 0) + 1
        try:
            st.session_state["area_rows"] = search_area(route_days, vertices) if vertices else None
        except ValueError as error:
            st.session_state["area_rows"] = None
            st.session_state["area_error"] = str(error)
    if st.session_state.get("area_error"):
        st.warning(st.session_state["area_error"])
    rows = st.session_state.get("area_rows")
    if rows is not None:
        st.subheader("영역 검색 결과")
        if not rows:
            st.info("이 영역에서 기록을 찾지 못했습니다.")
        for row in rows:
            pt_label = f"GPS 좌표 {row['count']}개" if is_tech_mode() else f"위치 {row['count']}개"
            label = f"{row['day']:%Y-%m-%d} · {row['start']:%H:%M}–{row['end']:%H:%M} · {pt_label}"
            st.button(label, key=f"area-row-{row['day']}", on_click=select_area_day, args=(row, day))
    st.caption("선 색은 AI가 예측한 이동수단, 회색 점은 체류 지점, 주황색 점은 선택 시각의 위치입니다.")


def render_kpis(stats, *, compact=False):
    if compact:
        c1, c2 = st.columns(2)
        c3, c4 = st.columns(2)
    else:
        c1, c2, c3, c4 = st.columns(4)
    with c1:
        with st.container(border=True):
            st.metric("이동 거리", f"{stats.distance_km:.2f} km")
    with c2:
        with st.container(border=True):
            st.metric(
                "이동 시간",
                format_minutes(stats.moving_seconds),
                delta=f"전체 {format_minutes(stats.elapsed_seconds)}",
                delta_color="off",
            )
    with c3:
        with st.container(border=True):
            pace = f"{60 / stats.avg_moving_kmh:.1f}분/km" if stats.avg_moving_kmh > 0 else "—"
            st.metric("이동 중 평균 속도", f"{stats.avg_moving_kmh:.1f} km/h", delta=pace, delta_color="off")
    with c4:
        with st.container(border=True):
            st.metric(
                "체류 지점",
                f"{len(stats.stops)}곳",
                delta=f"정지 {format_minutes(stats.stopped_seconds)}",
                delta_color="off",
            )


def clear_date_selection():
    for key in ("calendar_day", "calendar_year", "calendar_month", "calendar_date", "area_requested_day", "show_undated", "clear_timeline_selection"):
        st.session_state.pop(key, None)


def render_record_calendar(dates):
    available = sorted(day for day in dates if day is not None)
    requested = st.session_state.pop("area_requested_day", None)
    if not available:
        st.caption("날짜 미상 · 시각 정보가 있는 기록이 없습니다.")
        return None

    if requested in available:
        day = requested
        st.session_state["show_undated"] = False
        st.session_state["calendar_year"] = day.year
        st.session_state["calendar_month"] = day.month
        st.session_state["calendar_date"] = day
    else:
        day = st.session_state.get("calendar_day")
    if day not in available:
        day = available[-1]
    st.session_state["calendar_day"] = day

    years = sorted({value.year for value in available})
    year = st.session_state.get("calendar_year", day.year)
    if year not in years:
        year = day.year
    st.session_state["calendar_year"] = year

    year_col, month_col, day_col = st.columns(3)
    with year_col:
        year = st.selectbox(
            "연도",
            years,
            format_func=lambda value: f"{value}년",
            key="calendar_year",
        )

    months = sorted({value.month for value in available if value.year == year})
    month = st.session_state.get("calendar_month", day.month if day.year == year else months[-1])
    if month not in months:
        month = day.month if day.year == year and day.month in months else months[-1]
    st.session_state["calendar_month"] = month
    with month_col:
        month = st.selectbox(
            "월",
            months,
            format_func=lambda value: f"{value}월",
            key="calendar_month",
        )

    month_dates = [value for value in available if value.year == year and value.month == month]
    selected = st.session_state.get("calendar_date", day)
    if selected not in month_dates:
        selected = day if day in month_dates else month_dates[-1]
    st.session_state["calendar_date"] = selected
    with day_col:
        selected = st.selectbox(
            "일",
            month_dates,
            format_func=lambda value: f"{value.day}일",
            key="calendar_date",
        )

    st.session_state["calendar_day"] = selected
    if None in dates and st.checkbox("날짜 미상 기록 보기", key="show_undated"):
        return None
    return selected


def render_analysis_controls(show_day_picker=True, *, stacked=False):
    ensure_data_loaded()
    segments = st.session_state["active_segments"]
    errors = st.session_state["active_errors"]
    for error in errors:
        st.warning(error)
    if not segments:
        st.info("불러온 위치 기록이 없습니다. **홈**에서 샘플 기록을 선택하거나 GPX·Google 타임라인 JSON을 올려 주세요.")
        return None, None, None, None

    route_days = split_route(segments)
    dates = get_sorted_days(route_days)
    if not dates:
        st.info("불러온 파일에 위치 기록이 없습니다.")
        return None, None, None, None

    with st.container(border=True):
        if show_day_picker:
            if stacked:
                date_col = stop_col = st.container()
            else:
                date_col, stop_col = st.columns(2)
            with date_col:
                day = render_record_calendar(dates)
        else:
            dated = sorted(d for d in dates if d is not None)
            if len(dated) > 1:
                months = sorted({d.strftime("%Y-%m") for d in dated})
                preset = st.selectbox("분석 기간", ["전체", *months, "직접 선택"])
                if preset == "직접 선택":
                    bounds = st.date_input("시작일과 종료일", (dated[0], dated[-1]),
                                           min_value=dated[0], max_value=dated[-1])
                    if len(bounds) != 2:
                        st.info("종료일을 골라 주세요.")
                        return None, None, None, None
                    dates = [d for d in dated if bounds[0] <= d <= bounds[1]]
                elif preset != "전체":
                    dates = [d for d in dated if d.strftime("%Y-%m") == preset]
                if not dates:
                    st.info("이 기간에는 기록이 없어요.")
                    return None, None, None, None
                route_days = {d: route_days[d] for d in dates}
            day, stop_col = dates[0], st.container()
        with stop_col:
            stop_min_minutes = st.slider(
                "최소 체류 시간 (분)", 1, 10, st.session_state["stop_min_minutes"], 1,
                help="GPX에서 반경 30 m 안에 이 시간 이상 머무르면 체류 지점으로 표시합니다.",
            )
            st.session_state["stop_min_minutes"] = stop_min_minutes

    return route_days, dates, day, stop_min_minutes


def is_tech_mode():
    return bool(st.session_state.get("tech_mode", False))


def page_home():
    ensure_data_loaded()
    st.title("🗺️ Day Replay")
    st.subheader("위치 기록 탐색기")
    st.write(
        "GPX나 Google 타임라인 JSON을 올리면 이동 경로와 머문 곳을 지도에서 확인하고, "
        "속도 변화를 살펴보거나 이동 기록을 내려받을 수 있습니다."
    )

    with st.container(border=True):
        st.markdown("### 분석할 기록 선택")
        source_labels = {"sample": "샘플 기록 사용", "upload": "내 위치 기록 올리기"}
        choice = st.radio(
            "기록 선택",
            list(source_labels),
            index=0 if st.session_state["active_source"] == "sample" else 1,
            format_func=source_labels.__getitem__,
            key="home_source",
            horizontal=True,
            label_visibility="collapsed",
        )
        if choice == "sample":
            if st.session_state["active_source"] != "sample":
                activate_sample(st.session_state["active_sample"])
                st.rerun()
            st.caption({
                "short": "짧은 경로와 이동수단을 확인하기 좋은 촘촘한 기록이에요.",
                "month": "11월 한 달 동안 서울을 오간 불규칙한 GPS 기록이에요.",
                "finn": "합정동에 사는 서울대생 Finn의 91일이에요. 학교에 가는 날과 동대문디자인플라자(DDP)에 가는 날, 경로별로 얼마나 걸리는지 비교해 보세요.",
            }[st.session_state["active_sample"]])
            st.caption("왼쪽 메뉴에서 샘플을 바꾸거나 장소명 자동 조회를 끌 수 있어요.")
        else:
            st.caption(
                "업로드한 파일은 현재 세션의 임시 메모리에서 처리하며 디스크에 저장하지 않습니다. "
                "Google 지도 앱에서 내보낸 iPhone·Android 타임라인 JSON을 지원합니다. 민감한 기록은 앱을 로컬에서 분석하세요."
            )
            uploads = st.file_uploader("GPX 또는 Google 타임라인 JSON", type=["gpx", "json"], accept_multiple_files=True)
            if uploads:
                files = [upload_bytes(upload) for upload in uploads]
                signature = tuple((name, hashlib.sha256(data).digest()) for name, data in files)
                if st.session_state.get("upload_signature") != signature:
                    cancel_lookup()
                    segments, errors = load_day(files)
                    st.session_state["upload_signature"] = signature
                    st.session_state["active_source"] = "upload"
                    st.session_state["active_segments"] = segments
                    st.session_state["active_errors"] = errors
                    clear_date_selection()
                    st.rerun()
            st.button("샘플 기록으로 돌아가기", on_click=return_to_sample)

        segs = st.session_state["active_segments"]
        n_days = len(split_route(segs))
        n_points = sum(len(s) for s in segs)
        st.success(f"현재 기록 · **{active_dataset_label()}** · {n_days}일 · 위치 기록 {n_points:,}개")

    if st.session_state["active_source"] == "sample":
        st.caption("합성 경로와 역 위치 · [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL")
    if st.button("Finn의 91일로 통학 경로 비교하기",type="primary"):
        activate_sample("finn")
        st.session_state["open_demo"] = True
        st.rerun()
    st.markdown("### 주요 기능")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**🗺️ 지도와 타임라인**")
        st.write("AI가 예측한 이동수단을 시간과 지도 위에 색으로 함께 보여 줍니다. 시간축을 움직이면 그 순간의 위치와 속도가 보입니다.")
        st.markdown("**📅 시간 분석 · 날짜별 비교**")
        st.write("여러 날의 이동 거리, 이동 시간, 정지 시간, 체류 지점 수를 비교합니다.")
        st.markdown("**🏆 방문 장소와 군집 분석**" if is_tech_mode() else "**🏆 자주 방문한 장소 분석**")
        st.write("자주 머문 곳을 묶고, 두 장소 사이에 얼마나 걸렸는지와 하루를 어디서 보냈는지 살펴봐요.")
    with col2:
        st.markdown("**🚇 이동 경로 비교**")
        st.write("다른 길로 갔다면 얼마나 걸렸을지 계산하고, 원하는 도착 시각에 맞춰 출발 시간을 정해 보세요.")
        st.markdown("**📥 지도와 타임라인에서 내보내기**")
        st.write("선택한 날짜의 이동 기록을 Markdown, CSV, GPX로 내려받습니다.")

    st.markdown("### 사용 방법")
    st.markdown(
        """
        1. 위에서 **샘플 기록**을 선택하거나 GPX·Google 타임라인 JSON을 올리세요.
        2. 왼쪽 메뉴에서 **생활 패턴**, **이동 경로 비교**, **시간 분석** 등을 골라 보세요.
        3. 화면 상단에서 **날짜**와 **최소 체류 시간**을 조정하고 결과를 살펴보세요.
        """
    )

    with st.expander("ℹ️ 분석 기준과 개인정보 처리"):
        st.markdown(
            """
            - **체류 지점**은 Google 타임라인의 방문 기록과 GPX에서 추정한 체류를 포함합니다. GPX는 연속된 위치가 **30 m** 이내에서 설정한 시간 이상 이어지면 체류로 표시합니다.
            - **이동수단**은 AI가 예측합니다. 경로를 1분씩 나누어 속도·정지 비율·가속도·방향 변화로 도보, 달리기, 자전거, 자동차, 버스, 지하철, 기차 중 하나를 고릅니다. 체류 시간은 빼고, 3분보다 짧게 바뀐 예측은 앞 구간에 합칩니다. 위치 기록이 드물어 예측할 수 없는 구글 경로는 구글이 기록한 이동수단을 보입니다. 150 km/h를 넘는 값은 GPS 오차로 보고 속도를 0으로 처리합니다.
            - **개인정보 처리** 시 업로드 파일은 세션의 임시 메모리에서 처리하며, 앱은 파일을 디스크나 로그에 남기지 않습니다.
            """
        )


_RATE_LOCK = Lock()
_RATE_STATE = {"last_request": float("-inf")}
_PUBLIC_CACHE_LOCK = Lock()
_PUBLIC_CACHE: dict[tuple[tuple[float, float], str], tuple[float, ResolvedPlace | None]] = {}
_PUBLIC_CACHE_TTL_S = 86400.0
_PUBLIC_CACHE_MAX_ENTRIES = 2048


@st.cache_resource
def place_request_gate():
    return _RATE_LOCK, _RATE_STATE


def coord_key(coordinate):
    return (round(coordinate[0], 4), round(coordinate[1], 4))


def read_place_response(request, *, local=False, private=False):
    interval = 0.05 if local else 1.1
    with _RATE_LOCK:
        wait = _RATE_STATE["last_request"] + interval - monotonic()
        if wait > 0:
            sleep(wait)
        _RATE_STATE["last_request"] = monotonic()
        if not local and not private:
            with urlopen(request, timeout=10) as response:
                return json.load(response)

        address = urlsplit(request.full_url)
        if local:
            if address.scheme != "http" or address.hostname not in {"127.0.0.1", "::1"}:
                raise ValueError("Nominatim must be running on localhost.")
            connection = HTTPConnection(address.hostname, address.port, timeout=5)
        else:
            hostname = (address.hostname or "").rstrip(".")
            if (
                address.scheme != "https" or not hostname or address.username is not None
                or hostname == "openstreetmap.org" or hostname.endswith(".openstreetmap.org")
            ):
                raise ValueError("Use a dedicated Nominatim HTTPS endpoint.")
            connection = HTTPSConnection(hostname, address.port, timeout=5)
        try:
            connection.request("GET", request.selector, headers=dict(request.header_items()))
            with connection.getresponse() as response:
                if response.status != 200:
                    raise HTTPError(request.full_url, response.status, response.reason, response.headers, None)
                return json.load(response)
        finally:
            connection.close()


def lookup_nominatim(coordinate, endpoint, *, local=False, token=""):
    latitude, longitude = coordinate
    query = urlencode({"lat": latitude, "lon": longitude, "format": "jsonv2", "zoom": 18, "extratags": 1, "addressdetails": 1})
    # Nominatim 이용 정책에 따라 앱을 알아볼 수 있는 이름과 연락처를 보낸다.
    headers = {
        "User-Agent": "DayReplay/1.0 (+https://github.com/qwfjop/day-replay)",
        "Referer": "https://day-replay.streamlit.app/",
        "Accept-Language": "ko,en;q=0.8",
    }
    if token:
        if urlsplit(endpoint).query or urlsplit(endpoint).fragment:
            raise ValueError("Use a Nominatim reverse URL without a query or fragment.")
        headers["Authorization"] = f"Bearer {token}"
    request = Request(f"{endpoint}?{query}", headers=headers)
    try:
        result = read_place_response(request, local=local, private=bool(token))
    except HTTPError as error:
        if error.code == 404:
            return None
        raise
    category = result.get("category")
    name = (result.get("name") or "").strip()
    tags = result.get("extratags") or {}
    if name:
        commons_title = tags.get("wikimedia_commons", "").strip()
        wikidata_id = tags.get("wikidata", "").strip()
    else:
        commons_title = wikidata_id = ""
    label = name if name and category not in {"boundary", "highway", "place", None} else result.get("display_name")
    address = result.get("address") or {}
    region = " ".join(dict.fromkeys(filter(None, (
        address.get("city") or address.get("province") or address.get("state"),
        address.get("borough") or address.get("city_district") or address.get("county"),
    ))))
    return ResolvedPlace(label, commons_title, wikidata_id, region) if label else None


def kakao_api_key():
    """카카오 REST API 키를 환경 변수 또는 Streamlit Secrets에서 읽는다. 없으면 빈 문자열."""
    key = os.getenv("KAKAO_REST_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("KAKAO_REST_API_KEY", "")).strip()
    except FileNotFoundError:
        return ""


_KAKAO_CACHE: dict[tuple[float, float], ResolvedPlace | None] = {}


def lookup_kakao_cached(coordinate, key):
    """같은 좌표(약 11 m)는 앱이 켜져 있는 동안 카카오에 다시 묻지 않는다."""
    cache_key = coord_key(coordinate)
    with _PUBLIC_CACHE_LOCK:
        if cache_key in _KAKAO_CACHE:
            return _KAKAO_CACHE[cache_key]
    place = lookup_kakao(coordinate, key)
    with _PUBLIC_CACHE_LOCK:
        if len(_KAKAO_CACHE) >= _PUBLIC_CACHE_MAX_ENTRIES:
            _KAKAO_CACHE.clear()
        _KAKAO_CACHE[cache_key] = place
    return place


def lookup_kakao(coordinate, key):
    """카카오 로컬 API의 좌표→주소 변환으로 건물명 또는 도로명·지번 주소를 찾는다."""
    latitude, longitude = coordinate
    query = urlencode({"x": longitude, "y": latitude})
    request = Request(f"{KAKAO_COORD2ADDRESS_URL}?{query}", headers={"Authorization": f"KakaoAK {key}"})
    # 카카오는 초당 요청 제한이 넉넉해 0.1초 간격으로 보낸다.
    with _RATE_LOCK:
        wait = _RATE_STATE["last_request"] + 0.1 - monotonic()
        if wait > 0:
            sleep(wait)
        _RATE_STATE["last_request"] = monotonic()
        with urlopen(request, timeout=10) as response:
            result = json.load(response)
    documents = result.get("documents") or []
    if not documents:
        return None
    road = documents[0].get("road_address") or {}
    jibun = documents[0].get("address") or {}
    name = (road.get("building_name") or road.get("address_name") or jibun.get("address_name") or "").strip()
    address = {**road, **jibun}
    region = " ".join(filter(None, (address.get("region_1depth_name"), address.get("region_2depth_name"))))
    return ResolvedPlace(name, region=region) if name else None


@st.cache_data(ttl=86400, max_entries=128, show_spinner=False)
def lookup_nominatim_public(coordinate, endpoint):
    return lookup_nominatim(coordinate, endpoint)


def lookup_nominatim_worker(coordinate, endpoint, *, local=False, token=""):
    if not local and not token:
        cache_key = (coord_key(coordinate), endpoint)
        now = monotonic()
        with _PUBLIC_CACHE_LOCK:
            cached = _PUBLIC_CACHE.get(cache_key)
            if cached is not None and now - cached[0] < _PUBLIC_CACHE_TTL_S:
                return cached[1]
        value = lookup_nominatim(coordinate, endpoint)
        with _PUBLIC_CACHE_LOCK:
            if len(_PUBLIC_CACHE) >= _PUBLIC_CACHE_MAX_ENTRIES:
                _PUBLIC_CACHE.clear()
            _PUBLIC_CACHE[cache_key] = (monotonic(), value)
        return value
    return lookup_nominatim(coordinate, endpoint, local=local, token=token)


@dataclass
class GeocodeJob:
    job_key: tuple
    provider: str
    endpoint: str
    local: bool
    token: str
    total: int
    queue: list = field(default_factory=list)
    aliases: dict = field(default_factory=dict)
    completed: int = 0
    results: dict = field(default_factory=dict)
    error_count: int = 0
    done: bool = False
    lock: Lock = field(default_factory=Lock)
    cancel: Event = field(default_factory=Event)

    def prioritize(self, keys):
        if not keys:
            return
        wanted = set(keys)
        with self.lock:
            front = [item for item in self.queue if item[0] in wanted]
            rest = [item for item in self.queue if item[0] not in wanted]
            self.queue = front + rest

    def snapshot(self):
        with self.lock:
            resolved = dict(self.results)
            for key, representative in self.aliases.items():
                if representative in self.results:
                    resolved[key] = self.results[representative]
            return self.completed, self.total, resolved, self.error_count, self.done


def run_geocode_job(job: GeocodeJob):
    while not job.cancel.is_set():
        with job.lock:
            if not job.queue:
                job.done = True
                return
            key, coordinate = job.queue.pop(0)
        place, failed = None, True
        # 공유 서버에서는 요청 제한(429)이나 시간 초과가 잦아 2초, 4초 쉬고 다시 시도한다.
        for attempt in range(3):
            try:
                if job.provider == KAKAO_PROVIDER:
                    place = lookup_kakao_cached(coordinate, job.token)
                else:
                    place = lookup_nominatim_worker(coordinate, job.endpoint, local=job.local, token=job.token)
                failed = False
                break
            except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError):
                if attempt < 2 and job.cancel.wait(2 ** (attempt + 1)):
                    return
        if job.cancel.is_set():
            return
        with job.lock:
            job.results[key] = place
            job.completed += 1
            if failed:
                job.error_count += 1
            if not job.queue:
                job.done = True
                return


# 배포 앱과 같게 동작하도록 로컬 Nominatim은 환경 변수로 지정했을 때만 쓴다.
def local_nominatim_endpoint():
    return os.getenv("NOMINATIM_LOCAL_REVERSE_URL", "").strip()


def private_nominatim_config():
    try:
        endpoint = st.secrets.get("NOMINATIM_PRIVATE_REVERSE_URL", "").strip()
        token = st.secrets.get("NOMINATIM_PRIVATE_TOKEN", "").strip()
    except FileNotFoundError:
        return "", ""
    return endpoint, token


def grading_gpx_checkbox_key():
    signature = st.session_state.get("upload_signature")
    if signature is None:
        return None
    digest = hashlib.sha256(repr(signature).encode("utf-8")).hexdigest()
    return f"grading-gpx-{digest}"


def use_kakao():
    """카카오 키가 있고 사이드바에서 카카오맵을 골랐는지 확인한다."""
    return bool(kakao_api_key()) and st.session_state.get("place_provider", KAKAO_PROVIDER) == KAKAO_PROVIDER


def resolve_geocode_provider():
    source = st.session_state["active_source"]
    if source == "sample" and not st.session_state.get("sample_lookup", True):
        return None, "", False, "", "장소명 조회가 꺼져 있어요. 왼쪽 메뉴에서 다시 켤 수 있어요."
    endpoint = local_nominatim_endpoint()
    sample = source == "sample"
    # 사이드바에서 카카오맵을 고르면 샘플은 바로, 업로드 기록은 조회를 켰을 때 카카오맵으로 찾는다.
    if use_kakao():
        if not sample and not st.session_state.get("kakao_places_enabled", False):
            return None, "", False, "", "왼쪽 메뉴에서 카카오맵 장소 조회를 켜면 장소나 주소가 표시됩니다."
        return KAKAO_PROVIDER, KAKAO_COORD2ADDRESS_URL, False, kakao_api_key(), None
    private_endpoint, token = ("", "") if sample or endpoint else private_nominatim_config()
    if sample or not (endpoint or (private_endpoint and token)):
        endpoint = os.getenv("NOMINATIM_REVERSE_URL", NOMINATIM_REVERSE_URL).strip()
        if not endpoint:
            return None, "", False, "", "공개 Nominatim 조회가 꺼져 있습니다."
        if not sample and not st.session_state.get(grading_gpx_checkbox_key() or "", False):
            return None, "", False, "", "개인정보가 없는 채점용 기록는 왼쪽 메뉴에서 장소 조회를 켤 수 있습니다."
        return "공개 Nominatim", endpoint, False, "", None
    if endpoint:
        return "로컬 Nominatim", endpoint, True, "", None
    if not st.session_state.get("private_places_enabled", False):
        return None, "", False, "", "왼쪽 메뉴에서 Nominatim 자동 조회를 켜면 장소나 주소가 표시됩니다."
    return "전용 Nominatim", private_endpoint, False, token, None


def ensure_geocode_job(route_days, stop_min_minutes, priority_day=None, settings=None):
    provider, endpoint, is_local, token, disabled_msg = resolve_geocode_provider()
    existing = st.session_state.get("geocode_job")
    if disabled_msg is not None:
        if existing is not None:
            existing.cancel.set()
            st.session_state.pop("geocode_job", None)
        return None, disabled_msg

    aliases = {}
    unique_items = []
    if settings is None:
        # Timeline needs only the selected day.
        days = [priority_day] if priority_day in route_days else route_days
        for d in days:
            for stop in detect_stops(route_days[d], min_duration_s=stop_min_minutes * 60):
                key = coord_key(stop.coordinate)
                if key not in aliases:
                    aliases[key] = key
                    unique_items.append((key, stop.coordinate))
    else:
        radius, minimum, method = settings
        visits = defaultdict(list)
        aggregate_place_visits(route_days, stop_min_minutes, {}, visits=visits,
                               cluster_radius_m=radius, cluster_min_points=minimum, method=method)
        groups = defaultdict(list)
        for items in visits.values():
            for stop, group in items:
                groups[group].append(stop.coordinate)
        for points in groups.values():
            center = tuple(sum(axis)/len(points) for axis in zip(*points))
            representative = min(points, key=lambda p: haversine_meters(p, center))
            # Retain regional information for large clusters.
            anchors = [representative]
            for point in points:
                nearest = min(anchors, key=lambda p: haversine_meters(p, point))
                if haversine_meters(nearest, point) > 200:
                    anchors.append(point)
                    nearest = point
                aliases[coord_key(point)] = coord_key(nearest)
            unique_items.extend((coord_key(p), p) for p in anchors)
    unique_items = list(dict(unique_items).items())
    seen_keys = set(aliases.items())
    job_key = (
        st.session_state["active_source"],
        st.session_state.get("upload_signature"),
        provider,
        endpoint,
        stop_min_minutes,
        tuple(sorted(seen_keys)),
    )
    if existing is not None and existing.job_key == job_key:
        return existing, None

    if existing is not None:
        existing.cancel.set()

    job = GeocodeJob(
        job_key=job_key,
        provider=provider,
        endpoint=endpoint,
        local=is_local,
        token=token,
        total=len(unique_items),
        aliases=aliases,
        queue=list(unique_items),
        done=len(unique_items) == 0,
    )
    st.session_state["geocode_job"] = job
    if unique_items:
        Thread(target=run_geocode_job, args=(job,), daemon=True).start()
    return job, None


def osm_place_url(coordinate):
    lat, lon = coordinate
    return f"https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lon:.6f}#map=18/{lat:.6f}/{lon:.6f}"


PLACE_CLUSTER_RADIUS_M = 25
PLACE_CLUSTER_MIN_POINTS = 3


def aggregate_place_visits(
    route_days, stop_min_minutes, place_map, *, cluster_points=None,
    cluster_radius_m=PLACE_CLUSTER_RADIUS_M, cluster_min_points=PLACE_CLUSTER_MIN_POINTS,
    method="DBSCAN", visits=None,
):
    visits_to_group = []
    unresolved_count = 0
    reported_visits = set()
    for d, day_segs in route_days.items():
        for stop in detect_stops(day_segs, min_duration_s=stop_min_minutes * 60.0):
            place = place_map.get(coord_key(stop.coordinate))
            name = place.name.strip() if place else ""
            already_counted = False
            if stop.visit_start is not None:
                visit_identity = (stop.visit_start, stop.coordinate)
                already_counted = visit_identity in reported_visits
                reported_visits.add(visit_identity)
            if not name:
                unresolved_count += int(not already_counted)
            visits_to_group.append((d, stop, name, already_counted))

    if not visits_to_group:
        return [], unresolved_count

    coordinates = sorted({xy for _, stop, _, _ in visits_to_group for xy in stop.samples})
    radians = [(math.radians(lat), math.radians(lon)) for lat, lon in coordinates]
    if len(coordinates) < cluster_min_points:
        labels = [-1] * len(coordinates)
        core_indices = set()
    elif method == "HDBSCAN":
        labels = HDBSCAN(min_cluster_size=cluster_min_points, metric="haversine",
                         algorithm="ball_tree", allow_single_cluster=True).fit_predict(radians)
        core_indices = {i for i, label in enumerate(labels) if label >= 0}
    else:
        clustering = DBSCAN(eps=cluster_radius_m / EARTH_RADIUS_M, min_samples=cluster_min_points,
                            metric="haversine", algorithm="ball_tree").fit(radians)
        labels = clustering.labels_
        core_indices = set(clustering.core_sample_indices_)
    if cluster_points is not None:
        for index, ((lat, lon), label) in enumerate(zip(coordinates, labels)):
            if index in core_indices:
                color, role = "#2563eb", "core"
            elif label >= 0:
                color, role = "#ea580c", "border"
            else:
                color, role = "#64748b", "noise"
            cluster_points.append({"lat": lat, "lon": lon, "color": color, "cluster": int(label), "role": role})
    point_labels = dict(zip(coordinates, map(int, labels)))

    def assign(stop):
        votes = Counter(point_labels[xy] for xy in stop.samples if point_labels[xy] >= 0)
        if not votes or max(votes.values()) < sum(point_labels[xy] < 0 for xy in stop.samples):
            return ("noise", stop.visit_start or stop.start, stop.coordinate)
        return point_labels[min((xy for xy in stop.samples if point_labels[xy] >= 0),
                                key=lambda xy: (-votes[point_labels[xy]], haversine_meters(xy, stop.coordinate)))]

    grouped = {}
    for d, stop, name, already_counted in visits_to_group:
        group = assign(stop)
        entry = grouped.setdefault(
            group,
            {"이름별 방문": {}, "지역별 횟수": {}, "방문 횟수": 0, "총 체류 초": 0.0, "방문 날짜": set(), "좌표 목록": []},
        )
        if visits is not None:
            visits[d].append((stop, group))
        place = place_map.get(coord_key(stop.coordinate))
        region = place.region if place else ""
        if region:
            region_counts = entry["지역별 횟수"]
            region_counts[region] = region_counts.get(region, 0) + int(not already_counted)
        name_counts = entry["이름별 방문"]
        name_counts[name] = name_counts.get(name, 0) + int(not already_counted)
        entry["방문 횟수"] += int(not already_counted)
        entry["총 체류 초"] += stop.duration_seconds
        entry["좌표 목록"].extend(stop.samples)
        if d is not None:
            entry["방문 날짜"].add(d)

    rows = []
    for group_id, entry in grouped.items():
        name_counts = entry["이름별 방문"]
        name_counts.pop("", None)
        representative_name = min(name_counts, key=lambda name: (-name_counts[name], name),
                                  default=f"장소 {len(rows)+1}")
        region_counts = entry["지역별 횟수"]
        regions = sorted(region_counts, key=lambda name: (-region_counts[name], name))
        total_min = round(entry["총 체류 초"] / 60.0, 1)
        visit_count = entry["방문 횟수"]
        days_set = entry["방문 날짜"]
        coords = entry["좌표 목록"]
        avg_coord = (
            sum(c[0] for c in coords) / len(coords),
            sum(c[1] for c in coords) / len(coords),
        )
        rows.append(
            {
                "_key": group_id,
                "장소명": representative_name,
                "지역": regions,
                "방문 횟수": visit_count,
                "체류 좌표 수": len(set(coords)),
                "총 체류 시간 (분)": total_min,
                "평균 체류 (분)": round(total_min / max(1, visit_count), 1),
                "방문 일수": len(days_set),
                "최근 방문일": max(days_set).isoformat() if days_set else "날짜 미상",
                "지도 링크": osm_place_url(avg_coord),
            }
        )
    rows.sort(key=lambda row: (-row["방문 횟수"], -row["총 체류 시간 (분)"], row["장소명"]))
    name_totals = {}
    for row in rows:
        name = row["장소명"]
        name_totals[name] = name_totals.get(name, 0) + 1
    name_order = {}
    for row in rows:
        name = row["장소명"]
        if name_totals[name] > 1:
            name_order[name] = name_order.get(name, 0) + 1
            row["장소명"] = f"{name} ({name_order[name]})"
    return rows, unresolved_count


def prediction_gaps(segments, stops):
    """체류와 예측 창을 제외한 시간 범위와 미분류 사유를 반환한다."""
    stays = [(stop.start.timestamp(), stop.end.timestamp()) for stop in stops]
    gaps = []
    for index, segment in enumerate(segments, 1):
        if segment[0].kind == "visit":
            continue
        points = prediction_points(segment)
        if len({point[0] for point in points}) < 2 or segment[0].kind == "activity":
            gaps.append({"경로": index, "시간": "—", "이유": "시간이 찍힌 GPS 점이 너무 적어요."})
            continue
        windows = predict_windows(points)
        reason = ("이동수단 모델을 불러오지 못했어요." if windows is None else
                  "1분 안에 쓸 수 있는 GPS 기록이 부족하거나 움직인 거리가 없어요.")
        start, end = min(p[0] for p in points), max(p[0] for p in points)
        covered = list(stays)
        for t, *_ in windows or ():
            if not any(lo < t + 60 and t < hi for lo, hi in stays):
                covered.append((t, t + 60))
        cursor = start
        for lo, hi in merge_intervals(covered + [(end, end)]):
            if lo > end:
                break
            if cursor < lo:
                first = datetime.fromtimestamp(cursor, SEOUL)
                last = datetime.fromtimestamp(lo, SEOUL)
                gaps.append({"경로": index, "시간": f"{first:%H:%M:%S}–{last:%H:%M:%S}", "이유": reason})
            cursor = max(cursor, hi)
    return gaps


def _build_timeline_items(day_segments, stats, results):
    events = []
    for index, stop in enumerate(stats.stops):
        mins = stop.duration_seconds / 60.0
        place = results.get(coord_key(stop.coordinate))
        title = place.name if place else f"체류 지점 {index + 1}"
        lat, lon = stop.coordinate
        pt_text = f"GPS 좌표 {stop.point_count}개" if is_tech_mode() else f"위치 {stop.point_count}개"
        subtitle = f"체류 {mins:.0f}분 · {pt_text} · {lat:.4f}, {lon:.4f}"
        events.append((
            stop.start,
            {
                "id": f"stop:{index}",
                "kind": "stop",
                "index": index,
                "icon": "📍",
                "title": title,
                "subtitle": subtitle,
                "time": f"{stop.start:%H:%M}–{stop.end:%H:%M}",
                "second": seconds_of_day(stop.start),
                "endSecond": seconds_of_day(stop.end),
            },
        ))
    legs = flat_legs(stats)
    for index, leg in enumerate(legs):
        mins = max(1, round((leg.end - leg.start).total_seconds() / 60.0))
        parts = leg.label.split(" ", 1)
        icon = parts[0] if len(parts) == 2 else "〰️"
        mode_name = parts[1] if len(parts) == 2 else leg.label
        events.append((
            leg.start,
            {
                "id": f"leg:{index}",
                "kind": "leg",
                "index": index,
                "icon": icon,
                "title": f"{mode_name} · {leg.distance_m / 1000:.1f} km · {mins}분",
                "subtitle": f"평균 {leg.speed_kmh:.0f} km/h",
                "time": f"{leg.start:%H:%M}–{leg.end:%H:%M}",
                "second": seconds_of_day(leg.start),
                "endSecond": seconds_of_day(leg.end),
            },
        ))
    for index, segment in enumerate(day_segments):
        if segment[0].kind == "visit" or stats.legs.get(index):
            continue
        times = [point.timestamp for point in segment if point.timestamp is not None]
        first = min(times) if times else None
        duration = f"{first:%H:%M}–{max(times):%H:%M}" if first else "시각 미상"
        label = "이동 끝점" if segment[0].kind == "activity" else "경로 구간"
        transport = segment_transport(segment)
        parts = transport.split(" ", 1)
        icon = parts[0] if len(parts) == 2 else "〰️"
        events.append((
            first,
            {
                "id": f"track:{index}",
                "kind": "track",
                "index": index,
                "icon": icon,
                "title": f"{transport} · {label} {index + 1}",
                "subtitle": f"GPS 좌표 {len(segment)}개" if is_tech_mode() else f"위치 {len(segment)}개",
                "time": duration,
                "second": seconds_of_day(first) if first else None,
                "endSecond": seconds_of_day(max(times)) if times else None,
            },
        ))
    events.sort(key=lambda event: event[0] or datetime.max.replace(tzinfo=SEOUL))
    return [item for _, item in events]


def _render_timeline_map_body(route_days, day, day_segments, stats, job, disabled_msg):
    results = {}
    completed = total = error_count = 0
    done = True
    if disabled_msg:
        st.caption(disabled_msg)
    elif job is not None:
        completed, total, results, error_count, done = job.snapshot()
        if not done:
            st.caption(f"장소명을 가져오고 있어요. ({completed}/{total})")
        if error_count:
            st.warning(f"{job.provider}에서 일부 장소({error_count}곳)를 불러오지 못했습니다.")

    timeline_items = _build_timeline_items(day_segments, stats, results)
    show_map(route_days, day, stats, st.session_state.get(timeline_selection_key(day)), timeline_items=timeline_items)

    if results:
        source_note = "카카오" if (job and job.provider == KAKAO_PROVIDER) else "OpenStreetMap"
        st.caption(f"장소 출처 · {source_note} · [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)")
    return done


@st.fragment(run_every=1.5)
def _render_live_timeline_map(route_days, day, day_segments, stats, job, disabled_msg):
    done = _render_timeline_map_body(route_days, day, day_segments, stats, job, disabled_msg)
    if done:
        st.rerun()


def page_map_timeline():
    ensure_data_loaded()
    segments = st.session_state["active_segments"]
    errors = st.session_state["active_errors"]
    for error in errors:
        st.warning(error)
    if not segments:
        st.info("불러온 위치 기록이 없습니다. **홈**에서 샘플 기록을 선택하거나 GPX·Google 타임라인 JSON을 올려 주세요.")
        return

    route_days = split_route(segments)
    dates = get_sorted_days(route_days)
    if not dates:
        st.info("불러온 파일에 위치 기록이 없습니다.")
        return
    dated = sorted(d for d in dates if d is not None)

    with st.container(border=True):
        top_title, top_cal, top_latest, top_cfg = st.columns([1.4, 3.8, 0.9, 0.6], vertical_alignment="center")
        with top_title:
            st.markdown("#### 🗺️ 타임라인")
        with top_cal:
            day = render_record_calendar(dates)
        with top_latest:
            if dated and st.button("최신일", width="stretch"):
                st.session_state["area_requested_day"] = dated[-1]
                st.rerun()
        with top_cfg:
            with st.popover("⚙️"):
                stop_min_minutes = st.slider(
                    "최소 체류 시간 (분)", 1, 10, st.session_state["stop_min_minutes"], 1,
                    help="GPX에서 반경 30 m 안에 이 시간 이상 머무르면 체류 지점으로 표시합니다.",
                )
                st.session_state["stop_min_minutes"] = stop_min_minutes

        stop_min_minutes = st.session_state["stop_min_minutes"]

        if day is not None:
            cache_key = (dataset_key(), day.year, day.month)
            cache = st.session_state.setdefault("month_bars_cache", {})
            if cache_key not in cache:
                cache[cache_key] = month_bar_data(route_days, day)
            bars = [
                {**bar, "selected": bar["iso"] == day.isoformat()}
                for bar in cache[cache_key]
            ]
            bar_res = month_bars_component()(
                key=f"month-bars-{day.year}-{day.month}",
                data={"bars": bars},
                on_day_change=lambda: None,
            )
            clicked_iso = bar_res.get("day") if bar_res else None
            if clicked_iso and clicked_iso != day.isoformat():
                st.session_state["area_requested_day"] = date.fromisoformat(clicked_iso)
                st.session_state[timeline_selection_key(day)] = None
                st.rerun()

        day_segments = route_days.get(day, [])
        stats = analyze_day(day_segments, stop_min_minutes=stop_min_minutes)
        st.caption(
            f"**{stats.distance_km:.2f} km** · 이동 {format_minutes(stats.moving_seconds)} · "
            f"평균 {stats.avg_moving_kmh:.1f} km/h · 체류 {len(stats.stops)}곳"
        )

    job, disabled_msg = ensure_geocode_job(route_days, stop_min_minutes, priority_day=day)

    if "clear_timeline_selection" in st.session_state:
        cleared_day = st.session_state.pop("clear_timeline_selection")
        st.session_state[timeline_selection_key(cleared_day)] = None

    if job is not None and not job.done:
        _render_live_timeline_map(route_days, day, day_segments, stats, job, disabled_msg)
    else:
        _render_timeline_map_body(route_days, day, day_segments, stats, job, disabled_msg)

    with st.expander("📈 이동 흐름 · 시간별 속도 & 이동수단 요약", expanded=False):
        if st.session_state.active_source == "sample":
            st.caption("이동수단 예측에만 15초 간격으로 보간한 위치를 사용해요. 직선으로 추정한 위치라 실제 속도 변화와 다를 수 있어요.")
        render_motion(stats)
    with st.expander("이 날짜의 기록 내려받기"):
        show_export(day,day_segments,stats)
    gaps = prediction_gaps(day_segments, stats.stops)
    if gaps:
        with st.expander(f"이동수단을 알 수 없는 구간 {len(gaps)}개", expanded=False):
            st.dataframe(gaps, hide_index=True, width="stretch")


def render_motion(stats):
    """언제 어떤 이동수단으로 얼마나 빨리 움직였는지 시간축 그래프와 표로 보여 준다."""
    st.subheader("이동 흐름")
    legs = flat_legs(stats)
    if not legs:
        st.info("AI가 이동수단을 예측하려면 1분 안에 위치가 4개 이상 기록된 경로가 필요합니다.")
        return
    leg_df = pd.DataFrame(
        {
            "시작": leg.start, "끝": leg.end, "이동수단": leg.label,
            "평균 속도 (km/h)": round(leg.speed_kmh, 1), "거리 (km)": round(leg.distance_m / 1000, 2),
        }
        for leg in legs
    )
    colors = {leg.label: MODE_COLORS[leg.mode] for leg in legs}
    chart = alt.Chart(leg_df).mark_bar(opacity=0.9).encode(
        x=alt.X("시작:T", title="시각", axis=alt.Axis(format="%H:%M")),
        x2="끝:T",
        y=alt.Y("평균 속도 (km/h):Q", scale=alt.Scale(domainMin=0)),
        color=alt.Color("이동수단:N", scale=alt.Scale(domain=list(colors), range=list(colors.values())),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=[
            alt.Tooltip("이동수단:N"), alt.Tooltip("시작:T", format="%H:%M"), alt.Tooltip("끝:T", format="%H:%M"),
            alt.Tooltip("평균 속도 (km/h):Q"), alt.Tooltip("거리 (km):Q"),
        ],
    ).properties(height=220)
    st.altair_chart(chart, width="stretch")

    total_minutes = sum(stats.mode_minutes.values())
    summary_df = pd.DataFrame(
        {
            "이동수단": mode_label(mode), "시간 (분)": minutes,
            "비율 (%)": round(minutes / total_minutes * 100, 1) if total_minutes else 0.0,
        }
        for mode, minutes in sorted(stats.mode_minutes.items(), key=lambda item: -item[1])
    )
    st.dataframe(summary_df, hide_index=True, width="stretch")

    metrics = load_metrics()
    if metrics:
        st.caption(
            "GPS 기록을 1분씩 나눠서 얼마나 빠르게 움직였는지, 얼마나 자주 멈췄는지 등을 보고 이동수단을 추정해요. "
            f"학습에 쓰지 않은 {metrics['held_out_user_count']}명의 기록에서 정확도는 "
            f"{metrics['accuracy'] * 100:.1f}%였어요. 버스와 자동차, 지하철과 도보는 서로 헷갈릴 수 있어요."
        )


def group_place_visits(visits, route_days, radius):
    sessions = defaultdict(list)
    for day, records in sorted(visits.items()):
        points = sorted(
            (point for segment in route_days.get(day, ()) for point in segment
             if point.kind == "path" and point.timestamp is not None),
            key=lambda point: point.timestamp,
        )
        times = [point.timestamp for point in points]
        by_place = defaultdict(list)
        for stop, group in sorted(records, key=lambda record: record[0].start):
            by_place[group].append(stop)
        for group, stops in by_place.items():
            anchors = {stop.coordinate for stop in stops}
            previous = None
            for stop in stops:
                merge = False
                if previous is not None:
                    gap = (stop.start - previous.end).total_seconds()
                    start = bisect_right(times, previous.end)
                    end = bisect_left(times, stop.start)
                    between = [previous.end, *times[start:end], stop.start]
                    continuous = all((b - a).total_seconds() <= MAX_GAP
                                     for a, b in zip(between, between[1:]))
                    other_stop = any(
                        key != group and previous.end <= other.start < stop.start
                        for other, key in records
                    )
                    outside = 0
                    for point in points[start:end]:
                        if all(haversine_meters(point.coordinate, xy) > max(100, radius) for xy in anchors):
                            outside += 1
                            if outside == 2:
                                break
                        else:
                            outside = 0
                    merge = 0 <= gap <= 1800 and continuous and not other_stop and outside < 2
                if merge:
                    sessions[group][-1].append(stop)
                else:
                    sessions[group].append([stop])
                previous = stop
    return sessions


def visit_counts(sessions):
    days = len({session[0].start.date() for session in sessions})
    stops = sum(len(session) for session in sessions)
    return f"방문 {days}일 · {len(sessions)}회 · 체류 지점 {stops}개"


def show_history(sessions, name):
    st.subheader(f"{name} 방문 내역")
    st.caption(visit_counts(sessions))
    st.caption("시각은 GPS 기록 기준이에요. 방문 시간에는 같은 장소 안에서 이동한 시간도 포함돼요.")
    for session in reversed(sessions):
        start, end = session[0].start, max(stop.end for stop in session)
        duration = duration_text((end - start).total_seconds() / 60)
        with st.expander(f"{start:%Y.%m.%d} · {start:%H:%M}–{end:%H:%M} · {duration} · 체류 {len(session)}개"):
            st.dataframe(pd.DataFrame([
                {"체류 시작": stop.start.strftime("%H:%M"),
                 "체류 끝": stop.end.strftime("%H:%M"),
                 "머문 시간": duration_text(stop.duration_seconds / 60)}
                for stop in session
            ]), hide_index=True, width="stretch")


def select_map_place(key):
    objects = st.session_state[key]["selection"]["objects"]
    for layer in ("core", "border", "areas"):
        if objects.get(layer):
            st.session_state["selected_cluster_key"] = int(objects[layer][0]["cluster"])
            return


def show_cluster_map(points, height=780, cluster_names=None, selected_cluster=None):
    frame = pd.DataFrame(points)
    palette = [
        (43, 108, 176), (192, 86, 33), (44, 122, 123), (107, 70, 193), (184, 50, 128),
        (104, 119, 46), (183, 121, 31), (76, 81, 191), (15, 118, 110), (155, 44, 44),
    ]
    noise_rgb = [71, 85, 105]
    outlines = []
    for cluster, members in frame[frame["cluster"] >= 0].groupby("cluster"):
        # 20m 여백을 두어 점이 일렬로 있는 군집도 영역으로 보이게 한다.
        lat_pad = 20 / 111_320
        lon_pad = lat_pad / max(0.01, math.cos(math.radians(members["lat"].mean())))
        padded = [
            [lon + lon_pad * math.cos(angle), lat + lat_pad * math.sin(angle)]
            for lon, lat in zip(members["lon"], members["lat"])
            for angle in (i * math.pi / 4 for i in range(8))
        ]
        hull = ConvexHull(padded)
        boundary = [padded[index] for index in hull.vertices]
        color = palette[int(cluster) % len(palette)]
        if selected_cluster is None:
            fill_a, stroke_a = 22, 145
        elif int(cluster) == selected_cluster:
            fill_a, stroke_a = 45, 235
        else:
            fill_a, stroke_a = 12, 70
        outlines.append({"cluster": int(cluster), "place_label": (cluster_names or {}).get(int(cluster), "장소"), "role_label": "클릭해서 방문 기록 보기", "boundary": boundary, "fill": [*color, fill_a], "stroke": [*color, stroke_a]})

    if "role" not in frame.columns:
        frame["role"] = frame["cluster"].map(lambda c: "core" if c >= 0 else "noise")
    frame["rgb"] = frame["cluster"].map(
        lambda c: list(palette[int(c) % len(palette)]) if c >= 0 else noise_rgb
    )
    frame["core_fill"] = frame["rgb"].map(lambda c: [*c, 125])
    frame["core_stroke"] = frame["rgb"].map(lambda c: [*c, 185])

    tech = is_tech_mode()
    names_map = cluster_names or {}
    role_text = (
        {"core": "핵심점 (Core)", "border": "경계점 (Border)", "noise": "노이즈 (Noise)"}
        if tech
        else {"core": "중심 위치", "border": "주변 위치", "noise": "가끔 들른 곳"}
    )
    frame["place_label"] = frame["cluster"].map(
        lambda c: names_map.get(int(c), f"군집 {int(c) + 1}" if tech else f"장소 {int(c) + 1}")
        if int(c) >= 0
        else ("노이즈" if tech else "가끔 들른 곳")
    )
    frame["role_label"] = frame["role"].map(lambda r: role_text.get(r, r))

    layers = []
    if outlines:
        layers.append(pdk.Layer(
            "PolygonLayer", outlines, id="areas", pickable=True, get_polygon="boundary", get_fill_color="fill",
            get_line_color="stroke", stroked=True, line_width_min_pixels=1.5,
        ))

    core_df = frame[frame["role"] == "core"]
    if not core_df.empty:
        layers.append(pdk.Layer(
            "ScatterplotLayer", core_df, id="core", get_position="[lon, lat]",
            get_fill_color="core_fill", filled=True, stroked=True,
            get_line_color="core_stroke", line_width_min_pixels=0.8,
            get_radius=12, radius_min_pixels=3.5, radius_max_pixels=7,
            pickable=True,
        ))

    border_df = frame[frame["role"] == "border"]
    if not border_df.empty:
        layers.append(pdk.Layer(
            "ScatterplotLayer", border_df, id="border", get_position="[lon, lat]",
            filled=False, stroked=True, get_line_color="rgb",
            line_width_min_pixels=2.2,
            get_radius=14, radius_min_pixels=5, radius_max_pixels=8,
            pickable=True,
        ))

    noise_df = frame[frame["role"] == "noise"].copy()
    if not noise_df.empty:
        noise_svg = (
            "data:image/svg+xml;charset=utf-8,"
            "<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' viewBox='0 0 32 32'>"
            "<circle cx='16' cy='16' r='11' fill='none' stroke='%23475569' "
            "stroke-width='3' stroke-dasharray='3.5,3.5'/></svg>"
        )
        noise_df["icon_data"] = [{"url": noise_svg, "width": 32, "height": 32, "anchorY": 16}] * len(noise_df)
        layers.append(pdk.Layer(
            "IconLayer", noise_df, id="noise", get_position="[lon, lat]",
            get_icon="icon_data", get_size=13, size_min_pixels=10, size_max_pixels=15,
            pickable=True,
        ))

    if selected_cluster is not None:
        focus_df = frame[frame["cluster"] == selected_cluster]
        if focus_df.empty:
            focus_df = frame[frame["cluster"] >= 0]
        if focus_df.empty:
            focus_df = frame
        view = pdk.data_utils.compute_view(focus_df[["lon", "lat"]].to_numpy(), view_proportion=0.72)
        view.zoom = max(11.0, min(view.zoom, 15.5))
    else:
        focus_df = frame[frame["cluster"] >= 0]
        if focus_df.empty:
            focus_df = frame
        view = pdk.data_utils.compute_view(focus_df[["lon", "lat"]].to_numpy(), view_proportion=0.88)
        view.zoom = min(view.zoom, 15.5)
    map_key = f"cluster-map-{selected_cluster}"
    st.pydeck_chart(
        pdk.Deck(
            layers=layers,
            initial_view_state=view,
            map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
            tooltip={
                "html": "<b>{place_label}</b><br/>{role_label}",
                "style": {
                    "backgroundColor": "white",
                    "color": "#1f2937",
                    "border": "1px solid #d1d5db",
                    "fontSize": "12px",
                },
            },
        ),
        height=height,
        key=map_key, selection_mode="single-object", on_select=lambda: select_map_place(map_key),
    )


def _render_visited_places_body(route_days, stop_min_minutes, job, disabled_msg, cluster_settings):
    radius, min_points, method, section = cluster_settings
    results = {}
    if job is not None:
        completed, total, results, error_count, done = job.snapshot()
        if not done:
            st.caption(f"장소명을 가져오고 있어요. {completed}/{total}")
    if disabled_msg:
        st.caption(disabled_msg)
    cluster_points = []
    visits = defaultdict(list)
    rows, unresolved_count = aggregate_place_visits(
        route_days, stop_min_minutes, results, cluster_points=cluster_points,
        cluster_radius_m=radius, cluster_min_points=min_points, method=method, visits=visits
    )
    if section != "방문 장소와 군집 분석":
        names = {row["_key"]: row["장소명"] for row in rows}
        merge = st.checkbox("20분 미만의 경유지를 포함해 이동 연결", value=True) if section == "반복 이동과 통학 경로" else True
        intervals = []
        trips, budgets = summarize(route_days, visits, names, 20 if merge else 0, intervals)
        with st.expander("기록 품질"):
            segments = [seg for group in route_days.values() for seg in group]
            raw = sum(map(len,segments))
            added = sum(len(prediction_points(seg))-sum(p.timestamp is not None for p in seg) for seg in segments)
            missing = sum(b["기록 부족"] for b in budgets)
            st.write(f"원본 {raw:,}점 · 이동수단 예측용 보간 {added:,}점")
            if budgets:
                st.write(f"기록일 {len(budgets)}일 · 분석 가능한 시간 {100-missing/(14.4*len(budgets)):.1f}% · 기록 부족 {duration_text(missing)}")
                st.caption("하루 중 기록 전후 시간과 체류·이동으로 확인하기 어려운 시간을 공백으로 계산해요.")
        if section == "생활 패턴 요약":
            show_overview(rows, trips, budgets, visits, names)
            if "links" in st.session_state:
                for col, dest, label in zip(st.columns(2), st.session_state.links, ["경로별 시간 차이 계산하기","요일별 시간표 확인하기"]):
                    col.page_link(dest,label=label)
        elif section == "반복 이동과 통학 경로":
            show_trips(trips)
        else:
            weekly_heatmap(intervals,route_days,names)
            show_budget(budgets)
            if st.toggle("날짜별 거리와 시간 비교"):
                show_multiday(route_days,stop_min_minutes)
        return True
    if not rows:
        st.info("체류 시간이 충분한 GPS 기록이 없어요.")
        return True
    point_count = sum(len(seg) for day in route_days.values() for seg in day)
    stay_count = sum(map(len, visits.values()))
    st.write(f"기록 {point_count:,}점 → 체류 구간 {stay_count:,}개 → {method} 입력 {len(cluster_points):,}점")
    st.caption(
        f"GPS 기록에서 반경 30m 안에 {stop_min_minutes:g}분 이상 머문 구간을 찾아요. "
        "기록이 10분 넘게 끊기면 구간을 나눠요. "
        "한 번 머물 때 시간순으로 최대 5점을 뽑고 소수점 다섯째 자리까지 같은 좌표는 한 번만 써요."
    )
    clusters = [row for row in rows if isinstance(row["_key"], int)]
    merged_count = len(clusters)
    st.caption(f"여러 좌표를 묶은 장소 {merged_count}곳 · 전체 {len(rows)}곳")

    list_col, map_col = st.columns([1.0, 1.35], gap="medium")
    with list_col:
        st.subheader("묶인 장소별 방문 기록")
        if not clusters:
            st.caption("이번 기록에서 여러 점이 한 장소로 묶인 곳은 없어요.")
        else:
            with st.container(height=540, border=False):
                for row in clusters:
                    with st.container(border=True):
                        st.text(row["장소명"])
                        if row["지역"]:
                            regions = " · ".join(row["지역"])
                            label = "걸쳐 있는 지역" if len(row["지역"]) > 1 else "지역"
                            st.caption(f"{label} · {regions}")
                        st.write(
                            f"방문 {row['방문 횟수']}회 · 총 체류 {row['총 체류 시간 (분)']:g}분 · "
                            f"중복을 뺀 표본 {row['체류 좌표 수']}개"
                        )
    with map_col:
        st.subheader(f"체류 지점 지도 ({method})")
        st.markdown(
            "색상: 군집 구분 · ● 군집(채운 원) · ◌ 노이즈(점선 원)"
            if method == "HDBSCAN"
            else "색상: 군집 구분 · ● 핵심점(채운 원) · ○ 경계점(테두리 원) · ◌ 노이즈(점선 원)"
        )
        show_cluster_map(cluster_points, height=520)
        st.caption("색 테두리는 같은 군집의 점을 감싼 범위예요.")

    top_visited = rows[0]
    top_stay = max(rows, key=lambda row: (row["총 체류 시간 (분)"], row["방문 횟수"]))
    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.metric("가장 자주 방문한 장소", top_visited["장소명"], delta=f"{top_visited['방문 횟수']}회", delta_color="off")
    with c2:
        with st.container(border=True):
            st.metric("가장 오래 머문 장소", top_stay["장소명"], delta=f"{top_stay['총 체류 시간 (분)']:.1f}분", delta_color="off")
    with c3:
        with st.container(border=True):
            st.metric("고유 방문 장소 수", f"{len(rows)}곳")

    st.subheader("방문 횟수 상위 장소")
    st.caption("막대나 표의 장소명을 누르면 OpenStreetMap이 새 탭에서 열려요.")
    top_df = pd.DataFrame(rows[:10]).drop(columns=["_key"])
    chart = alt.Chart(top_df).mark_bar().encode(
        x=alt.X("방문 횟수:Q", title="방문 횟수", scale=alt.Scale(domain=[0, max(1, int(top_df["방문 횟수"].max()))])),
        y=alt.Y("장소명:N", title="장소명", sort="-x"),
        href=alt.Href("지도 링크:N"),
        tooltip=[
            alt.Tooltip("장소명:N", title="장소명"),
            alt.Tooltip("방문 횟수:Q", title="방문 횟수"),
            alt.Tooltip("총 체류 시간 (분):Q", title="총 체류 시간 (분)"),
            alt.Tooltip("방문 일수:Q", title="방문 일수"),
        ],
    ).properties(
        height=max(220, len(top_df) * 34),
        usermeta={"embedOptions": {"loader": {"target": "_blank"}}},
    )
    st.altair_chart(chart, width="stretch")

    headers = ("순위", "장소명", "방문 횟수", "총 체류 시간 (분)", "평균 체류 (분)", "방문 일수", "최근 방문일")
    table_rows = ["<thead><tr>" + "".join(f"<th>{title}</th>" for title in headers) + "</tr></thead>"]
    table_rows.append("<tbody>")
    for rank, row in enumerate(rows, start=1):
        name = escape(row["장소명"])
        url = escape(row["지도 링크"], quote=True)
        link = f'<a href="{url}" target="_blank" rel="noopener noreferrer">{name}</a>'
        values = (
            rank, link, row["방문 횟수"], f"{row['총 체류 시간 (분)']:.1f}",
            f"{row['평균 체류 (분)']:.1f}", row["방문 일수"], escape(row["최근 방문일"]),
        )
        table_rows.append("<tr>" + "".join(f"<td>{value}</td>" for value in values) + "</tr>")
    table_rows.append("</tbody>")
    st.html("<table>" + "".join(table_rows) + "</table>")
    if unresolved_count:
        st.caption(f"장소명을 찾지 못한 체류 기록 {unresolved_count}건도 좌표로 묶었어요.")
    st.caption("출처 · [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)")
    return True


@st.fragment(run_every=1.5)
def _render_live_visited_places(route_days, stop_min_minutes, job, disabled_msg, cluster_settings):
    if job.done:
        st.rerun()
    _render_visited_places_body(route_days, stop_min_minutes, job, disabled_msg, cluster_settings)


def page_overview():
    page_visited_places("생활 패턴 요약")


def page_commute():
    page_visited_places("반복 이동과 통학 경로")


def page_budget():
    page_visited_places("시간 사용 분석")


@st.fragment(run_every=1.5)
def _watch_geocode_progress(job, initial_completed):
    completed, total, _, _, done = job.snapshot()
    if not done:
        st.caption(f"장소명을 가져오고 있어요. {completed}/{total}")
    if done or completed > initial_completed:
        st.rerun()


def _render_visited_places_summary(rows, unresolved_count):
    top_visited = rows[0]
    top_stay = max(rows, key=lambda row: (row["총 체류 시간 (분)"], row["방문 횟수"]))
    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.metric("가장 자주 방문한 장소", top_visited["장소명"], delta=f"{top_visited['방문 횟수']}회", delta_color="off")
    with c2:
        with st.container(border=True):
            st.metric("가장 오래 머문 장소", top_stay["장소명"], delta=f"{top_stay['총 체류 시간 (분)']:.1f}분", delta_color="off")
    with c3:
        with st.container(border=True):
            st.metric("고유 방문 장소 수", f"{len(rows)}곳")

    st.subheader("방문 횟수 상위 장소")
    st.caption("막대나 표의 장소명을 누르면 OpenStreetMap이 새 탭에서 열려요.")
    top_df = pd.DataFrame(rows[:10]).drop(columns=["_key"])
    chart = alt.Chart(top_df).mark_bar().encode(
        x=alt.X("방문 횟수:Q", title="방문 횟수", scale=alt.Scale(domain=[0, max(1, int(top_df["방문 횟수"].max()))])),
        y=alt.Y("장소명:N", title="장소명", sort="-x"),
        href=alt.Href("지도 링크:N"),
        tooltip=[
            alt.Tooltip("장소명:N", title="장소명"),
            alt.Tooltip("방문 횟수:Q", title="방문 횟수"),
            alt.Tooltip("총 체류 시간 (분):Q", title="총 체류 시간 (분)"),
            alt.Tooltip("방문 일수:Q", title="방문 일수"),
        ],
    ).properties(
        height=max(220, len(top_df) * 34),
        usermeta={"embedOptions": {"loader": {"target": "_blank"}}},
    )
    st.altair_chart(chart, width="stretch")

    headers = ("순위", "장소명", "방문 횟수", "총 체류 시간 (분)", "평균 체류 (분)", "방문 일수", "최근 방문일")
    table_rows = ["<thead><tr>" + "".join(f"<th>{title}</th>" for title in headers) + "</tr></thead>"]
    table_rows.append("<tbody>")
    for rank, row in enumerate(rows, start=1):
        name = escape(row["장소명"])
        url = escape(row["지도 링크"], quote=True)
        link = f'<a href="{url}" target="_blank" rel="noopener noreferrer">{name}</a>'
        values = (
            rank, link, row["방문 횟수"], f"{row['총 체류 시간 (분)']:.1f}",
            f"{row['평균 체류 (분)']:.1f}", row["방문 일수"], escape(row["최근 방문일"]),
        )
        table_rows.append("<tr>" + "".join(f"<td>{value}</td>" for value in values) + "</tr>")
    table_rows.append("</tbody>")
    st.html("<table>" + "".join(table_rows) + "</table>")
    if unresolved_count:
        st.caption(f"장소명을 찾지 못한 체류 기록 {unresolved_count}건도 좌표로 묶었어요.")
    st.caption("출처 · [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)")


def _get_cluster_settings():
    method = st.session_state.setdefault("cluster_method", "DBSCAN")
    radius = st.session_state.setdefault("cluster_radius_m", 100)
    min_points = st.session_state.setdefault("cluster_min_points", 15)
    return radius, min_points, method


def page_visited_places(section="방문 장소와 군집 분석"):
    tech = is_tech_mode()
    page_title = section if (section != "방문 장소와 군집 분석" or tech) else "자주 방문한 장소 분석"
    st.title({"생활 패턴 요약":"생활 패턴","시간 사용 분석":"시간 분석","반복 이동과 통학 경로":"이동 경로 비교","자주 방문한 장소 분석":"방문 장소"}.get(page_title,page_title))
    if section != "방문 장소와 군집 분석":
        route_days, _, _, params = render_analysis_controls(show_day_picker=False)
        if route_days is None:
            return
        stop_min_minutes = params
        radius, min_points, method = _get_cluster_settings()
        if tech:
            setting_detail = (
                f"{method} · 최소 군집 크기 {min_points}"
                if method == "HDBSCAN"
                else f"{method} · 이웃 거리 {radius:,}m · 최소 {min_points}점"
            )
            st.caption(f"장소 묶기 설정 · {setting_detail} (방문 장소와 군집 분석과 연동)")
        else:
            setting_detail = "자동 밀도 묶기" if method == "HDBSCAN" else f"반경 {radius:,}m 묶기"
            st.caption(f"장소 묶기 기준 · {setting_detail} (자주 방문한 장소 분석과 연동)")
        cluster_settings = (radius, min_points, method, section)
        job, disabled_msg = ensure_geocode_job(route_days, stop_min_minutes, settings=cluster_settings[:3])
        if job is not None and not job.done:
            _render_live_visited_places(route_days, stop_min_minutes, job, disabled_msg, cluster_settings)
        else:
            _render_visited_places_body(route_days, stop_min_minutes, job, disabled_msg, cluster_settings)
        return

    ensure_data_loaded()
    segments = st.session_state["active_segments"]
    errors = st.session_state["active_errors"]
    for error in errors:
        st.warning(error)
    if not segments:
        st.info("불러온 위치 기록이 없습니다. **홈**에서 샘플 기록을 선택하거나 GPX·Google 타임라인 JSON을 올려 주세요.")
        return

    route_days = split_route(segments)
    dates = get_sorted_days(route_days)
    if not dates:
        st.info("불러온 파일에 위치 기록이 없습니다.")
        return

    saved_radius, saved_min_points, saved_method = _get_cluster_settings()
    left_col, right_col = st.columns([1.0, 1.35], gap="medium")
    with left_col:
        with st.container(border=True):
            stop_min_minutes = st.slider(
                "최소 체류 시간 (분)", 1, 10, st.session_state["stop_min_minutes"], 1,
                help="GPX에서 반경 30 m 안에 이 시간 이상 머무르면 체류 지점으로 표시합니다.",
            )
            st.session_state["stop_min_minutes"] = stop_min_minutes
        with st.expander("장소 묶기", expanded=True):
            method_options = ["DBSCAN", "HDBSCAN"]
            method_labels = (
                {"DBSCAN": "DBSCAN", "HDBSCAN": "HDBSCAN"}
                if tech
                else {"DBSCAN": "거리 기준 묶기", "HDBSCAN": "밀도 기준 묶기 (자동)"}
            )
            method = st.radio(
                "군집 분석 방법" if tech else "가까운 장소 묶는 방식",
                method_options,
                index=method_options.index(saved_method) if saved_method in method_options else 0,
                format_func=method_labels.__getitem__,
                horizontal=True,
                help=(
                    "DBSCAN은 직접 정한 거리(eps)로, HDBSCAN은 주변 점의 밀도에 따라 군집을 묶어요."
                    if tech
                    else "거리 기준은 정한 반경 안을 한 장소로, 밀도 기준은 자주 모인 곳을 자동으로 묶어요."
                ),
            )
            presets = {"건물별":(25,3),"주변 장소별":(100,15),"생활권별":(2000,15),"직접 설정":(saved_radius,saved_min_points)}
            preset = st.selectbox("분석 범위",list(presets),index=list(presets.values()).index((saved_radius,saved_min_points)),key="place_scale")
            saved_radius, saved_min_points = presets[preset]
            distance_col, points_col = st.columns(2)
            with distance_col:
                radius = st.slider(
                    "이웃 거리 (m)" if tech else "같은 장소로 묶을 거리 (m)",
                    25, 5000, int(saved_radius), step=25,
                    disabled=method == "HDBSCAN" or preset != "직접 설정",
                    help=(
                        "DBSCAN 반경(eps)입니다. 값을 높이면 캠퍼스처럼 떨어져 있는 건물들도 한 군집으로 묶어요."
                        if tech
                        else "이 거리 안에 있는 지점들은 같은 장소로 묶어요. 넓힐수록 캠퍼스나 동네 단위로 묶입니다."
                    ),
                )
            with points_col:
                min_label = (
                    ("최소 점 수 (min_samples)" if method == "DBSCAN" else "최소 군집 크기 (min_cluster_size)")
                    if tech
                    else "최소 위치 개수"
                )
                min_points = st.slider(
                    min_label, 2, 60, int(saved_min_points), disabled=preset != "직접 설정",
                    help="서로 다른 체류 좌표를 기준으로 세요." if tech else "한 번 머무를 때 최대 다섯 위치를 사용해요.",
                )
            st.session_state["cluster_method"] = method
            st.session_state["cluster_radius_m"] = radius
            st.session_state["cluster_min_points"] = min_points

    job, disabled_msg = ensure_geocode_job(route_days, stop_min_minutes, settings=(radius, min_points, method))
    results = {}
    completed = 0
    done = True
    if job is not None:
        completed, _, results, _, done = job.snapshot()

    cluster_points = []
    visits = defaultdict(list)
    rows, unresolved_count = aggregate_place_visits(
        route_days, stop_min_minutes, results, cluster_points=cluster_points,
        cluster_radius_m=radius, cluster_min_points=min_points, method=method, visits=visits,
    )

    with left_col:
        if job is not None and not done:
            _watch_geocode_progress(job, completed)
        if disabled_msg:
            st.caption(disabled_msg)
        if not rows:
            st.info("체류 시간이 충분한 GPS 기록이 없어요.")
            return
        point_count = sum(len(seg) for day in route_days.values() for seg in day)
        stay_count = sum(map(len, visits.values()))
        if tech:
            st.write(f"GPS 좌표 {point_count:,}개 → 체류 구간 {stay_count:,}개 → {method} 입력 {len(cluster_points):,}점")
            st.caption(
                f"GPS 기록에서 반경 30m 안에 {stop_min_minutes:g}분 이상 머문 구간을 찾아요. "
                "기록이 10분 넘게 끊기면 구간을 나눠요. "
                "한 번 머물 때 시간순으로 최대 5점을 뽑고 소수점 다섯째 자리까지 같은 좌표는 한 번만 써요."
            )
        else:
            st.write(f"전체 위치 {point_count:,}개 중 머문 구간 {stay_count:,}개를 분석해 자주 간 장소를 묶었어요.")
            st.caption(f"반경 30m 안에 {stop_min_minutes:g}분 이상 머문 곳을 기준으로 계산해요.")
        clusters = [row for row in rows if isinstance(row["_key"], int)]
        valid_cluster_keys = {row["_key"] for row in clusters}
        selected_cluster = st.session_state.get("selected_cluster_key")
        scope = (method, radius, min_points, stop_min_minutes, hash(tuple(
            (stop.start, stop.end, stop.coordinate, group)
            for daily in visits.values() for stop, group in daily
        )))
        if st.session_state.get("visit_scope") != scope or selected_cluster not in valid_cluster_keys:
            st.session_state["visit_scope"] = scope
            selected_cluster = None
            st.session_state["selected_cluster_key"] = None
        st.caption(f"여러 좌표를 묶은 장소 {len(clusters)}곳 · 전체 {len(rows)}곳")

        st.subheader("묶인 장소별 방문 기록")
        st.caption("목록이나 지도에서 색이 있는 점 또는 구역을 누르면 방문 날짜와 시간이 나와요.")
        sessions = group_place_visits(visits, route_days, radius)
        if not clusters:
            st.caption("이번 기록에서 여러 점이 한 장소로 묶인 곳은 없어요.")
        else:
            with st.container(height=460, border=False):
                for row in clusters:
                    is_sel = selected_cluster == row["_key"]
                    lines = [f"**{row['장소명']}**"]
                    if row["지역"]:
                        regions = " · ".join(row["지역"])
                        label = "걸쳐 있는 지역" if len(row["지역"]) > 1 else "지역"
                        lines.append(f"{label} · {regions}")
                    if tech:
                        lines.append(
                            f"{visit_counts(sessions[row['_key']])} · 총 체류 {row['총 체류 시간 (분)']:g}분 · "
                            f"고유 표본 {row['체류 좌표 수']}개"
                        )
                    else:
                        lines.append(f"{visit_counts(sessions[row['_key']])} · 총 머문 시간 {row['총 체류 시간 (분)']:g}분")
                    if st.button(
                        "  \n".join(lines),
                        key=f"cluster-card-{row['_key']}",
                        width="stretch",
                        type="primary" if is_sel else "secondary",
                    ):
                        st.session_state["selected_cluster_key"] = None if is_sel else row["_key"]
                        st.rerun()

    with right_col:
        role_counts = Counter(p["role"] for p in cluster_points)
        n_core = role_counts.get("core", 0)
        n_border = role_counts.get("border", 0)
        n_noise = role_counts.get("noise", 0)
        map_hdr_left, map_hdr_right = st.columns([3.5, 1.2], vertical_alignment="center")
        with map_hdr_left:
            st.subheader(f"체류 지점 지도 ({method})" if tech else "자주 머문 장소 지도")
        with map_hdr_right:
            if selected_cluster is not None:
                if st.button("전체 군집 보기" if tech else "전체 장소 보기", width="stretch"):
                    st.session_state["selected_cluster_key"] = None
                    st.rerun()
        if tech:
            st.markdown(
                f"색상: 군집 구분 · ● 군집(채운 원) `{n_core:,}` · ◌ 노이즈(점선 원) `{n_noise:,}`"
                if method == "HDBSCAN"
                else f"색상: 군집 구분 · ● 핵심점(채운 원) `{n_core:,}` · ○ 경계점(테두리 원) `{n_border:,}` · ◌ 노이즈(점선 원) `{n_noise:,}`"
            )
        else:
            st.markdown(
                f"색상: 장소 구분 · ● 자주 머문 곳(채운 원) `{n_core:,}` · ◌ 가끔 들른 곳(점선 원) `{n_noise:,}`"
                if method == "HDBSCAN"
                else f"색상: 장소 구분 · ● 중심 위치(채운 원) `{n_core:,}` · ○ 주변 위치(테두리 원) `{n_border:,}` · ◌ 가끔 들른 곳(점선 원) `{n_noise:,}`"
            )
        cluster_names = {row["_key"]: row["장소명"] for row in rows if isinstance(row["_key"], int)}
        show_cluster_map(
            cluster_points,
            height=780,
            cluster_names=cluster_names,
            selected_cluster=selected_cluster,
        )
        st.caption(
            "색 테두리는 같은 군집의 점을 감싼 볼록 껍질(Convex Hull) 범위예요."
            if tech
            else "색 테두리는 같은 장소로 묶인 구역을 보여줘요."
        )

        if selected_cluster is not None:
            selected = next(row for row in clusters if row["_key"] == selected_cluster)
            show_history(sessions[selected_cluster], selected["장소명"])

    summary_rows = []
    for row in rows:
        history = sessions[row["_key"]]
        summary_rows.append({
            **row,
            "방문 횟수": len(history),
            "방문 일수": len({period[0].start.date() for period in history}),
            "체류 지점 수": sum(map(len, history)),
        })
    summary_rows.sort(key=lambda row: row["방문 횟수"], reverse=True)
    _render_visited_places_summary(summary_rows, unresolved_count)


def show_bar_chart(data, category, value, height):
    chart = alt.Chart(data).mark_bar().encode(
        x=alt.X(category, type="nominal", sort=None),
        y=alt.Y(value, type="quantitative", scale=alt.Scale(domain=[0, max(1.0, data[value].max())])),
        tooltip=[alt.Tooltip(category, type="nominal"), alt.Tooltip(value, type="quantitative")],
    )
    st.altair_chart(chart.properties(height=height), width="stretch")


def show_multiday(route_days, stop_min_minutes):
    dates = get_sorted_days(route_days)
    summary_rows = []
    for d in dates:
        day_segs = route_days.get(d, [])
        day_stats = analyze_day(day_segs, stop_min_minutes=stop_min_minutes)
        summary_rows.append(
            {
                "날짜": d.isoformat() if d is not None else "날짜 미상",
                "이동 거리 (km)": round(day_stats.distance_km, 2),
                "이동 시간 (분)": round(day_stats.moving_seconds / 60.0, 1),
                "정지 시간 (분)": round(day_stats.stopped_seconds / 60.0, 1),
                "체류 지점 수": len(day_stats.stops),
            }
        )
    summary_df = pd.DataFrame(summary_rows)
    if len(summary_df) > 1:
        show_bar_chart(summary_df, "날짜", "이동 거리 (km)", height=260)
    st.dataframe(summary_df, hide_index=True, width="stretch")


def show_export(day, day_segments, stats):
    day_slug = day.isoformat() if day is not None else "undated"
    markdown_log = build_markdown_log(day, stats)
    stops_csv = build_stops_csv(day, stats)
    day_gpx = export_gpx(day_segments)

    b1, b2, b3 = st.columns(3)
    with b1:
        st.download_button(
            "📝 이동 기록 내려받기 (Markdown)",
            data=markdown_log,
            file_name=f"day_replay_{day_slug}.md",
            mime="text/markdown",
            width="stretch",
        )
    with b2:
        st.download_button(
            "📊 체류 지점 내려받기 (CSV)",
            data=stops_csv,
            file_name=f"day_replay_stops_{day_slug}.csv",
            mime="text/csv",
            width="stretch",
        )
    with b3:
        st.download_button(
            "🗺️ GPX 내려받기",
            data=day_gpx,
            file_name=f"day_replay_{day_slug}.gpx",
            mime="application/gpx+xml",
            disabled=not day_segments,
            width="stretch",
        )

    with st.container(border=True):
        st.markdown(markdown_log)

    with st.expander(f"⏸️ 체류 지점 ({len(stats.stops)}곳)"):
        if stats.stops:
            stop_rows = [
                {
                    "번호": index,
                    "시작 시각": stop.start.strftime("%H:%M:%S"),
                    "종료 시각": stop.end.strftime("%H:%M:%S"),
                    "체류 시간 (분)": round(stop.duration_seconds / 60.0, 1),
                    "위도": round(stop.coordinate[0], 5),
                    "경도": round(stop.coordinate[1], 5),
                }
                for index, stop in enumerate(stats.stops, start=1)
            ]
            st.dataframe(pd.DataFrame(stop_rows), hide_index=True, width="stretch")
        else:
            st.info("현재 최소 체류 시간 기준에 해당하는 지점이 없습니다.")

    with st.expander(f"〰️ 경로 구간 요약 ({len(day_segments)}개)"):
        if day_segments:
            seg_rows = [
                {
                    "구간 번호": index,
                    "위치 개수": len(segment),
                    "시작 시각": segment[0].timestamp.strftime("%H:%M:%S") if segment[0].timestamp else "시각 미상",
                    "종료 시각": segment[-1].timestamp.strftime("%H:%M:%S") if segment[-1].timestamp else "시각 미상",
                }
                for index, segment in enumerate(day_segments, start=1)
            ]
            st.dataframe(pd.DataFrame(seg_rows), hide_index=True, width="stretch")
        else:
            st.info("이 날짜에 경로 기록이 없습니다.")


def main():
    st.set_page_config(page_title="Day Replay — 위치 기록 탐색기", page_icon="🗺️", layout="wide")
    ensure_data_loaded()

    commute_page = st.Page(page_commute,title="이동 경로 비교",icon="🚇")
    time_page = st.Page(page_budget,title="시간 분석",icon="⏱️")
    st.session_state["links"] = (commute_page,time_page)
    nav = st.navigation(
        {
            "시작": [
                st.Page(page_home, title="홈", icon="🏠", default=True),
            ],
            "분석": [
                st.Page(page_overview, title="생활 패턴", icon="📊"),
                st.Page(page_map_timeline, title="지도와 타임라인", icon="🗺️"),
                st.Page(
                    page_visited_places,
                    title="방문 장소",
                    icon="🏆",
                ),
                commute_page, time_page,
            ],
        }
    )
    if st.session_state.pop("open_demo",False):
        st.session_state.update(cluster_method="DBSCAN",cluster_radius_m=100,cluster_min_points=15,stop_min_minutes=2)
        st.session_state.pop("sample_picker",None)
        st.session_state.pop("home_source",None)
        st.switch_page(commute_page)
    if st.session_state["active_source"] == "sample":
        st.session_state.setdefault("sample_picker",st.session_state.active_sample)
        sample = st.sidebar.selectbox("샘플 기록", list(SAMPLES),
            format_func=SAMPLES.__getitem__, key="sample_picker")
        if sample != st.session_state["active_sample"]:
            activate_sample(sample)
        enabled = st.sidebar.toggle("샘플 장소명 자동 조회", value=st.session_state.get("sample_lookup", True),
            key="sample_lookup_toggle", help="끄면 카카오와 Nominatim에 새 장소 조회를 보내지 않아요.")
        st.session_state["sample_lookup"] = enabled
        if not enabled:
            cancel_lookup()
    sidebar_tech = st.sidebar.toggle(
        "전문 용어 보기",
        value=is_tech_mode(),
        key="sidebar_tech_mode",
        help="켜면 DBSCAN·핵심점·RMS 등 알고리즘과 통계 용어를 그대로 표시합니다.",
    )
    if sidebar_tech != is_tech_mode():
        st.session_state["tech_mode"] = sidebar_tech
        st.rerun()
    st.sidebar.caption(f"현재 기록 · {active_dataset_label()}")
    if kakao_api_key():
        st.sidebar.radio(
            "장소명 불러오기",
            [KAKAO_PROVIDER, OSM_PROVIDER],
            key="place_provider",
            help="체류 지점의 장소명을 어느 서비스에서 찾을지 고릅니다. 바꾸면 장소명을 다시 불러옵니다.",
        )
    uploaded = st.session_state["active_source"] == "upload"
    if uploaded and use_kakao():
        st.sidebar.checkbox(
            "업로드 기록의 체류 장소 자동 조회",
            key="kakao_places_enabled",
            help="켜면 체류 지점 좌표만 카카오맵 로컬 API로 보내 건물명이나 주소를 찾습니다.",
        )
    elif uploaded and not local_nominatim_endpoint():
        if all(private_nominatim_config()):
            st.sidebar.checkbox(
                "업로드 기록의 체류 장소 자동 조회",
                key="private_places_enabled",
                help="켜면 날짜를 고를 때마다 해당 날짜의 체류 지점 좌표만 전용 Nominatim 서버에 전송합니다.",
            )
        elif grading_gpx_checkbox_key() and os.getenv("NOMINATIM_REVERSE_URL", NOMINATIM_REVERSE_URL).strip():
            st.sidebar.checkbox(
                "개인정보 없는 채점용 기록",
                key=grading_gpx_checkbox_key(),
                help="켜면 날짜를 고를 때마다 체류 지점 좌표만 공개 Nominatim으로 보냅니다.",
            )
    nav.run()


if __name__ == "__main__":
    main()
