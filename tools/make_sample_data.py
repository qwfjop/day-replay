"""Day Replay 샘플 GPS 기록 만들기 (앱 실행에는 필요 없는 개발용 스크립트).

`tools/extract_osm.py`로 뽑은 OpenStreetMap 도로·인도·지하철 선로 위에서 서울대학교 학생의
바쁜 사흘을 시뮬레이션해 `sample_data/`에 GPX 세 개를 만든다.
걷기·달리기·자전거는 인도와 자전거길, 버스는 차도, 지하철은 2호선 선로를 따라 움직인다.

실행: python tools/make_sample_data.py <seoul_osm.json> sample_data
필요: numpy, networkx (Anaconda 기본 환경)
"""
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import random
import sys

import networkx as nx
import numpy as np

KST = timezone(timedelta(hours=9))
EARTH_RADIUS_M = 6_371_000.0
MOVE_STEP_S = 5
STAY_STEP_S = 30
# 날짜별 난수 씨앗: 같은 값이면 언제 실행해도 같은 샘플이 나온다.
SEEDS = {"2026-12-08": 20264208, "2026-12-09": 20261209, "2026-12-10": 20265210}

# 실제 장소 좌표 (OpenStreetMap 기준). 집은 봉천동 주택가의 임의 지점이다.
PLACES = {
    "집": (37.48176, 126.95784),
    "서울대입구역 버스정류장": (37.48085, 126.95262),
    "서울대입구역": (37.48122, 126.95272),
    "301동 공학관": (37.45000, 126.95189),
    "301동 식당": (37.45032, 126.95257),
    "302동 공학관": (37.44878, 126.95191),
    "자연과학대학 500동": (37.45932, 126.94832),
    "학생회관": (37.45926, 126.95054),
    "중앙도서관": (37.45925, 126.95201),
    "관정도서관": (37.45888, 126.95235),
    "강남역": (37.49804, 127.02798),
    "구레스시 강남": (37.49777, 127.02848),
    "스타벅스 강남": (37.49822, 127.02691),
    "도깨비포차": (37.47911, 126.95301),
    "맘c 커피": (37.47826, 126.95245),
    "정성": (37.47895, 126.95280),
    "홍대입구역": (37.55663, 126.92345),
    "과외 학생 집": (37.55389, 126.91991),
    "연남하라": (37.56080, 126.92326),
    "잠실역": (37.51322, 127.10014),
    "롯데월드몰": (37.51279, 127.10204),
    "도림천 신림": (37.48380, 126.93250),
    "도림천 서쪽": (37.48620, 126.92400),
    "낙성대공원": (37.47218, 126.95877),
    "낙성대역": (37.47709, 126.96201),
}

# 같은 장소를 다시 가도 앉는 자리나 들어가는 문이 조금씩 다르다 (m).
VISIT_SPREAD_M = {"집": 9, "중앙도서관": 14, "자연과학대학 500동": 14, "학생회관": 12, "301동 공학관": 12}

# 도로 종류별 가중치: 값이 작을수록 그 길을 더 좋아한다. 없는 종류는 지나가지 않는다.
FOOT = {"footway": 1.0, "path": 1.0, "pedestrian": 1.0, "living_street": 1.0, "cycleway": 1.05,
        "corridor": 1.0, "residential": 1.1, "service": 1.2, "unclassified": 1.1, "track": 1.2,
        "steps": 1.6, "tertiary": 1.25, "tertiary_link": 1.3, "secondary": 1.35, "secondary_link": 1.4,
        "primary": 1.45, "primary_link": 1.5}
BIKE = {"cycleway": 0.8, "residential": 1.0, "living_street": 1.1, "service": 1.2, "unclassified": 1.0,
        "tertiary": 1.0, "tertiary_link": 1.05, "secondary": 1.05, "secondary_link": 1.1, "primary": 1.1,
        "primary_link": 1.15, "path": 1.15, "track": 1.3, "pedestrian": 1.5, "footway": 1.7}
BUS = {"busway": 0.85, "trunk": 1.0, "trunk_link": 1.05, "primary": 1.0, "primary_link": 1.05,
       "secondary": 1.05, "secondary_link": 1.1, "tertiary": 1.15, "tertiary_link": 1.2,
       "unclassified": 1.4, "residential": 1.7, "service": 2.2}
