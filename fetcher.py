import html
import re
import urllib.parse
from datetime import datetime, timezone

import feedparser
import requests

from config import GOOGLE_NEWS_QUERIES, HN_ENDPOINT, HN_MIN_POINTS, RSS_FEEDS

USER_AGENT = "MarketBriefingBot/1.0 (+personal-use)"
REQUEST_TIMEOUT = 15
TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str) -> str:
    """Removes HTML tags and unescapes entities from RSS excerpts."""
    if not text:
        return ""
    cleaned = TAG_RE.sub(" ", text)
    return " ".join(html.unescape(cleaned).split())


def _parse_feed_entries(
    feed_url: str,
    *,
    source_name: str,
    default_pillar: str,
    default_region: str,
    limit: int = 40,
) -> list[dict]:
    items: list[dict] = []
    res = requests.get(
        feed_url,
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT,
    )
    res.raise_for_status()

    parsed = feedparser.parse(res.content)
    for entry in parsed.entries[:limit]:
        title = (entry.get("title") or "").strip()
        url = (entry.get("link") or "").strip()
        if not title or not url:
            continue

        raw_excerpt = entry.get("summary") or entry.get("description") or ""
        published = entry.get("published") or entry.get("updated") or datetime.now(timezone.utc).isoformat()

        items.append(
            {
                "source": source_name,
                "title": title,
                "url": url,
                "excerpt": strip_html(raw_excerpt)[:500],
                "published_at": published,
                "default_pillar": default_pillar,
                "default_region": default_region,
            }
        )
    return items


def fetch_rss_feeds() -> list[dict]:
    items: list[dict] = []
    for source_name, feed_url, default_pillar, default_region in RSS_FEEDS:
        try:
            fetched = _parse_feed_entries(
                feed_url,
                source_name=source_name,
                default_pillar=default_pillar,
                default_region=default_region,
            )
            items.extend(fetched)
        except Exception as exc:
            print(f"[warn] RSS failed ({source_name}): {exc}")
    return items


def fetch_google_news() -> list[dict]:
    items: list[dict] = []
    for query, default_pillar, default_region in GOOGLE_NEWS_QUERIES:
        encoded = urllib.parse.quote_plus(query)
        feed_url = f"https://news.google.com/rss/search?q={encoded}&hl=en&gl=US&ceid=US:en"
        source_name = f"Google News ({default_region})"
        try:
            fetched = _parse_feed_entries(
                feed_url,
                source_name=source_name,
                default_pillar=default_pillar,
                default_region=default_region,
                limit=25,
            )
            items.extend(fetched)
        except Exception as exc:
            print(f"[warn] Google News failed ({query}): {exc}")
    return items


def fetch_hacker_news(since_dt: datetime) -> list[dict]:
    since_ts = int(since_dt.timestamp())
    params = {
        "tags": "story",
        "numericFilters": f"created_at_i>{since_ts},points>{HN_MIN_POINTS}",
        "hitsPerPage": 40,
    }
    items: list[dict] = []
    try:
        res = requests.get(
            HN_ENDPOINT,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        res.raise_for_status()
        for hit in res.json().get("hits", []):
            title = (hit.get("title") or "").strip()
            url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
            if not title:
                continue

            points = hit.get("points", 0)
            items.append(
                {
                    "source": f"Hacker News ({points} pts)",
                    "title": title,
                    "url": url,
                    "excerpt": title,
                    "published_at": hit.get("created_at", ""),
                    "default_pillar": "AI & Tech",
                    "default_region": "Global",
                }
            )
    except Exception as exc:
        print(f"[warn] Hacker News failed: {exc}")
    return items


def fetch_all(since_dt: datetime) -> list[dict]:
    rss_items = fetch_rss_feeds()
    gnews_items = fetch_google_news()
    hn_items = fetch_hacker_news(since_dt)
    return rss_items + gnews_items + hn_items