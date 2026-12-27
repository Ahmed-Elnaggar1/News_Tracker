import os
import urllib.parse
from typing import Literal, Optional

from google import genai
from pydantic import BaseModel, Field

from config import KEYWORDS, PILLARS, REGION_HINTS, REGIONS

TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "source"}
LLM_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


class EnrichmentSchema(BaseModel):
    pillar: Literal["AI & Tech", "Business & Market", "SWE Hiring"] = Field(
        description="Primary category of the news item."
    )
    region: Literal["Egypt", "MENA", "Global"] = Field(
        description="Primary geographic scope of the news item."
    )
    summary: str = Field(
        description="Concise 2-sentence factual summary of what happened."
    )
    why_it_matters: str = Field(
        description="1 short sentence explaining why this matters for a fresh/junior Software Engineer."
    )
    score: int = Field(
        ge=1,
        le=10,
        description="Relevance score from 1 (noise) to 10 (must-read for a junior SWE tracking the market).",
    )


def canonicalize_url(url: str) -> str:
    """Normalizes URLs so tracking parameters don't create fake duplicates."""
    parsed = urllib.parse.urlparse(url.strip())
    query_pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=False)
    clean_pairs = [
        (k, v)
        for k, v in query_pairs
        if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
    ]
    clean_path = parsed.path.rstrip("/")
    return urllib.parse.urlunparse(
        (
            parsed.scheme.lower() or "https",
            parsed.netloc.lower(),
            clean_path,
            "",
            urllib.parse.urlencode(sorted(clean_pairs)),
            "",
        )
    )


def detect_pillar(title: str, excerpt: str, fallback: str = "AI & Tech") -> str:
    text = f"{title} {excerpt}".lower()
    best_pillar = fallback
    best_hits = 0

    for pillar, words in KEYWORDS.items():
        hits = sum(1 for w in words if w in text)
        if hits > best_hits:
            best_hits = hits
            best_pillar = pillar

    return best_pillar if best_pillar in PILLARS else "AI & Tech"


def detect_region(title: str, excerpt: str, fallback: str = "Global") -> str:
    text = f"{title} {excerpt}".lower()
    for region in ("Egypt", "MENA"):
        if any(hint in text for hint in REGION_HINTS[region]):
            return region
    return fallback if fallback in REGIONS else "Global"


def is_relevant(title: str, excerpt: str, origin: str = "auto") -> bool:
    """Cheap pre-filter gate before calling an LLM."""
    if origin == "manual":
        return True
    text = f"{title} {excerpt}".lower()
    return any(w in text for words in KEYWORDS.values() for w in words)


def _heuristic_enrich(
    title: str,
    excerpt: str,
    origin: str,
    default_pillar: str,
    default_region: str,
) -> dict:
    pillar = detect_pillar(title, excerpt, fallback=default_pillar)
    region = detect_region(title, excerpt, fallback=default_region)
    text = f"{title} {excerpt}".lower()

    score = 6
    if origin == "manual":
        score = 9
    elif pillar == "SWE Hiring":
        score = 8
        if any(k in text for k in ("fresh graduate", "junior", "entry level", "entry-level")):
            score = 9
    elif pillar == "AI & Tech":
        score = 8 if any(k in text for k in ("claude", "gemini", "openai", "anthropic", "llm")) else 7
    elif pillar == "Business & Market":
        score = 7

    if region in ("Egypt", "MENA"):
        score = min(10, score + 1)

    summary = excerpt[:220].strip() or title
    why_map = {
        "SWE Hiring": "Tracks shifting hiring criteria, roles, or requirements relevant to fresh/junior SWEs.",
        "AI & Tech": "Major model, runtime, or tooling shift worth knowing before interviews.",
        "Business & Market": "Signals where tech companies are investing, cutting, or changing pricing.",
    }

    return {
        "pillar": pillar,
        "region": region,
        "summary": summary,
        "why_it_matters": why_map[pillar],
        "score": score,
        "model": "heuristic-v1",
    }


def enrich_item(
    *,
    title: str,
    excerpt: str,
    origin: str = "auto",
    default_pillar: str = "AI & Tech",
    default_region: str = "Global",
) -> dict:
    """
    Calls Gemini with structured JSON output when GEMINI_API_KEY is set.
    Falls back cleanly to _heuristic_enrich() if offline or on API error.
    """
    api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return _heuristic_enrich(title, excerpt, origin, default_pillar, default_region)

    prompt = f"""Classify and summarize this tech/market news item for a fresh graduate Software Engineer in Egypt who checks updates every 1-3 weeks.

Title: {title}
Excerpt: {excerpt or "No excerpt provided."}
Default pillar hint: {default_pillar}
Default region hint: {default_region}

Scoring guide:
- 9-10: Major SWE hiring/criteria shifts, junior/graduate roles in Egypt/MENA, or major AI model launches (Claude, Gemini, OpenAI).
- 7-8: Important backend/tooling releases, tech layoffs, funding, or market shifts.
- 4-6: Moderately interesting general tech news.
- 1-3: Minor or irrelevant noise.
"""

    try:
        client = genai.Client(api_key=api_key)
        interaction = client.interactions.create(
            model=LLM_MODEL,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": EnrichmentSchema.model_json_schema(),
            },
        )
        parsed = EnrichmentSchema.model_validate_json(interaction.output_text)
        return {
            "pillar": parsed.pillar,
            "region": parsed.region,
            "summary": parsed.summary.strip(),
            "why_it_matters": parsed.why_it_matters.strip(),
            "score": parsed.score,
            "model": LLM_MODEL,
        }
    except Exception as exc:
        print(f"[warn] LLM enrichment failed ({exc}); using heuristic fallback.")
        return _heuristic_enrich(title, excerpt, origin, default_pillar, default_region)