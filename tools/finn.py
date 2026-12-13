"""Generate reproducible synthetic GPX. Run after finn_routes.py with trusted local graphs.
Geometry © OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright
"""

from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from random import Random
from zipfile import ZipInfo, ZipFile, ZIP_DEFLATED
import pickle
import sys
import numpy as np
from make_sample_data import offset, cumulative, KST

# Approximate entrances, not a person's home or actual observations.
P = {
    # Snap to the eastbound Line 6 track to avoid an artificial Eungam loop.
    "hap6": (37.5492052, 126.9134584),
    "sindang6": (37.56593, 127.01621),
    "sindang2": (37.56563, 127.01967),
    "ddp2": (37.56588, 127.00816),
    "ddp": (37.56661, 127.00898),
    "park": (37.56788, 127.00935),
    "market": (37.57024, 127.00579),
    "stream": (37.56937, 127.00855),
    "dinner": (37.56740, 127.00745),
    "home": (37.54819, 126.91178),
    "hap": (37.55008, 126.91464),
    "sillim": (37.48424, 126.9297),
    "gate": (37.48122, 126.95272),
    "mt": (37.46877, 126.94522),
    "26": (37.45881, 126.95029),
    "library": (37.45925, 126.95201),
    "hall": (37.45926, 126.95054),
    "301": (37.45000, 126.95189),
    "302": (37.44878, 126.95191),
    "30": (37.45706, 126.95002),
    "seoul": (37.554, 126.9705),
    "dj": (36.33153, 127.43469),
    "kaist": (36.37215, 127.36038),
    "main": (36.32773, 127.42729),
    "dcc": (36.37534, 127.39222),
    "lotte": (36.3406, 127.3895),
    "bakery": (36.3322, 127.4341),
    "hotel": (36.3586, 127.3425),
}
OUTINGS = [
    # Yeouido, Yeongdeungpo, Hongdae, Konkuk University, Gwanghwamun,
    # Myeongnyundang/Daehangno, Namsan, Seoul Station, Yongsan
    [(37.52601, 126.92824), (37.52529, 126.92531), (37.5259, 126.9215), (37.5285, 126.9336)],
    [(37.5156, 126.907), (37.5174, 126.9036), (37.5216, 126.9051)],
    [(37.553, 126.924), (37.5582, 126.9245), (37.562, 126.925), (37.5477, 126.9229)],
    [(37.5407, 127.0793), (37.541, 127.066), (37.549, 127.081)],
    [(37.5709, 126.9777), (37.5726, 126.9769), (37.5788, 126.977), (37.569, 126.9785)],
    [(37.58612, 126.99574), (37.5885, 126.993), (37.5824, 127.0019), (37.5805, 127.0028)],
    [(37.562, 126.985), (37.5566, 126.984), (37.5512, 126.9882)],
    [P["seoul"], (37.5562, 126.969), (37.559, 126.975)],
    [(37.5298, 126.9648), (37.5291, 126.9659), (37.5239, 126.9805)],
]
for i, group in enumerate(OUTINGS):
    P.update({f"{i}-{j}": xy for j, xy in enumerate(group)})


@lru_cache(None)
def network(mode):
    with (Path(sys.argv[1]) / (mode + ".net")).open("rb") as f:
        return pickle.load(f)


@lru_cache(None)
def route(a, b, mode):
    points = [P[a], P[b]]
    if mode == "train":
        points.insert(1, (36.79234, 127.105))
    path = [P[a], *network(mode).route(points)[0], P[b]]
    return cumulative(path), np.asarray(path)


# Day offset, departure hour, outbound choice, optional stop after the meeting.
DDP_DAYS = {
    4: (16, "direct", "park"),
    5: (15, "bike", None),
    12: (16, "direct", "market"),
    18: (18, "walk", None),
    23: (18, "transfer", None),
    25: (13, "bus", "stream"),
    32: (16, "direct", None),
    38: (18, "walk", "dinner"),
    40: (14, "direct", None),
    60: (17, "transfer", None),
    61: (17, "walk", None),
    67: (16, "direct", "park"),
    70: (18, "transfer", None),
    74: (17, "bus", None),
    82: (17, "walk", None),
    89: (17, "direct", "dinner"),
}