# 버스가 도로 종류별로 낼 수 있는 최고 속도 (km/h)
BUS_CAP = {"busway": 45, "trunk": 45, "primary": 42, "secondary": 38, "tertiary": 32,
           "unclassified": 25, "residential": 22, "service": 20}
BIKE_CAP = {"footway": 10, "pedestrian": 10, "path": 12, "service": 14, "track": 12}


def dist_m(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, h)))


def offset(coord, east_m, north_m):
    lat, lon = coord
    return (lat + north_m / 111_320.0, lon + east_m / (111_320.0 * math.cos(math.radians(lat))))


class Network:
    """한 이동수단이 다닐 수 있는 길의 그래프와 가장 가까운 지점 찾기."""

    def __init__(self, coords, graph):
        if graph.is_directed():
            biggest = max(nx.strongly_connected_components(graph), key=len)
        else:
            biggest = max(nx.connected_components(graph), key=len)
        self.graph = graph.subgraph(biggest).copy()
        self.coords = coords
        self.ids = np.array(list(self.graph.nodes))
        points = np.array([coords[node] for node in self.ids])
        self.lat, self.lon = points[:, 0], points[:, 1]

    def nearest(self, coord):
        dy = (self.lat - coord[0]) * 111_320.0
        dx = (self.lon - coord[1]) * 111_320.0 * math.cos(math.radians(coord[0]))
        return int(self.ids[np.argmin(dx * dx + dy * dy)])

    def route(self, waypoints):
        """경유지를 차례로 지나는 최단 경로의 좌표와 구간별 도로 종류."""
        nodes = [self.nearest(point) for point in waypoints]
        path = [nodes[0]]
        for a, b in zip(nodes, nodes[1:]):
            path += nx.shortest_path(self.graph, a, b, weight="weight")[1:]
        coords = [self.coords[node] for node in path]
        kinds = [self.graph.edges[a, b]["kind"] for a, b in zip(path, path[1:])]
        return coords, kinds, path


def road_network(osm, coords, weights, *, directed=False, mode="foot"):
    graph = nx.DiGraph() if directed else nx.Graph()
    for road in osm["roads"]:
        kind = road["highway"]
        factor = weights.get(kind)
        if factor is None or road.get("area") == "yes":
            continue
        if mode == "foot" and road.get("foot") == "no":
            continue
        if mode == "bike" and road.get("bicycle") in ("no", "dismount"):
            continue
        if mode == "bus" and road.get("access") in ("no", "private") and road.get("bus") != "yes" \
                and road.get("psv") != "yes":
            continue
        oneway = directed and road.get("oneway") in ("yes", "true", "1", "-1")
        nodes = road["nodes"][::-1] if directed and road.get("oneway") == "-1" else road["nodes"]
        for a, b in zip(nodes, nodes[1:]):
            length = dist_m(coords[a], coords[b])
            graph.add_edge(a, b, weight=length * factor, kind=kind)
            if directed and not oneway:
                graph.add_edge(b, a, weight=length * factor, kind=kind)
    return Network(coords, graph)


def subway_network(osm, coords, line_prefix):
    rails = {way["id"]: way for way in osm["rails"]}
    way_ids = {member["ref"] for route in osm["routes"] if route["name"].startswith(line_prefix)
               for member in route["members"] if member["type"] == "w"}
    graph = nx.Graph()
    for way_id in way_ids & rails.keys():
        nodes = rails[way_id]["nodes"]
        for a, b in zip(nodes, nodes[1:]):
            graph.add_edge(a, b, weight=dist_m(coords[a], coords[b]), kind="subway")
    return Network(coords, graph)


def cumulative(coords):
    steps = [0.0] + [dist_m(a, b) for a, b in zip(coords, coords[1:])]
    return np.cumsum(steps)


def simulate(length, cap_at, accel, stops, rng, start_wait=0):
    """1초마다 (경과 초, 이동 거리)를 만든다. 멈출 곳(stops: 위치, 머무는 초) 앞에서는 미리 속도를 줄인다."""
    out = [(0, 0.0)]
    t, s, v, wobble = 0, 0.0, 0.0, 0.0
    for _ in range(int(start_wait)):
        t += 1
        out.append((t, s))
    for target, dwell in sorted(stops) + [(length, 0)]:
        while s < target - 0.05:
            wobble = 0.97 * wobble + rng.gauss(0, 0.012)
            limit = min(cap_at(s) * (1 + wobble), math.sqrt(2 * accel * (target - s)))
            v = min(limit, v + accel) if v < limit else max(limit, v - accel)
            v = max(v, 0.4)
            s = min(target, s + v)
            t += 1
            out.append((t, s))
        v = 0.0
        for _ in range(int(dwell)):
            t += 1
            out.append((t, s))
    return out


