"""Load Finn or reproduce the original one-month and three-day samples."""
from zipfile import ZipFile
from datetime import datetime, timedelta
from random import Random
from xml.etree import ElementTree as ET
from bisect import bisect_left
from functools import lru_cache


@lru_cache(maxsize=1)
def november(folder):
    rng = Random(28)
    templates = []
    for path in sorted(folder.glob("day_replay_sample_*.gpx")):
        points = [(datetime.fromisoformat(p.findtext("time")), float(p.get("lat")), float(p.get("lon")))
                  for p in ET.parse(path).iter("trkpt")]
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


@lru_cache(maxsize=1)
def finn(folder):
    with ZipFile(folder / "finn.zip") as archive:
        return tuple((name, archive.read(name)) for name in archive.namelist())
