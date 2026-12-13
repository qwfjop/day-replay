from datetime import date
from io import BytesIO
import json
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from app import (
    GeocodeJob,
    aggregate_place_visits,
    analyze_day,
    build_markdown_log,
    build_stops_csv,
    coord_key,
    detect_stops,
    haversine_meters,
    load_day,
    lookup_kakao,
    lookup_nominatim,
    ResolvedPlace,
    lookup_nominatim_public,
    read_track,
    run_geocode_job,
    sample_uploads,
    split_route,
)


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.gpx = b"""<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk>
        <trkseg>
          <trkpt lat="37.1" lon="127.1"><time>2026-12-10T14:59:00Z</time></trkpt>
          <trkpt lat="37.2" lon="127.2"><time>2026-12-10T15:01:00Z</time></trkpt>
        </trkseg>
        <trkseg><trkpt lat="37.3" lon="127.3"/></trkseg>
        </trk></gpx>"""

    def test_gpx_splits_at_local_midnight_and_keeps_untimed_segment(self):
        route = split_route(read_track(self.gpx))
        self.assertEqual(set(route), {date(2026, 12, 10), date(2026, 12, 11), None})
        self.assertEqual(route[date(2026, 12, 11)][0][0].timestamp.strftime("%H:%M"), "00:01")
        self.assertEqual(route[None][0][0].coordinate, (37.3, 127.3))

    def test_malformed_gpx_reports_error(self):
        tracks, errors = load_day(("bad.gpx", b"<gpx>"))
        self.assertEqual(tracks, [])
        self.assertEqual(len(errors), 1)

    def test_commons_photo_uses_public_entity_id_and_requires_attribution(self):
        from commons_photo import find_commons_photo
        page = {"title": "File:Example.jpg", "imageinfo": [{
            "mime": "image/jpeg",
            "thumburl": "https://thumb.wikimedia.org/thumb.jpg",
            "descriptionurl": "https://commons.wikimedia.org/wiki/File:Example.jpg",
            "extmetadata": {
                "LicenseShortName": {"value": "CC BY-SA 4.0"},
                "LicenseUrl": {"value": "//creativecommons.org/licenses/by-sa/4.0/"},
                "Artist": {"value": "<a href='/wiki/User:Example'>Example &amp; Co.</a>"},
            },
        }]}
        find_commons_photo.clear()
        with patch("commons_photo.urlopen", return_value=BytesIO(json.dumps({"query": {"pages": [page]}}).encode())) as fetch:
            photo = find_commons_photo("", "Q42")
            self.assertEqual(photo.credit, "Example & Co.")
            self.assertEqual(photo.license_name, "CC BY-SA 4.0")
            self.assertEqual(photo.license_url, "https://creativecommons.org/licenses/by-sa/4.0/")
            self.assertEqual(find_commons_photo("", "Q42"), photo)
            query = parse_qs(urlsplit(fetch.call_args.args[0].full_url).query)
            self.assertEqual(query["gsrsearch"], ["haswbstatement:P180=Q42"])
            self.assertNotIn("lat", query)
            fetch.assert_called_once()
        find_commons_photo.clear()
        del page["imageinfo"][0]["extmetadata"]["Artist"]
        with patch("commons_photo.urlopen", return_value=BytesIO(json.dumps({"query": {"pages": [page]}}).encode())):
            self.assertIsNone(find_commons_photo("", "Q42"))

    def test_private_nominatim_uses_authenticated_https(self):
        endpoint = "https://nominatim.example/reverse"
        coordinate = (37.52, 126.98)
        payload = {"category": "building", "name": "샘플 건물"}
        with patch("app.HTTPSConnection") as connect:
            connection = connect.return_value
            response = connection.getresponse.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = json.dumps(payload).encode()
            self.assertEqual(lookup_nominatim(coordinate, endpoint, token="test-token").name, "샘플 건물")
            connect.assert_called_once_with("nominatim.example", None, timeout=5)
            method, selector = connection.request.call_args.args
            self.assertEqual(method, "GET")
            self.assertEqual(
                parse_qs(urlsplit(selector).query),
                {"lat": ["37.52"], "lon": ["126.98"], "format": ["jsonv2"], "zoom": ["18"], "extratags": ["1"], "addressdetails": ["1"]},
            )
            self.assertEqual(connection.request.call_args.kwargs["headers"]["Authorization"], "Bearer test-token")
            with self.assertRaises(ValueError):
                lookup_nominatim(coordinate, "https://nominatim.openstreetmap.org/reverse", token="test-token")
            connect.assert_called_once()

    def test_nominatim_sample_lookup_uses_an_identified_request_and_caches_result(self):
        endpoint = "https://nominatim.example/reverse"
        payload = {"category": "historic", "name": "샘플 건물", "display_name": "샘플 주소"}
        lookup_nominatim_public.clear()
        with patch("app.urlopen", return_value=BytesIO(json.dumps(payload).encode())) as open_url:
            for _ in range(2):
                self.assertEqual(lookup_nominatim_public((37.52, 126.98), endpoint).name, "샘플 건물")
            open_url.assert_called_once()
            request = open_url.call_args.args[0]
            self.assertEqual(request.get_header("User-agent"), "DayReplay/1.0 (+https://github.com/qwfjop/day-replay)")
            self.assertEqual(
                parse_qs(urlsplit(request.full_url).query),
                {"lat": ["37.52"], "lon": ["126.98"], "format": ["jsonv2"], "zoom": ["18"], "extratags": ["1"], "addressdetails": ["1"]},
            )

    def test_kakao_lookup_prefers_building_name_then_address(self):
        building = {"documents": [{"road_address": {"building_name": "성균관 명륜당", "address_name": "서울 종로구 성균관로 31"}}]}
        address_only = {"documents": [{"road_address": None, "address": {"address_name": "서울 종로구 명륜3가 53"}}]}
        with patch("app.urlopen", side_effect=[BytesIO(json.dumps(payload).encode()) for payload in (building, address_only, {"documents": []})]) as open_url:
            self.assertEqual(lookup_kakao((37.5873, 126.9945), "test-key").name, "성균관 명륜당")
            self.assertEqual(lookup_kakao((37.5873, 126.9945), "test-key").name, "서울 종로구 명륜3가 53")
            self.assertIsNone(lookup_kakao((0.0, 0.0), "test-key"))
            request = open_url.call_args_list[0].args[0]
            self.assertEqual(request.get_header("Authorization"), "KakaoAK test-key")
            self.assertEqual(parse_qs(urlsplit(request.full_url).query), {"x": ["126.9945"], "y": ["37.5873"]})

    def test_haversine_distance_is_accurate(self):
        dist = haversine_meters((37.5759, 126.9769), (37.5849, 126.9769))
        self.assertAlmostEqual(dist, 1000.0, delta=15.0)

    def test_demo_multiday_analytics_stops_and_exports(self):
        segments, errors = load_day(sample_uploads("short"))
        self.assertEqual(errors, [])
        total_points = sum(len(seg) for seg in segments)
        self.assertGreaterEqual(total_points, 10000)
        self.assertLessEqual(total_points, 11500)
        route_days = split_route(segments)
        self.assertEqual(
            set(route_days),
            {date(2026, 12, d) for d in range(8, 11)},
        )

        day5_stats = analyze_day(route_days[date(2026, 12, 9)], stop_min_minutes=2.0)
        self.assertGreater(day5_stats.distance_km, 2.0)
        self.assertGreater(day5_stats.moving_seconds, 0)
        self.assertGreater(day5_stats.stopped_seconds, 0)
        self.assertEqual(len(day5_stats.stops), 10)
        self.assertGreater(day5_stats.mode_minutes["Walking"], 0)
        self.assertGreater(day5_stats.mode_minutes["Stopped"], 0)

        # AI가 예측한 이동 구간은 체류 시간과 겹치지 않고, 2호선을 두 번 탄 날에는 지하철이 나온다.
        from app import flat_legs
        for leg in flat_legs(day5_stats):
            for stop in day5_stats.stops:
                self.assertFalse(stop.start < leg.start < stop.end and stop.start < leg.end < stop.end)
        self.assertGreater(day5_stats.mode_minutes["Subway"], 30)
        self.assertGreater(day5_stats.mode_minutes["Bus"], 5)

        md = build_markdown_log(date(2026, 12, 9), day5_stats)
        self.assertIn("# Day Replay 이동 기록 — 2026-12-09", md)
        self.assertNotIn("고도", md)
        csv_text = build_stops_csv(date(2026, 12, 9), day5_stats)
        self.assertIn("stop_no,day,start,end,duration_min,lat,lon", csv_text)

    def test_full_route_export_preserves_endpoints(self):
        segments, errors = load_day(sample_uploads())
        self.assertFalse(errors)
        day_segments = split_route(segments)[date(2026, 11, 9)]
        from app import export_gpx
        exported = read_track(export_gpx(day_segments))
        for original, restored in zip(day_segments, exported):
            self.assertEqual(len(original), len(restored))
            for index in (0, -1):
                self.assertEqual(original[index].timestamp, restored[index].timestamp)
                self.assertAlmostEqual(original[index].coordinate[0], restored[index].coordinate[0], places=6)

    def test_mobile_timeline_formats_and_midnight_visit(self):
        android = {"semanticSegments": [{"startTime": "2026-12-05T23:50:00+09:00",
            "endTime": "2026-12-06T00:10:00+09:00",
            "visit": {"topCandidate": {"placeLocation": {"latLng": "37.5°, 127.0°"}}}}]}
        iphone = [{"startTime": "2026-12-05T08:00:00+09:00", "endTime": "2026-12-05T09:00:00+09:00",
            "timelinePath": [{"point": "geo:37.50,127.00", "durationMinutesOffsetFromStartTime": "5"},
                             {"point": "geo:37.51,127.00", "durationMinutesOffsetFromStartTime": "10"}]}]
        tracks, errors = load_day([("android.json", json.dumps(android).encode()),
                                   ("ios.json", json.dumps(iphone).encode()), ("invalid.json", b"{}")])
        self.assertEqual(len(errors), 1)
        days = split_route(tracks)
        first, second = date(2026, 12, 5), date(2026, 12, 6)
        self.assertEqual(days[first][0][0].timestamp.strftime("%H:%M"), "08:05")
        self.assertAlmostEqual(analyze_day(days[first]).stops[0].duration_seconds, 600, places=2)
        self.assertEqual(analyze_day(days[second]).stops[0].duration_seconds, 600)
        self.assertEqual(analyze_day(days[second]).distance_km, 0)
        places, _ = aggregate_place_visits(days, 2, {coord_key((37.5, 127.0)): ResolvedPlace("샘플 장소")})
        self.assertEqual(places[0]["방문 횟수"], 1)
        self.assertEqual(places[0]["방문 일수"], 2)

    def test_google_partial_path_preserves_uncovered_trip_endpoints(self):
        records = [
            {"startTime": "2026-12-05T23:00:00+09:00", "endTime": "2026-12-06T01:00:00+09:00",
             "activity": {"start": {"latLng": "37.5°, 127.0°"}, "end": {"latLng": "37.7°, 127.2°"}}},
            {"timelinePath": [{"point": "37.6°, 127.1°", "time": "2026-12-05T23:30:00+09:00"}]},
        ]
        segments, errors = load_day(("timeline.json", json.dumps(records).encode()))
        self.assertFalse(errors)
        days = split_route(segments)
        self.assertEqual(days[date(2026, 12, 6)][0][0].coordinate, (37.7, 127.2))
        self.assertEqual(analyze_day(days[date(2026, 12, 5)]).distance_km, 0)

    def test_segment_transport_uses_recorded_endpoints_and_ai_for_paths(self):
        from app import segment_transport
        recorded = [{"startTime": "2026-12-05T09:00:00+09:00", "endTime": "2026-12-05T09:05:00+09:00",
                     "activity": {"topCandidate": {"type": "IN_TRAIN"}}},
                    {"timelinePath": [{"point": "37.50°, 127.0°", "time": "2026-12-05T09:00:00+09:00"},
                                      {"point": "37.501°, 127.0°", "time": "2026-12-05T09:05:00+09:00"}]}]
        segments, errors = load_day(("android.json", json.dumps({"semanticSegments": recorded}).encode()))
        self.assertFalse(errors)
        self.assertEqual(segment_transport(segments[0]), "🚆 기차")
        gpx = read_track(b"""<gpx><trk><trkseg>
            <trkpt lat="37.50" lon="127.0"><time>2026-12-05T09:00:00+09:00</time></trkpt>
            <trkpt lat="37.501" lon="127.0"><time>2026-12-05T09:02:00+09:00</time></trkpt>
            <trkpt lat="37.505" lon="127.0"><time>2026-12-05T09:04:00+09:00</time></trkpt>
        </trkseg></trk></gpx>""")[0]
        # 1분에 기록점이 너무 적으면 AI가 예측하지 않는다.
        self.assertEqual(segment_transport(gpx), "❔ 이동수단 미상")
        self.assertEqual(segment_transport(gpx[:1]), "❔ 이동수단 미상")

    def test_area_search_includes_boundary_and_multiple_dates(self):
        from app import search_area
        segments = read_track(self.gpx)
        rows = search_area(split_route(segments), [[37.1, 127.1], [37.1, 127.3], [37.3, 127.3], [37.3, 127.1]])
        self.assertEqual([row["day"] for row in rows], [date(2026, 12, 10), date(2026, 12, 11)])
        self.assertEqual([row["count"] for row in rows], [1, 1])


    def test_detect_stops_respects_duration_threshold(self):
        segments, _ = load_day(sample_uploads())
        day5 = split_route(segments)[date(2026, 11, 9)]
        short_thresh = detect_stops(day5, min_duration_s=120.0)
        long_thresh = detect_stops(day5, min_duration_s=600.0)
        self.assertGreaterEqual(len(short_thresh), len(long_thresh))

    def test_coord_key_deduplicates_nearby_coordinates(self):
        self.assertEqual(coord_key((37.58112, 126.97812)), coord_key((37.58114, 126.97814)))
        self.assertNotEqual(coord_key((37.5811, 126.9781)), coord_key((37.5826, 126.9830)))

    def test_aggregate_place_visits_ranks_by_visits_then_stay_time(self):
        segments, _ = load_day(sample_uploads("short"))
        route_days = split_route(segments)
        # 사흘 동안 집에 머문 좌표 세 곳은 DBSCAN 최소 점 수(3)를 채워 한 장소로 묶인다.
        stops = {d: detect_stops(route_days[date(2026, 12, d)], min_duration_s=120.0) for d in (8, 9, 10)}
        homes = [stops[8][1], stops[9][0], stops[10][1]]
        place_map = {coord_key(stop.coordinate): ResolvedPlace("단골 카페") for stop in homes}
        place_map[coord_key(stops[9][1].coordinate)] = None
        rows, unresolved = aggregate_place_visits(route_days, 2.0, place_map)
        self.assertGreater(unresolved, 0)
        self.assertGreater(len(rows), 1)
        rows = [row for row in rows if row["장소명"] == "단골 카페"]
        self.assertTrue(rows)
        self.assertEqual(rows[0]["장소명"], "단골 카페")
        self.assertGreaterEqual(rows[0]["방문 횟수"], 2)
        self.assertGreaterEqual(rows[0]["방문 일수"], 2)
        self.assertEqual(rows[0]["최근 방문일"], "2026-12-10")
        self.assertTrue(rows[0]["지도 링크"].startswith("https://www.openstreetmap.org/?mlat="))
        self.assertIn("#map=18/", rows[0]["지도 링크"])

    def test_geocode_job_prioritizes_completes_and_respects_cancel(self):
        k1, k2, k3 = (37.58, 126.97), (37.58, 126.98), (37.53, 126.94)
        job = GeocodeJob(
            job_key=("test",),
            provider="공개 Nominatim",
            endpoint="https://nominatim.example/reverse",
            local=False,
            token="",
            total=3,
            queue=[(k1, k1), (k2, k2), (k3, k3)],
        )
        job.prioritize([k3])
        order = []

        def fake_lookup(coord, endpoint, *, local=False, token=""):
            order.append(coord)
            return f"장소-{len(order)}"

        with patch("app.lookup_nominatim_worker", side_effect=fake_lookup):
            run_geocode_job(job)

        completed, total, results, errors, done = job.snapshot()
        self.assertEqual((completed, total, errors, done), (3, 3, 0, True))
        self.assertEqual(order[0], k3)
        self.assertEqual(results[k3], "장소-1")

        cancelled = GeocodeJob(
            job_key=("cancel",),
            provider="공개 Nominatim",
            endpoint="https://nominatim.example/reverse",
            local=False,
            token="",
            total=2,
            queue=[(k1, k1), (k2, k2)],
        )
        cancelled.cancel.set()
        with patch("app.lookup_nominatim_worker", side_effect=fake_lookup) as mock_fn:
            run_geocode_job(cancelled)
            mock_fn.assert_not_called()
        self.assertFalse(cancelled.done)

    def test_month_bar_data_builds_calendar_days_and_highlights_active_day(self):
        from app import month_bar_data
        route_days = split_route(read_track(self.gpx))
        self.assertEqual(month_bar_data(route_days, None), [])
        bars = month_bar_data(route_days, date(2026, 12, 10))
        self.assertEqual(len(bars), 31)
        day10 = bars[9]
        day1 = bars[0]
        self.assertTrue(day10["selected"])
        self.assertTrue(day10["has_data"])
        self.assertFalse(day1["selected"])
        self.assertFalse(day1["has_data"])
        self.assertEqual(day1["km"], 0.0)


if __name__ == "__main__":
    unittest.main()