def spaced_stops(length, rng, every, chance, dwell, margin=40):
    """경로를 따라 신호등이나 정류장처럼 잠깐 서는 곳을 고른다."""
    stops, position = [], rng.uniform(*every)
    while position < length - margin:
        if rng.random() < chance:
            stops.append((position, rng.uniform(*dwell)))
        position += rng.uniform(*every)
    return stops


class Day:
    """하루 동안의 GPS 기록점을 시간 순서대로 쌓는다."""

    def __init__(self, day, start, rng, nets, stations, visits):
        self.rng, self.nets, self.stations, self.visits = rng, nets, stations, visits
        self.now = datetime.combine(day, datetime.strptime(start, "%H:%M").time(), KST)
        self.here = PLACES["집"]
        self.points = []
        self.log = []
        self.centers = {}
        self.noise = np.zeros(2)

    def add(self, when, coord):
        if self.points and when <= self.points[-1][0]:
            return
        self.points.append((when, coord))

    def center(self, place):
        """이번 방문에서 머물 자리. 두 번째 방문부터는 같은 장소 안에서 자리가 조금씩 달라진다."""
        if place not in self.centers:
            spread = VISIT_SPREAD_M.get(place, 4) * (self.visits.get(place, 0) > 0)
            angle = self.rng.uniform(0, 2 * math.pi)
            self.centers[place] = offset(PLACES[place], spread * math.cos(angle), spread * math.sin(angle))
        return self.centers[place]

    def stay(self, place, until):
        end = datetime.combine(self.now.date(), datetime.strptime(until, "%H:%M").time(), KST)
        end = max(end, self.now + timedelta(minutes=5))
        center = self.center(place)
        self.centers.pop(place)
        self.visits[place] = self.visits.get(place, 0) + 1
        self.log.append({"kind": "stay", "place": place, "start": self.now.isoformat(), "end": end.isoformat()})
        when = self.now
        while when < end:
            jitter = np.clip(np.random.default_rng(int(when.timestamp())).normal(0, 2.0, 2), -6, 6)
            self.add(when, offset(center, *jitter))
            when += timedelta(seconds=STAY_STEP_S)
        self.now, self.here = end, center

    def move(self, mode, coords, kinds, *, accel, cap, stops, noise_m, start_wait=0, label=""):
        coords = [self.here] + coords
        kinds = [kinds[0] if kinds else "connector"] + kinds
        distance = cumulative(coords)
        edges = np.array(distance[1:])

        def cap_at(s):
            index = min(int(np.searchsorted(edges, s)), len(kinds) - 1)
            return cap(kinds[index]) / 3.6

        track = simulate(distance[-1], cap_at, accel, stops(distance[-1]), self.rng, start_wait)
        times = np.array([t for t, _ in track], dtype=float)
        along = np.array([s for _, s in track])
        lats, lons = np.array([c[0] for c in coords]), np.array([c[1] for c in coords])
        start = self.now
        for second in np.arange(0, times[-1] + 1, MOVE_STEP_S):
            s = float(np.interp(second, times, along))
            lat, lon = float(np.interp(s, distance, lats)), float(np.interp(s, distance, lons))
            # GPS 오차는 순간마다 튀지 않고 천천히 흘러간다.
            self.noise = 0.9 * self.noise + math.sqrt(1 - 0.81) * np.array([self.rng.gauss(0, noise_m) for _ in "xy"])
            self.add(start + timedelta(seconds=float(second)), offset((lat, lon), *self.noise))
        self.now = start + timedelta(seconds=float(times[-1]))
        self.here = coords[-1]
        minutes = times[-1] / 60
        self.log.append({"kind": mode, "label": label, "start": start.isoformat(), "end": self.now.isoformat(),
                         "km": round(distance[-1] / 1000, 2), "kmh": round(distance[-1] / 1000 / (minutes / 60), 1)})

    def walk(self, *targets, run=False):
        coords, kinds, _ = self.nets["foot"].route([self.here] + [PLACES[t] for t in targets])
        coords.append(self.center(targets[-1]))
        kinds.append("footway")
        pace = self.rng.uniform(7.8, 8.8) if run else self.rng.uniform(4.4, 5.3)
        self.move("run" if run else "walk", coords, kinds, accel=1.5 if run else 1.2, cap=lambda _: pace,
                  stops=lambda length: spaced_stops(length, self.rng, (500, 800) if run else (220, 420),
                                                    0.35 if run else 0.5, (6, 20) if run else (12, 45)),
                  noise_m=3.5, label=" → ".join(targets))

    def bike(self, target):
        coords, kinds, _ = self.nets["bike"].route([self.here, PLACES[target]])
        coords.append(self.center(target))
        kinds.append("footway")
        top = self.rng.uniform(15, 18)
        self.move("bike", coords, kinds, accel=0.8, cap=lambda kind: min(top, BIKE_CAP.get(kind, top)),
                  stops=lambda length: spaced_stops(length, self.rng, (380, 700), 0.6, (15, 40)),
                  noise_m=4.0, label=target)

    def bus(self, target):
        coords, kinds, _ = self.nets["bus"].route([self.here, PLACES[target]])
        self.move("bus", coords, kinds, accel=1.0, cap=lambda kind: BUS_CAP.get(kind.replace("_link", ""), 25),
                  stops=lambda length: (spaced_stops(length, self.rng, (380, 600), 0.85, (15, 35))
                                        + spaced_stops(length, self.rng, (500, 900), 0.5, (20, 55))),
                  noise_m=5.0, start_wait=self.rng.uniform(30, 95), label=target)

    def subway(self, target):
        net = self.nets["line2"]
        coords, kinds, path = net.route([self.here, PLACES[target]])
        distance = cumulative([self.here] + coords)

        # 지나가는 역마다 25~40초 선다. 출발역과 도착역은 뺀다.
        def station_stops(_length):
            stops = []
            for name, coord in self.stations:
                gaps = [dist_m(coord, point) for point in coords]
                index = int(np.argmin(gaps))
                position = float(distance[index + 1])
                if gaps[index] < 150 and 300 < position < distance[-1] - 300 \
                        and all(abs(position - other) > 300 for other, _ in stops):
                    stops.append((position, self.rng.uniform(25, 40)))
            return stops

        top = self.rng.uniform(58, 66)
        self.move("subway", coords, kinds, accel=0.8, cap=lambda _: top, stops=station_stops,
                  noise_m=6.0, start_wait=self.rng.uniform(35, 95), label=target)


