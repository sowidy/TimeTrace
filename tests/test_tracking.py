"""客户端本地追踪的信任边界、持久收据与时间分桶。

注意：拆库前这里还有 ContractTests（服务端 API 契约：api.tracking_schemas）
和 TrackingMailTests（服务端 mail.tracking_report），已随服务端测试一起移到
TimeTraceServer（tests/test_tracking_contract.py）。"""
import json
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta
from unittest import mock
from uuid import uuid4

from browser.coordinator import BrowserCoordinator
from browser.protocol import parse_message, segment
from browser.sanitizer import normalize_host
from core import storage, site_storage, timeline, config as client_config


class LocalTrackingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        patcher = mock.patch.object(storage, "DB_PATH", os.path.join(self.temp.name, "usage.db"))
        patcher.start()
        self.addCleanup(patcher.stop)
        storage.init_db()

    def event(self, start, end):
        return {"event_id": str(uuid4()), "session_id": str(uuid4()), "browser": "chrome",
                "host": "github.com", "start": start, "end": end}

    def test_receipt_is_durable_and_midnight_is_split(self):
        start = datetime(2026, 10, 21, 23, 59, 55).timestamp()
        event = self.event(start, start + 10)
        self.assertTrue(site_storage.record_segment(event, [(start, start + 10)]))
        self.assertFalse(site_storage.record_segment(event, [(start, start + 10)]))
        rows = site_storage.get_site_summary_range("2026-10-21", "2026-10-22")
        self.assertEqual([r["total_seconds"] for r in rows], [5, 5])
        self.assertEqual(len(site_storage.get_site_fragments_for_date("2026-10-21")), 1)
        self.assertEqual(site_storage.get_site_hourly_bins_for_date("2026-10-21"),
                         [{"hour": 23, "host": "github.com", "seconds": 5}])
        self.assertEqual(site_storage.get_site_hourly_bins_for_date("2026-10-22"),
                         [{"hour": 0, "host": "github.com", "seconds": 5}])
        self.assertEqual(site_storage.get_site_intervals_for_date("2026-10-21"),
                         [{"host": "github.com", "start_second": 86395, "end_second": 86400}])
        self.assertEqual(site_storage.get_site_intervals_for_date("2026-10-22"),
                         [{"host": "github.com", "start_second": 0, "end_second": 5}])

    def test_site_hourly_upload_is_derived_from_real_intervals(self):
        start = datetime(2026, 10, 21, 9, 59, 40).timestamp()
        site_storage.record_segment(self.event(start, start + 50), [(start, start + 50)])
        self.assertEqual(site_storage.get_site_hourly_bins_for_date("2026-10-21"),
                         [{"hour": 9, "host": "github.com", "seconds": 20},
                          {"hour": 10, "host": "github.com", "seconds": 30}])
        self.assertEqual(site_storage.get_site_intervals_for_date("2026-10-21"),
                         [{"host": "github.com", "start_second": 35980, "end_second": 36030}])

    def test_ignored_event_acknowledged_without_data(self):
        site_storage.set_ignored_site("github.com")
        site_storage.record_segment(self.event(100, 110), [(100, 110)])
        self.assertEqual(site_storage.get_site_stats("1970-01-01"), [])

    def test_failed_insert_rolls_back_receipt(self):
        event = self.event(100, 110)
        event.pop("session_id")
        with self.assertRaises(KeyError):
            site_storage.record_segment(event, [(100, 110)])
        event["session_id"] = str(uuid4())
        self.assertTrue(site_storage.record_segment(event, [(100, 110)]))

    def test_clear_cannot_be_undone_by_pending_replay(self):
        event = self.event(100, 110)
        site_storage.record_segment(event, [(100, 110)])
        site_storage.clear_site_data()
        self.assertFalse(site_storage.record_segment(event, [(100, 110)]))

    def test_timeline_buckets_split_exactly(self):
        storage.record_fragment("example.exe", "secret title", "C:/secret/example.exe",
                                "2026-10-21T09:10:00", "2026-10-21T09:20:00", 600)
        bins = timeline.build_bins("2026-10-21")
        self.assertEqual(bins, [{"bucket": 36, "app_name": "example.exe", "seconds": 300},
                               {"bucket": 37, "app_name": "example.exe", "seconds": 300}])
        self.assertNotIn("secret", json.dumps(bins))

    def test_application_snapshot_preserves_real_switch_times_without_private_fields(self):
        storage.record_fragment("example.exe", "private window", "C:/private/example.exe",
                                "2026-10-21T09:10:00", "2026-10-21T09:20:00", 600)
        bins, intervals = timeline.build_snapshot("2026-10-21")
        self.assertEqual(sum(row["seconds"] for row in bins), 600)
        self.assertEqual(intervals, [{"app_name": "example.exe", "start_second": 33000,
                                      "end_second": 33600}])
        self.assertNotIn("private", json.dumps(intervals))

    def test_overlap_never_double_counts_and_large_error_rejected(self):
        for app in ("first.exe", "second.exe"):
            storage.record_fragment(app, "", "", "2026-10-21T09:00:00", "2026-10-21T09:10:00", 600)
        with self.assertRaises(ValueError):
            timeline.build_bins("2026-10-21")

    def test_csv_only_contains_host_summary(self):
        start = datetime(2026, 10, 21, 9).timestamp()
        site_storage.record_segment(self.event(start, start + 10), [(start, start + 10)])
        target = os.path.join(self.temp.name, "website.csv")
        site_storage.export_sites("2026-10-21", "2026-10-21", target)
        with open(target, encoding="utf-8-sig") as file:
            contents = file.read()
        self.assertIn("github.com", contents)
        self.assertNotIn("09:00", contents)


