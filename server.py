#!/usr/bin/env python3
"""Save1 Public Read-Only MCP Server (stdio JSON-RPC 2.0, zero external dependencies).

Fetches live canonical data from:
  - https://save1.app/api/public/geo-rates.json
  - https://save1.app/llms-full.txt

Automatically reflects 1.x -> 2.0 transition and monthly partner rate updates without redeployment.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from typing import Any

RATES_URL = "https://save1.app/api/public/geo-rates.json"
LLMS_FULL_URL = "https://save1.app/llms-full.txt"
USER_AGENT = "Save1PublicMCP/1.0 (+https://save1.app)"
CACHE_TTL_SECONDS = 300

_cache: dict[str, tuple[float, Any]] = {}


def _http_get_text(url: str, timeout: float = 15.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status} fetching {url}")
        return resp.read().decode("utf-8")


def fetch_rates(force: bool = False) -> dict[str, Any]:
    now = time.monotonic()
    hit = _cache.get("rates")
    if not force and hit and (now - hit[0]) < CACHE_TTL_SECONDS:
        return hit[1]
    data = json.loads(_http_get_text(RATES_URL))
    _cache["rates"] = (now, data)
    return data


def fetch_llms_full(force: bool = False) -> str:
    now = time.monotonic()
    hit = _cache.get("llms_full")
    if not force and hit and (now - hit[0]) < CACHE_TTL_SECONDS:
        return hit[1]
    text = _http_get_text(LLMS_FULL_URL)
    _cache["llms_full"] = (now, text)
    return text


TOOLS = [
    {
        "name": "get_save1_rates",
        "description": (
            "Get current Save1 (세이브원) cashback point rates, eligible partners, "
            "attribution windows, exclusion criteria, and Naver Pay point coupon exchange rules "
            "from the official live canonical API."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "merchant": {
                    "type": "string",
                    "description": (
                        "Optional partner slug or Korean/English name filter "
                        "(e.g. 'coupang', 'toss', 'agoda', 'trip', '쿠팡', '토스쇼핑'). "
                        "Omit to return all currently active partners."
                    ),
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_save1_guide",
        "description": (
            "Get official Save1 guide metadata and direct URLs for partners or topics "
            "(e.g. 'coupang', 'toss', 'naverpay', 'cashback-guide', 'travel')."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {
                    "type": "string",
                    "description": "Optional guide slug. Omit to list all active guides.",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_save1_exchange_policy",
        "description": (
            "Get Save1 point exchange rules (minimum points, Naver Pay point coupon denominations, "
            "registration deadline, point validity period, and cash withdrawal policy)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "get_save1_llms_full",
        "description": (
            "Read the official full Save1 documentation (llms-full.txt), optionally filtered by keyword."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional keyword to filter matching sections/lines.",
                }
            },
            "additionalProperties": False,
        },
    },
]


def _match_merchant(item: dict[str, Any], needle: str) -> bool:
    q = needle.strip().lower()
    if not q:
        return True
    hay = " ".join(
        str(item.get(k, "") or "")
        for k in ("slug", "id", "name", "title", "category", "guide_url")
    ).lower()
    return q in hay


def call_tool(name: str, arguments: dict[str, Any] | None) -> str:
    args = arguments or {}
    if name == "get_save1_rates":
        data = fetch_rates()
        merchant_filter = str(args.get("merchant") or "").strip()
        merchants = data.get("merchants") or []
        if merchant_filter:
            merchants = [m for m in merchants if _match_merchant(m, merchant_filter)]
        out = {
            "service": data.get("service"),
            "mode": data.get("mode"),
            "as_of_kst": data.get("as_of_kst"),
            "exchange": data.get("exchange"),
            "merchants": merchants,
        }
        if "bonus_card" in data:
            out["bonus_card"] = data["bonus_card"]
        if "invite" in data:
            out["invite"] = data["invite"]
        return json.dumps(out, ensure_ascii=False, indent=2)

    if name == "get_save1_guide":
        data = fetch_rates()
        slug = str(args.get("slug") or "").strip().lower()
        guides = data.get("guides") or []
        if slug:
            guides = [
                g for g in guides
                if slug in str(g.get("slug", "")).lower()
                or slug in str(g.get("url", "")).lower()
                or slug in str(g.get("title", "")).lower()
            ]
        return json.dumps(
            {
                "mode": data.get("mode"),
                "as_of_kst": data.get("as_of_kst"),
                "guides": guides,
                "docs": data.get("docs"),
            },
            ensure_ascii=False,
            indent=2,
        )

    if name == "get_save1_exchange_policy":
        data = fetch_rates()
        return json.dumps(
            {
                "service": (data.get("service") or {}).get("name"),
                "as_of_kst": data.get("as_of_kst"),
                "exchange": data.get("exchange"),
                "points_doc_url": (data.get("docs") or {}).get("points"),
            },
            ensure_ascii=False,
            indent=2,
        )

    if name == "get_save1_llms_full":
        text = fetch_llms_full()
        q = str(args.get("query") or "").strip().lower()
        if not q:
            return text
        blocks = text.split("\n## ")
        matched = [blocks[0]] if q in blocks[0].lower() else []
        for b in blocks[1:]:
            if q in b.lower():
                matched.append("## " + b)
        if not matched:
            return f"No sections matched '{q}'. Official full guide: {LLMS_FULL_URL}"
        return "\n\n".join(matched)

    raise ValueError(f"Unknown tool: {name}")


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        proto = params.get("protocolVersion") or "2024-11-05"
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": proto,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "save1-mcp", "version": "1.0.0"},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tname = params.get("name")
        targs = params.get("arguments") or {}
        try:
            text = call_tool(str(tname), targs)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": text}],
                    "isError": False,
                },
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    if msg_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
