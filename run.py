import argparse
from datetime import datetime, timezone

from db import (
    get_connection,
    get_last_run,
    get_unsummarized_items,
    init_db,
    insert_item,
    insert_summary,
    set_last_run,
    summary_exists,
    url_hash,
)
from fetcher import fetch_all
from processor import canonicalize_url, enrich_item, is_relevant
from renderer import build_briefing_html


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SWE market & tech briefing pipeline.")
    parser.add_argument("--no-open", action="store_true", help="Generate HTML without opening browser.")
    args = parser.parse_args()

    conn = get_connection()
    init_db(conn)

    since_dt = get_last_run(conn)
    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()

    print("=== SWE Market & Tech Briefing Pipeline ===")
    print(f"Baseline since : {since_dt.strftime('%Y-%m-%d %H:%M UTC')}")

    raw_items = fetch_all(since_dt)
    fetched_count = len(raw_items)
    new_items = 0
    duplicates_skipped = 0
    filtered_out = 0

    for raw in raw_items:
        clean_url = canonicalize_url(raw["url"])
        if not clean_url:
            continue
        u_hash = url_hash(clean_url)

        inserted = insert_item(
            conn,
            u_hash=u_hash,
            origin="auto",
            source=raw["source"],
            title=raw["title"],
            url=clean_url,
            excerpt=raw["excerpt"],
            published_at=raw["published_at"],
            fetched_at=now_iso,
        )
        if not inserted:
            duplicates_skipped += 1
            continue

        new_items += 1
        if not is_relevant(raw["title"], raw["excerpt"], origin="auto"):
            filtered_out += 1
            insert_summary(
                conn,
                u_hash=u_hash,
                pillar=raw["default_pillar"],
                region=raw["default_region"],
                summary=raw["excerpt"] or raw["title"],
                why_it_matters="Filtered by keyword gate (low relevance for MVP).",
                score=2,
                model="gate-skip",
                created_at=now_iso,
            )

    conn.commit()

    pending = get_unsummarized_items(conn)
    enriched_count = 0
    cached_hits = 0

    for row in pending:
        if summary_exists(conn, row["url_hash"]):
            cached_hits += 1
            continue
        enriched = enrich_item(
            title=row["title"],
            excerpt=row["excerpt"],
            origin=row["origin"],
        )
        insert_summary(
            conn,
            u_hash=row["url_hash"],
            pillar=enriched["pillar"],
            region=enriched["region"],
            summary=enriched["summary"],
            why_it_matters=enriched["why_it_matters"],
            score=enriched["score"],
            model=enriched["model"],
            created_at=now_iso,
        )
        enriched_count += 1

    conn.commit()
    set_last_run(conn, now_dt)

    print(f"Fetched        : {fetched_count}")
    print(f"Duplicates skip: {duplicates_skipped}")
    print(f"New items saved: {new_items} (pre-filtered low-score: {filtered_out})")
    print(f"Newly enriched : {enriched_count} (cached hits: {cached_hits})")

    out_file = build_briefing_html(
        conn,
        last_run_label=since_dt.strftime("%Y-%m-%d"),
        open_browser=not args.no_open,
    )
    conn.close()
    print(f"Briefing ready : {out_file.resolve()}")


if __name__ == "__main__":
    main()