def write_gpx(path, points):
    rows = [f'<trkpt lat="{lat:.6f}" lon="{lon:.6f}"><time>{when.isoformat()}</time></trkpt>'
            for when, (lat, lon) in points]
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Day Replay sample">'
                    "<trk><name>Day Replay 샘플</name><trkseg>\n" + "\n".join(rows) + "\n</trkseg></trk></gpx>\n",
                    encoding="utf-8")


def campus_to_station(day, stop):
    """캠퍼스 건물에서 버스를 타고 서울대입구역으로 간다."""
    day.walk(stop)
    day.bus("서울대입구역 버스정류장")
    day.walk("서울대입구역")


def day_one(day):
    # 화요일: 새벽 도림천 달리기, 공학관 수업, 도서관, 저녁엔 강남, 밤에는 샤로수길
    day.stay("집", "06:50")
    day.walk("도림천 신림", "도림천 서쪽", "도림천 신림", "집", run=True)
    day.stay("집", "08:10")
    day.walk("서울대입구역 버스정류장")
    day.bus("301동 공학관")
    day.walk("301동 공학관")
    day.stay("301동 공학관", "10:15")
    day.walk("자연과학대학 500동")
    day.stay("자연과학대학 500동", "12:00")
    day.walk("학생회관")
    day.stay("학생회관", "12:45")
    day.walk("중앙도서관")
    day.stay("중앙도서관", "17:10")
    campus_to_station(day, "중앙도서관")
    day.subway("강남역")
    day.walk("구레스시 강남")
    day.stay("구레스시 강남", "19:30")
    day.walk("스타벅스 강남")
    day.stay("스타벅스 강남", "21:05")
    day.walk("강남역")
    day.subway("서울대입구역")
    day.walk("도깨비포차")
    day.stay("도깨비포차", "22:35")
    day.walk("집")
    day.stay("집", "23:40")


