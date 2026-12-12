"""공개 GPS 이동 기록으로 학습한 XGBoost 모델로 GPS 경로의 이동수단을 1분 단위로 예측한다."""

from functools import lru_cache
import json
from pathlib import Path

import numpy as np
import pandas as pd

MODEL_DIR = Path(__file__).parent / "models"
MODEL_PATH = MODEL_DIR / "transport_xgb.json"
METADATA_PATH = MODEL_DIR / "transport_metadata.json"
METRICS_PATH = MODEL_DIR / "transport_metrics.json"


@lru_cache(maxsize=1)
def load_model():
    """모델과 메타데이터를 한 번만 읽는다. 파일이나 xgboost를 쓸 수 없으면 None을 돌려준다."""
    if not (MODEL_PATH.is_file() and METADATA_PATH.is_file()):
        return None
    try:
        import xgboost as xgb

        booster = xgb.Booster()
        booster.load_model(str(MODEL_PATH))
    except Exception:
        return None
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    return booster, metadata


@lru_cache(maxsize=1)
def load_metrics():
    if not METRICS_PATH.is_file():
        return None
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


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