class TrustTests(unittest.TestCase):
    def test_host_normalization_and_rejection(self):
        self.assertEqual(normalize_host("WWW.Example.COM.:443"), "www.example.com")
        self.assertEqual(normalize_host("例子.测试"), "xn--fsqu00a.xn--0zwm56d")
        self.assertEqual(normalize_host("[::1]:8443"), "[::1]:8443")
        for host in ("user@example.com", "example.com/path", "example.com?token=x", "bad host", "a..com"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                normalize_host(host)

    def test_oversized_message_rejected(self):
        with self.assertRaises(ValueError):
            parse_message('"' + "x" * 17000 + '"')

    def test_segment_rejects_nan_future_and_stale(self):
        event = {"type": "segment", "protocol": 1, "event_id": str(uuid4()),
                 "session_id": str(uuid4()), "profile_instance_id": str(uuid4()),
                 "browser": "chrome", "host": "example.com", "started_at_ms": 990000, "ended_at_ms": 1000000}
        self.assertEqual(segment(event, 1000)["end"], 1000)
        for start, end in ((float("nan"), 1000000), (990000, 1100000), (1, 1000)):
            with self.subTest(start=start), self.assertRaises(ValueError):
                segment({**event, "started_at_ms": start, "ended_at_ms": end}, 1000)

    def test_desktop_idle_and_duplicate_interval_protection(self):
        coordinator = BrowserCoordinator()
        peers = [{"profile": "one", "focused": True, "browser": "chrome"}]
        state = {"app_name": "chrome.exe", "is_idle": False}
        coordinator.observe(state, peers, 100)
        for t in range(101, 111):
            coordinator.observe(state, peers, t)
        coordinator.observe({**state, "is_idle": True}, peers, 110)
        accepted = coordinator.intersections("one", 90, 120)
        self.assertEqual(accepted, [(100, 110)])
        coordinator.committed(accepted)
        self.assertEqual(coordinator.intersections("one", 90, 120), [])

    def test_sleep_gap_does_not_become_active_time(self):
        c = BrowserCoordinator()
        peers = [{"profile": "one", "focused": True, "browser": "chrome"}]
        state = {"app_name": "chrome.exe"}
        c.observe(state, peers, 100)
        c.observe(state, peers, 500)
        self.assertEqual(c.intersections("one", 100, 500), [(100, 101)])

    def test_only_one_browser_profile_granted(self):
        c = BrowserCoordinator()
        peers = [{"profile": "one", "focused": True, "browser": "chrome", "focus_at": 1},
                 {"profile": "two", "focused": True, "browser": "chrome", "focus_at": 2}]
        self.assertEqual(c.observe({"app_name": "chrome.exe"}, peers, 100), "two")
        c.observe({"app_name": "chrome.exe"}, peers, 101)
        self.assertEqual(c.intersections("one", 100, 101), [])

    def test_url_configuration(self):
        with mock.patch.object(client_config, "SERVER_URL", "https://example.com/prefix/api/v1/"):
            self.assertEqual(client_config.upload_url(), "https://example.com/prefix/api/v1/upload")
            self.assertTrue(client_config.secure_server())
        for value in ("file:///x", "https://user:password@example.com", "https://example.com?token=x"):
            with mock.patch.object(client_config, "SERVER_URL", value), self.assertRaises(ValueError):
                client_config.base_url()
        with mock.patch.object(client_config, "SERVER_URL", "http://203.0.113.2:8000"):
            self.assertFalse(client_config.secure_server())

    def test_http_warning_only_for_public_plain_http(self):
        # HTTPS 和本机回环都不警告；公网 HTTP 才警告，且文案要提到 HTTPS。
        for value in ("https://example.com", "http://127.0.0.1:8000",
                      "http://localhost:8000", "http://[::1]:8000"):
            with mock.patch.object(client_config, "SERVER_URL", value):
                self.assertIsNone(client_config.http_warning(), value)
        with mock.patch.object(client_config, "SERVER_URL", "http://203.0.113.2:8000"):
            warning = client_config.http_warning()
            self.assertIn("HTTP", warning)
            self.assertIn("HTTPS", warning)
        # 地址本身配错了也不在这里多嘴 —— 连接测试那边自会报错。
        with mock.patch.object(client_config, "SERVER_URL", "file:///x"):
            self.assertIsNone(client_config.http_warning())