def day_two(day):
    # 수요일: 자전거로 등교, 도서관·연구실·팀플, 샤로수길 카페, 홍대 과외, 연남동 저녁
    day.stay("집", "07:40")
    day.bike("관정도서관")
    day.stay("관정도서관", "10:40")
    day.walk("학생회관")
    day.stay("학생회관", "11:00")
    day.walk("자연과학대학 500동")
    day.stay("자연과학대학 500동", "12:10")
    day.walk("301동 식당")
    day.stay("301동 식당", "13:05")
    day.walk("302동 공학관")
    day.stay("302동 공학관", "15:40")
    day.walk("302동 공학관")
    day.bus("서울대입구역 버스정류장")
    day.walk("맘c 커피")
    day.stay("맘c 커피", "17:15")
    day.walk("서울대입구역")
    day.subway("홍대입구역")
    day.walk("과외 학생 집")
    day.stay("과외 학생 집", "20:00")
    day.walk("연남하라")
    day.stay("연남하라", "21:10")
    day.walk("홍대입구역")
    day.subway("서울대입구역")
    day.walk("집")
    day.stay("집", "23:30")


def day_three(day):
    # 목요일: 낙성대공원 달리기, 실험, 도서관, 조교 면담, 잠실 롯데월드몰, 샤로수길 야식
    day.stay("집", "06:40")
    day.walk("낙성대공원", "낙성대역", "집", run=True)
    day.stay("집", "08:20")
    day.walk("서울대입구역 버스정류장")
    day.bus("자연과학대학 500동")
    day.walk("자연과학대학 500동")
    day.stay("자연과학대학 500동", "11:55")
    day.walk("학생회관")
    day.stay("학생회관", "12:40")
    day.walk("중앙도서관")
    day.stay("중앙도서관", "15:30")
    day.walk("301동 공학관")
    day.stay("301동 공학관", "17:30")
    campus_to_station(day, "301동 공학관")
    day.subway("잠실역")
    day.walk("롯데월드몰")
    day.stay("롯데월드몰", "21:10")
    day.walk("잠실역")
    day.subway("서울대입구역")
    day.walk("정성")
    day.stay("정성", "22:45")
    day.walk("집")
    day.stay("집", "23:35")


def main(osm_path, out_dir, seed_shift=0):
    osm = json.loads(Path(osm_path).read_text(encoding="utf-8"))
    coords = {int(node): tuple(value) for node, value in osm["coords"].items()}
    for road in osm["roads"] + osm["rails"]:
        road["nodes"] = [int(node) for node in road["nodes"]]
    nets = {
        "foot": road_network(osm, coords, FOOT),
        "bike": road_network(osm, coords, BIKE, mode="bike"),
        "bus": road_network(osm, coords, BUS, directed=True, mode="bus"),
        "line2": subway_network(osm, coords, "서울 지하철 2호선:"),
    }
    stations = [(s["name"], (s["lat"], s["lon"])) for s in osm["stations"]
                if s.get("station") == "subway" or s.get("subway") == "yes"]
    out = Path(out_dir)
    out.mkdir(exist_ok=True)
    manifest, visits = {}, {}
    plans = [("2026-12-08", "06:30", day_one), ("2026-12-09", "07:10", day_two), ("2026-12-10", "06:20", day_three)]
    for label, start, plan in plans:
        rng = random.Random(SEEDS[label] + int(seed_shift))
        day = Day(datetime.fromisoformat(label).date(), start, rng, nets, stations, visits)
        plan(day)
        write_gpx(out / f"day_replay_sample_{label}.gpx", day.points)
        manifest[label] = day.log
        moves = [entry for entry in day.log if entry["kind"] != "stay"]
        print(label, "points", len(day.points), "stays", len(day.log) - len(moves), "moves", len(moves))
        for entry in moves:
            print(f"   {entry['start'][11:16]}–{entry['end'][11:16]} {entry['kind']:6} "
                  f"{entry['km']:5.2f} km {entry['kmh']:5.1f} km/h → {entry['label']}")
    (out / "plan.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