class Day:
    def __init__(self, date, start, rng):
        self.date, self.here, self.r = date, start, rng
        self.sec, self.rows = 0, []

    def point(self, xy, jitter=5):
        if self.sec >= 86400:
            raise ValueError((self.date, self.here, self.sec))
        lat, lon = offset(xy, self.r.uniform(-jitter, jitter), self.r.uniform(-jitter, jitter))
        t = self.date + timedelta(seconds=self.sec)
        self.last_time = self.sec
        self.rows.append(f'<trkpt lat="{lat:.6f}" lon="{lon:.6f}"><time>{t.isoformat()}</time></trkpt>')

    def stay(self, minutes):
        xy = offset(P[self.here], self.r.uniform(-8, 8), self.r.uniform(-8, 8))
        end = self.sec + int(minutes * 60)
        if self.rows and self.last_time == self.sec:
            self.rows.pop()
        self.point(xy)
        while end - self.sec > 540:
            self.sec += self.r.randint(185, 515)
            if self.r.random() > 0.018 or self.here == "ddp":
                self.point(xy, self.r.choice([5, 7, 9]))
        self.sec = end
        self.point(xy)

    def go(self, dest, mode="foot"):
        dist, path = route(self.here, dest, mode)
        speed = {
            "foot": 1.25,
            "bus": self.r.uniform(3.6, 4.7) if "ddp" in (self.here, dest) else 5.5,
            "bike": 3.9,
            "line2": 9,
            "line6": 8,
            "sillim": 7,
            "train": 43,
            "daejeon": 6,
        }[mode]
        duration = max(65, round(self.r.uniform(0.87, 1.16) * dist[-1] / speed))
        end = self.sec + duration
        while True:
            step = self.r.randint(45, 175)
            if mode in ("line2", "line6", "sillim", "train") and self.r.random() < 0.29:
                step = self.r.randint(185, 440)
            if self.sec + step >= end - 20:
                break
            self.sec += step
            d = dist[-1] * (1 - (end - self.sec) / duration)
            self.point(
                tuple(np.interp(d, dist, col) for col in path.T), 65 if self.r.random() < 0.007 else 12
            )
        self.sec, self.here = end, dest

    def commute(self, variant, building, back=False):
        stops = [("home", None), ("hap", "foot")]
        if variant < 2:
            stops.append(("gate", "line2"))
        else:
            stops.extend([("sillim", "line2"), ("mt", "sillim")])
        stops.append((building, ["bus", "bike", "foot", "bike"][variant]))
        legs = [(a, b, m) for (a, _), (b, m) in zip(stops, stops[1:])]
        if back:
            legs = [(b, a, m) for a, b, m in reversed(legs)]
        for a, b, m in legs:
            if a not in ("home", building):
                wait = self.r.randint(2, 6)
                if m == "bus":
                    wait = self.r.randint(3, 9) + (7 if self.r.random() < 0.15 else 0)
                self.stay(wait)
            self.go(b, m)

    def ddp_leg(self, variant, back=False):
        if variant in ("bike", "bus"):
            self.go("home" if back else "ddp", variant)
            return
        if variant == "direct":
            legs = [("hap", "foot"), ("ddp2", "line2")]
        else:
            legs = [("hap6", "foot"), ("sindang6", "line6")]
            if variant == "transfer":
                legs.extend([("sindang2", "foot"), ("ddp2", "line2")])
        legs.append(("ddp", "foot"))
        if back:
            starts = ["home"] + [dest for dest, _ in legs[:-1]]
            legs = list(reversed([(a, mode) for a, (_, mode) in zip(starts, legs)]))
        for dest, mode in legs:
            if mode.startswith("line"):
                wait = self.r.randint(2, 6)
                if self.r.random() < 0.2:
                    wait += self.r.randint(3, 6)
                self.stay(wait)
            elif self.here not in ("home", "ddp"):
                self.stay(1)
            self.go(dest, mode)

    def ddp_meeting(self, i):
        hour, outbound, extra = DDP_DAYS[i]
        departure = hour * 60 + self.r.randint(-12, 18)
        assert self.here == "home" and departure * 60 - self.sec >= 1200
        self.stay(departure - self.sec // 60)
        self.ddp_leg(outbound)
        self.stay(self.r.randint(71, 132))
        if extra:
            self.go(extra)
            self.stay(self.r.randint(24, 45))
            self.go("ddp")
            self.stay(1)
        self.ddp_leg(
            (
                "bike"
                if outbound == "bike"
                else self.r.choice(["direct", "direct", "walk", "transfer", "bus"])
            ),
            back=True,
        )

    def outing(self, i):
        for j in range(len(OUTINGS[i])):
            dest = f"{i}-{j}"
            self.go(dest, "bus" if j == 0 or route(self.here, dest, "foot")[0][-1] > 2200 else "foot")
            self.stay(self.r.randint(27, 91))
        self.go("home", "bus")

    def campus(self, i):
        first = ["301", "26", "301", "30", "301"][self.date.weekday()]
        self.commute(i % 4, first)
        self.stay(self.r.randint(92, 150))
        self.go("hall")
        self.stay(self.r.randint(32, 62))
        self.go(["302", "30", "26", "301", "302"][self.date.weekday()])
        self.stay(self.r.randint(92, 165) + (55 if self.date.month == 11 else 0))
        self.go("library")
        self.stay(self.r.randint(125, 195) if self.date.month == 10 else self.r.randint(42, 94))
        self.commute(self.r.randrange(4), "library", True)

    def daejeon(self, i):
        if i != 53:
            self.go("seoul", "bus")
            self.stay(19)
            self.go("dj", "train")
            self.stay(9)
        for dest in {
            11: ["main", "kaist", "dcc"],
            52: ["kaist", "dcc", "hotel"],
            53: ["lotte", "main"],
            81: ["kaist", "lotte", "bakery"],
        }[i]:
            self.go(dest, "daejeon")
            self.stay(182 if dest == "kaist" else 34)
        if i != 52:
            self.go("dj", "daejeon")
            self.stay(12)
            self.go("seoul", "train")
            self.stay(9)
            self.go("home", "bus")


def generate(output):
    rng = Random(20260901)
    outing = 0
    with ZipFile(output, "w", ZIP_DEFLATED) as z:
        for i in range(91):
            date = datetime(2026, 9, 1, tzinfo=KST) + timedelta(days=i)
            day = Day(date, "hotel" if i == 53 else "home", rng)
            day.stay(rng.randint(420, 495))
            if i in (11, 52, 53, 81):
                day.daejeon(i)
            elif date.weekday() < 5 and i not in (23, 24, 32, 38, 70):
                day.campus(i)
            elif rng.random() < (0.51 if date.month == 10 else 0.92):
                day.stay(rng.randint(89, 180))
                day.outing(outing % len(OUTINGS))
                outing += 1
            if i in DDP_DAYS:
                # Advance the original random stream exactly as before, then replace only the evening.
                start = day.sec
                old_rows = day.rows.copy()
                day.stay((86399 - day.sec) / 60)
                day.sec = day.last_time = start
                day.rows = old_rows
                day.r = Random(20260901 + i)
                day.ddp_meeting(i)
            day.stay((86399 - day.sec) / 60)
            info = ZipInfo(f"finn_{date.date()}.gpx")
            z.writestr(
                info,
                '<gpx version="1.1" creator="Finn"><trk><trkseg>'
                + "".join(day.rows)
                + "</trkseg></trk></gpx>",
                compress_type=ZIP_DEFLATED,
            )
    print(outing, "outings")


if __name__ == "__main__":
    generate(sys.argv[2])
