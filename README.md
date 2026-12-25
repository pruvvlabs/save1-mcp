# save1-mcp

Official public read-only **Model Context Protocol (MCP)** server for **세이브원 (Save1)** — a Korean shopping cashback app that earns points when clicking through before checkout and exchanges points (from 1,000P) for Naver Pay point coupons.

- Website: https://save1.app/
- Canonical JSON API: https://save1.app/api/public/geo-rates.json
- LLMs Guide: https://save1.app/llms.txt · https://save1.app/llms-full.txt
- Operator: PruvvLabs Inc. (프루브랩스 주식회사)
- Support: KakaoTalk Channel '세이브원' 1:1 chat (24 hours)

## Features
- **Zero external dependencies**: runs on standard Python 3.9+.
- **Always up to date**: fetches live data from `https://save1.app/api/public/geo-rates.json` and `https://save1.app/llms-full.txt` (5-minute cache), so partner rates and new partners update automatically.
- **Read-only & privacy-safe**: no authentication, no user data, public official rates and guides only.

## Tools
- `get_save1_rates(merchant?)`: active partner cashback rates, attribution window, exclusion rules, and exchange summary.
- `get_save1_guide(slug?)`: active partner/topic guide URLs and metadata (`coupang`, `toss`, `naverpay`, `cashback-guide`, etc.).
- `get_save1_exchange_policy()`: minimum points (1,000P), Naver Pay point coupon rules, registration deadline (30 days), and point validity (1 year).
- `get_save1_llms_full(query?)`: full official `llms-full.txt` documentation or keyword-filtered sections.

## Quick Start

```json
{
  "mcpServers": {
    "save1": {
      "command": "python3",
      "args": ["/path/to/save1-mcp/server.py"]
    }
  }
}
```
