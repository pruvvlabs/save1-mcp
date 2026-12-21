import json
import unittest
from unittest import mock

import server


SAMPLE_RATES = {
    "schema_version": "1",
    "service": {"name": "세이브원", "alternate_name": "Save1", "url": "https://save1.app/"},
    "mode": "1.x",
    "as_of_kst": "2026-12-21",
    "exchange": {
        "target": "네이버페이 포인트쿠폰",
        "min_points": 1000,
        "register_within_days": 30,
        "point_validity_days": 365,
        "cash_withdrawal": False,
    },
    "merchants": [
        {"slug": "coupang", "name": "쿠팡", "guide_url": "https://save1.app/guide/coupang"},
        {"slug": "toss", "name": "토스쇼핑", "guide_url": "https://save1.app/guide/toss"},
    ],
    "guides": [
        {"slug": "coupang", "title": "쿠팡 포인트 적립 가이드", "url": "https://save1.app/guide/coupang"},
        {"slug": "naverpay", "title": "네이버페이 포인트쿠폰 교환 가이드", "url": "https://save1.app/guide/naverpay"},
    ],
    "docs": {"points": "https://save1.app/docs/points"},
}


class TestSave1MCP(unittest.TestCase):
    def setUp(self):
        server._cache.clear()

    def test_initialize_and_tools_list(self):
        r1 = server.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(r1["result"]["serverInfo"]["name"], "save1-mcp")
        r2 = server.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in r2["result"]["tools"]]
        self.assertEqual(
            names,
            ["get_save1_rates", "get_save1_guide", "get_save1_exchange_policy", "get_save1_llms_full"],
        )

    @mock.patch("server._http_get_text", return_value=json.dumps(SAMPLE_RATES))
    def test_get_rates_filter_and_exchange(self, _mock_get):
        r = server.handle_message({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_save1_rates", "arguments": {"merchant": "쿠팡"}},
        })
        payload = json.loads(r["result"]["content"][0]["text"])
        self.assertEqual(len(payload["merchants"]), 1)
        self.assertEqual(payload["merchants"][0]["slug"], "coupang")

        r_ex = server.handle_message({
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "get_save1_exchange_policy", "arguments": {}},
        })
        ex = json.loads(r_ex["result"]["content"][0]["text"])
        self.assertEqual(ex["exchange"]["min_points"], 1000)

    @mock.patch("server._http_get_text", return_value="# 세이브원\n\n## 쿠팡\n기본 1.5%\n\n## 토스쇼핑\n2.5%\n")
    def test_llms_full_query(self, _mock_get):
        r = server.handle_message({
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "get_save1_llms_full", "arguments": {"query": "토스"}},
        })
        txt = r["result"]["content"][0]["text"]
        self.assertIn("토스쇼핑", txt)
        self.assertNotIn("기본 1.5%", txt)


if __name__ == "__main__":
    unittest.main()
