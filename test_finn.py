"""Offline regression checks. No external lookup or private data."""

import unittest
from collections import defaultdict
from datetime import date, timedelta

import pandas as pd

import app
from mobility import summarize, route_labels, station_hints, period_labels


class FinnTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        segments, errors = app.load_day(app.sample_uploads())
        if errors:
            raise ValueError(errors)
        cls.days = app.split_route(segments)

    def test_sample(self):
        self.assertEqual(sorted(self.days), [date(2026, 9, 1) + timedelta(days=i) for i in range(91)])
        points = [p for day in self.days.values() for seg in day for p in seg]
        self.assertTrue(25000 <= len(points) <= 35000)
        self.assertTrue(all(p.kind == "path" for p in points))
        self.assertTrue(all(a.timestamp < b.timestamp for a, b in zip(points, points[1:])))
        self.assertLess((app.SAMPLE_DIR / "finn.zip").stat().st_size, 3_000_000)
        self.assertEqual(
            sum(any(p.coordinate[0] < 37 for s in day for p in s) for day in self.days.values()), 4
        )

    def test_balanced_visits(self):
        for minimum in [2, 4]:
            expected = [
                s
                for day in self.days.values()
                for s in app.detect_stops(day, min_duration_s=minimum * 60)
            ]
            self.assertTrue(all(1 <= len(s.samples) <= 5 for s in expected))
            for method in ["DBSCAN", "HDBSCAN"]:
                points, visits = [], defaultdict(list)
                rows, _ = app.aggregate_place_visits(
                    self.days, minimum, {}, method=method, cluster_points=points, visits=visits
                )
                self.assertEqual(sum(row["방문 횟수"] for row in rows), len(expected))
                self.assertGreaterEqual(len({(p["lat"], p["lon"]) for p in points}), 1000)
                self.assertAlmostEqual(
                    sum(row["총 체류 시간 (분)"] for row in rows),
                    sum(s.duration_seconds for s in expected) / 60,
                    delta=0.051 * len(rows),
                )
                trips, budgets = summarize(
                    self.days, visits, {r["_key"]: r["장소명"] for r in rows}, 20
                )
                self.assertTrue(trips)
                self.assertEqual(len(budgets), 91)
                for day in budgets:
                    self.assertAlmostEqual(day["체류"] + day["이동 추정"] + day["기록 부족"], 1440)
                self.assertEqual(
                    len(set(period_labels(pd.DataFrame(budgets).set_index("날짜"), "월별"))), 3
                )

    def test_commute(self):
        visits = defaultdict(list)
        rows, _ = app.aggregate_place_visits(self.days, 2, {}, visits=visits)
        trips, _ = summarize(self.days, visits, {r["_key"]: r["장소명"] for r in rows}, 20)
        frame = pd.DataFrame([t for t in trips if "05:00" <= t["출발"] < "11:00"])
        pair = frame.value_counts(["출발지", "도착지"]).index[0]
        frame = frame[(frame["출발지"] == pair[0]) & (frame["도착지"] == pair[1])].copy()
        frame["경로"] = route_labels(frame.path.tolist())
        self.assertEqual(set(station_hints(frame)), {"관악산역", "서울대입구역"})
        self.assertGreaterEqual(frame["경로"].value_counts().min(), 10)


class SamplePickerTest(unittest.TestCase):
    def test_switch_samples_without_lookups(self):
        from streamlit.testing.v1 import AppTest

        ui = AppTest.from_file(app.__file__, default_timeout=25).run()
        self.assertEqual(ui.session_state["active_sample"], "short")
        ui.toggle(key="sample_lookup_toggle").set_value(False).run()
        for sample, count in [("month", 30), ("finn", 91), ("short", 3)]:
            ui.selectbox(key="sample_picker").set_value(sample).run()
            self.assertFalse(ui.exception)
            self.assertFalse(ui.session_state["sample_lookup"])
            self.assertEqual(len(app.split_route(ui.session_state["active_segments"])), count)
        ui.radio(key="home_source").set_value("upload").run()
        ui.button[0].click().run()
        self.assertEqual(ui.session_state["home_source"], "sample")
        self.assertFalse(ui.exception)
