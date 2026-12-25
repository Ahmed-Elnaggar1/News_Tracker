from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "briefing.db"
OUT_HTML = BASE_DIR / "briefing.html"

DEFAULT_LOOKBACK_DAYS = 14
HN_MIN_POINTS = 150
HN_ENDPOINT = "https://hn.algolia.com/api/v1/search"  #

PILLARS = (
    "AI & Tech",
    "Business & Market",
    "SWE Hiring",
)

REGIONS = (
    "Egypt",
    "MENA",
    "Global",
)

# Fixed curated RSS feeds (no dynamic source discovery)
RSS_FEEDS = [
    ("TLDR Tech", "https://tldr.tech/api/rss/tech", "AI & Tech", "Global"),  #
    ("TLDR Newsletter", "https://www.tldrnewsletter.com/rss", "Business & Market", "Global"),  #
    ("Pragmatic Engineer", "https://newsletter.pragmaticengineer.com/feed", "SWE Hiring", "Global"),
    ("ByteByteGo", "https://blog.bytebytego.com/feed", "AI & Tech", "Global"),
    ("Python Weekly", "https://www.pythonweekly.com/rss.xml", "AI & Tech", "Global"),
    ("Node Weekly", "https://nodeweekly.com/rss", "AI & Tech", "Global"),
]

# Targeted Google News RSS queries for regional coverage
GOOGLE_NEWS_QUERIES = [
    ("software engineer hiring Egypt", "SWE Hiring", "Egypt"),
    ("tech startups funding Egypt", "Business & Market", "Egypt"),
    ("tech layoffs hiring MENA", "SWE Hiring", "MENA"),
    ("fintech AI MENA", "Business & Market", "MENA"),
]

# Cheap pre-filter keywords before calling an LLM
KEYWORDS = {
    "SWE Hiring": [
        "fresh graduate",
        "junior software engineer",
        "junior developer",
        "entry level",
        "entry-level",
        "backend engineer",
        "full stack",
        "full-stack",
        "frontend engineer",
        "front end",
        "hiring",
        "interview",
        "layoff",
        "requirements",
        "internship",
    ],
    "AI & Tech": [
        "claude",
        "gemini",
        "openai",
        "gpt",
        "llm",
        "agent",
        "anthropic",
        "deepmind",
        "fastapi",
        "postgres",
        "sql",
        "docker",
        "typescript",
    ],
    "Business & Market": [
        "funding",
        "acquisition",
        "ipo",
        "revenue",
        "pricing",
        "cloud",
        "valuation",
        "fintech",
        "market",
    ],
}

REGION_HINTS = {
    "Egypt": ["egypt", "cairo", "alexandria", "egp", "fawry", "instapay", "swvl"],
    "MENA": ["mena", "middle east", "uae", "dubai", "saudi", "riyadh", "gcc", "qatar"],
}