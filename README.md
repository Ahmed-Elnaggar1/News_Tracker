# SWE Market & Tech Briefing

A lightweight news briefing tool for software engineers who want to keep up with AI, technology, business, and software engineering hiring trends across Egypt, MENA, and the global market.

The app collects stories from curated RSS feeds, Google News, and Hacker News, filters out low-relevance items, and creates a local HTML briefing. It stores stories in SQLite so previously seen links can be skipped on later runs.

## Architecture & Engineering Decisions

The pipeline follows a modular, single-responsibility flow with zero external infrastructure:

`fetcher.py` → `processor.py` → `db.py` (SQLite) → `renderer.py` (interactive HTML)

- **Zero-Ops Local Storage (SQLite):** Uses SQLite instead of a hosted database to keep the tool lightweight, portable, and free to run on demand.
- **Canonical URL Deduplication:** Strips tracking parameters (`utm_*`, `fbclid`, `gclid`, etc.) and hashes URLs before inserting into SQLite so repeated stories from different feeds are skipped automatically.
- **Two-Stage Cost Control:** Runs a cheap keyword pre-filter _before_ calling the Gemini API with structured Pydantic JSON outputs. In a real test run: **184 fetched → 159 duplicates skipped → 22 pre-filtered → only 3 LLM calls** (~98% fewer API calls).
- **LLM Caching & Graceful Fallback:** Summaries are cached by `url_hash` so you never pay twice for the same article. If `GEMINI_API_KEY` is unset or an API call fails, the pipeline falls back cleanly to a built-in heuristic classifier.
- **Curated Sources Only:** Intentionally avoids fragile, heavy web scraping in favor of reliable RSS feeds, targeted Google News RSS queries (for Egypt/MENA), and the Hacker News Algolia date-range API.

## Demo

<!-- Replace the link below with your project demo video. -->

[Watch the demo video](https://youtu.be/AV-T2Nx0FZk)

## Features

- Collects news from curated feeds, Google News, and Hacker News.
- Filters stories by relevance and removes duplicate links.
- Categorizes stories by topic and region.
- Creates an HTML briefing that opens in your browser.
- Lets you manually add an article to the briefing.
- Uses Gemini for summaries when `GEMINI_API_KEY` is configured; otherwise, it uses a built-in heuristic fallback.

## Run the App

From the project directory, set up a virtual environment, install dependencies, and run the pipeline:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

The app needs an internet connection to fetch current news.

To generate the briefing without opening a browser:

```
python run.py --no-open
```

To use Gemini for AI-generated summaries, set GEMINI_API_KEY before starting the app (optional; without it, the app still runs using its built-in fallback):

```
$env:GEMINI_API_KEY="your-api-key"
python run.py
```

## Add an Article Manually

```powershell
python add.py "https://example.com/article" --title "Article title" --note "Optional context"
```

The article is saved to the local database and included in the generated briefing.

## Output

- `briefing.html` — the generated news briefing.
- `briefing.db` — the local SQLite database containing saved stories and summaries.
