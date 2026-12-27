import argparse
from datetime import datetime, timezone

from config import PILLARS, REGIONS
from db import get_connection, init_db, insert_item, insert_summary, url_hash
from processor import canonicalize_url, enrich_item


def main() -> None:
    parser = argparse.ArgumentParser(description="Quick-add a link to briefing.db for later catch-up.")
    parser.add_argument("url", help="Article or post URL to save")
    parser.add_argument("--title", default="", help="Optional title (defaults to URL)")
    parser.add_argument("--note", default="", help="Optional short note/excerpt")
    parser.add_argument("--pillar", choices=PILLARS, default="SWE Hiring")
    parser.add_argument("--region", choices=REGIONS, default="Egypt")
    args = parser.parse_args()

    clean_url = canonicalize_url(args.url)
    u_hash = url_hash(clean_url)
    title = args.title.strip() or clean_url
    now_iso = datetime.now(timezone.utc).isoformat()

    conn = get_connection()
    init_db(conn)

    inserted = insert_item(
        conn,
        u_hash=u_hash,
        origin="manual",
        source="Manual Quick-Add",
        title=title,
        url=clean_url,
        excerpt=args.note.strip(),
        published_at=now_iso,
        fetched_at=now_iso,
    )

    enriched = enrich_item(
        title=title,
        excerpt=args.note.strip(),
        origin="manual",
        default_pillar=args.pillar,
        default_region=args.region,
    )
    insert_summary(
        conn,
        u_hash=u_hash,
        pillar=args.pillar,
        region=args.region,
        summary=args.note.strip() or enriched["summary"],
        why_it_matters=enriched["why_it_matters"],
        score=max(8, enriched["score"]),
        model=enriched["model"],
        created_at=now_iso,
    )
    conn.commit()
    conn.close()

    status = "Saved new manual item" if inserted else "Already in DB (kept existing record)"
    print(f"{status}: {clean_url} [{args.pillar} | {args.region}]")


if __name__ == "__main__":
    main()