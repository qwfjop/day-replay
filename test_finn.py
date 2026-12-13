"""Offline regression checks. No external lookup or private data."""

import unittest
from collections import defaultdict
from datetime import date, timedelta
from dataclasses import replace

import pandas as pd

import app
from app import summarize, route_labels, period_labels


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
        self.assertLess(len(app.asset("finn.zip")), 3_000_000)
        self.assertEqual(
            sum(any(p.coordinate[0] < 37 for s in day for p in s) for day in self.days.values()), 4
        )

    def test_sample_itinerary_modes(self):
        by_day = {}
        for day, segments in self.days.items():
            sample = [[replace(point, sample=True) for point in segment] for segment in segments]
            by_day[day] = [leg for legs in app.planned_sample_legs(sample).values() for leg in legs]
        commute = by_day[date(2026, 9, 1)]
        self.assertTrue({"Subway", "Bus"}.issubset({leg.mode for leg in commute}))
        trains = [leg for legs in by_day.values() for leg in legs if leg.mode == "Train"]
        self.assertEqual(len(trains), 6)
        self.assertTrue(all(min(leg.coords[0][0], leg.coords[-1][0]) < 37 <
                            max(leg.coords[0][0], leg.coords[-1][0]) for leg in trains))
        self.assertEqual(app.planned_sample_legs(self.days[date(2026, 9, 1)]), {})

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

    def test_ddp_visits(self):
        visits = defaultdict(list)
        rows, _ = app.aggregate_place_visits(self.days, 2, {}, visits=visits)
        meetings = [
            (day, key)
            for day, items in visits.items()
            for stop, key in items
            if app.haversine_meters(stop.coordinate, (37.56661, 127.00898)) < 50
        ]
        self.assertEqual(len({day for day, _ in meetings}), 16)
        self.assertEqual([sum(day.month == m for day, _ in meetings) for m in (9, 10, 11)], [6, 4, 6])
        self.assertEqual(len({key for _, key in meetings}), 1)
        names = {row["_key"]: row["장소명"] for row in rows}
        trips, _ = summarize(self.days, visits, names, 20)
        inbound = [t for t in trips if t["도착지"] == names[meetings[0][1]]]
        self.assertEqual(len(inbound), 16)
        self.assertEqual(len({t["출발지"] for t in inbound}), 1)
        self.assertGreaterEqual(len(set(route_labels([t["path"] for t in inbound]))), 2)

    def test_commute(self):
        visits = defaultdict(list)
        rows, _ = app.aggregate_place_visits(self.days, 2, {}, visits=visits)
        trips, _ = summarize(self.days, visits, {r["_key"]: r["장소명"] for r in rows}, 20)
        frame = pd.DataFrame([t for t in trips if "05:00" <= t["출발"] < "11:00"])
        pair = frame.value_counts(["출발지", "도착지"]).index[0]
        frame = frame[(frame["출발지"] == pair[0]) & (frame["도착지"] == pair[1])].copy()
        frame["경로"] = route_labels(frame.path.tolist())
        counts = frame["경로"].value_counts()
        self.assertGreaterEqual(len(counts), 2)
        self.assertGreaterEqual(counts.iloc[0], 10)


class SamplePickerTest(unittest.TestCase):
    def test_switch_samples_without_lookups(self):
        from streamlit.testing.v1 import AppTest

        ui = AppTest.from_file(app.__file__, default_timeout=25).run()
        self.assertEqual(ui.session_state["active_sample"], "finn")
        self.assertTrue(ui.session_state["sample_lookup"])
        self.assertFalse(ui.exception)
        self.assertEqual(len(app.split_route(ui.session_state["active_segments"])), 91)
        ui.radio(key="home_source").set_value("upload").run()
        ui.button[0].click().run()
        self.assertEqual(ui.session_state["home_source"], "sample")
        self.assertFalse(ui.exception)
