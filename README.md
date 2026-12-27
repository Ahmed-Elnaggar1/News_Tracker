# SWE Market & Tech Briefing

A local, zero-ops Python pipeline that filters curated tech, AI, business, and SWE hiring news across **Egypt, MENA, and Global** regions—built to catch up every 1–3 weeks without noise or wasted LLM calls.

## Why I Built It

During an upcoming gap year, I wanted a low-maintenance way to stay current on tech shifts and changing junior/fresh-grad SWE hiring criteria without scraping the entire web or paying for a 24/7 server.

## Architecture & Pipeline

`fetcher.py` → `processor.py` → `db.py` (SQLite) → `renderer.py` (interactive HTML)

- **Canonical URL Deduplication:** Strips tracking parameters (`utm_*`, `fbclid`, etc.) and hashes URLs into SQLite so seen stories never reappear.
- **Two-Stage Cost Control:** A fast keyword pre-filter gates out low-relevance items _before_ calling the Gemini API with structured Pydantic JSON outputs. In a real run: **184 fetched → 159 duplicates skipped → 22 pre-filtered → only 3 LLM calls**.
- **Manual Quick-Add:** `add.py` lets you stash important links before going offline, automatically prioritized in the briefing.

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install feedparser requests google-genai pydantic

$env:GEMINI_API_KEY="your-key"
python run.py
```
