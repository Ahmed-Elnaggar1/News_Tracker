import html
import json
import sqlite3
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Optional

from config import OUT_HTML, PILLARS, REGIONS
from db import fetch_briefing_rows


def _rows_to_records(rows: list[sqlite3.Row]) -> list[dict]:
    records: list[dict] = []
    for r in rows:
        records.append(
            {
                "url_hash": r["url_hash"],
                "origin": r["origin"],
                "source": r["source"],
                "title": r["title"],
                "url": r["url"],
                "published_at": r["published_at"],
                "pillar": r["pillar"],
                "region": r["region"],
                "summary": r["summary"],
                "why_it_matters": r["why_it_matters"],
                "score": r["score"],
                "model": r["model"],
            }
        )
    return records


def build_briefing_html(
    conn: sqlite3.Connection,
    *,
    last_run_label: str,
    out_path: Path = OUT_HTML,
    open_browser: bool = True,
) -> Path:
    rows = fetch_briefing_rows(conn, min_score=0, limit=300)
    records = _rows_to_records(rows)
    data_json = json.dumps(records, ensure_ascii=False)
    pillars_json = json.dumps(["All", *PILLARS])
    regions_json = json.dumps(["All", *REGIONS])
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>SWE Market & Tech Briefing</title>
<style>
  :root {{
    --bg: #0b1120; --panel: #111827; --card: #1e293b; --text: #f8fafc;
    --muted: #94a3b8; --accent: #38bdf8; --accent2: #34d399; --border: #334155;
  }}
  * {{ box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }}
  body {{ margin: 0; padding: 28px; background: var(--bg); color: var(--text); }}
  .wrap {{ max-width: 1020px; margin: 0 auto; }}
  header {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; margin-bottom: 20px; }}
  h1 {{ margin: 0 0 6px; font-size: 1.65rem; }}
  .sub {{ color: var(--muted); font-size: 0.9rem; }}
  .stats {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }}
  .stat {{
    background: var(--panel); border: 1px solid var(--border); padding: 8px 12px;
    border-radius: 10px; font-size: 0.85rem; color: var(--muted);
  }}
  .stat strong {{ color: var(--text); }}
  .controls {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 14px;
    padding: 14px 16px; margin-bottom: 18px; display: flex; flex-direction: column; gap: 12px;
  }}
  .row {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between; }}
  .group {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  .label {{ color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; margin-right: 4px; }}
  button.chip {{
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    padding: 6px 13px; border-radius: 999px; cursor: pointer; font-size: 0.84rem;
  }}
  button.chip.active {{ background: var(--accent); color: #0b1120; border-color: var(--accent); font-weight: 600; }}
  button.chip.region.active {{ background: var(--accent2); color: #0b1120; border-color: var(--accent2); }}
  input[type="search"], select {{
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    padding: 8px 12px; border-radius: 9px; font-size: 0.85rem;
  }}
  input[type="search"] {{ min-width: 240px; }}
  .grid {{ display: grid; gap: 12px; }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px; display: flex; flex-direction: column; gap: 8px;
  }}
  .card-top {{ display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; }}
  .card a {{ color: var(--accent); text-decoration: none; font-weight: 600; font-size: 1.03rem; line-height: 1.35; }}
  .card a:hover {{ text-decoration: underline; }}
  .badges {{ display: flex; gap: 6px; flex-shrink: 0; flex-wrap: wrap; }}
  .badge {{
    padding: 3px 9px; border-radius: 999px; font-size: 0.75rem; font-weight: 600;
    border: 1px solid var(--border); background: var(--panel); color: var(--text);
  }}
  .badge.score {{ border-color: #38bdf866; color: var(--accent); }}
  .badge.manual {{ border-color: #34d39966; color: var(--accent2); }}
  .meta {{ color: var(--muted); font-size: 0.81rem; display: flex; gap: 8px; flex-wrap: wrap; }}
  .summary {{ margin: 0; color: #e2e8f0; font-size: 0.92rem; line-height: 1.5; }}
  .why {{ margin: 0; color: var(--muted); font-size: 0.84rem; }}
  .empty {{ color: var(--muted); text-align: center; padding: 48px 16px; background: var(--panel); border-radius: 12px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>SWE Market &amp; Tech Briefing</h1>
      <div class="sub">Generated {html.escape(generated_at)} &bull; Baseline since: {html.escape(last_run_label)}</div>
    </div>
    <div class="stats">
      <div class="stat">Showing <strong id="shownCount">0</strong> / <strong id="totalCount">0</strong></div>
      <div class="stat">Manual <strong id="manualCount">0</strong></div>
    </div>
  </header>

  <section class="controls">
    <div class="row">
      <div class="group" id="pillarGroup"><span class="label">Pillar</span></div>
      <div class="group">
        <input type="search" id="searchInput" placeholder="Search roles, models, companies..." />
        <select id="minScoreSelect">
          <option value="0">All scores</option>
          <option value="7">Score 7+</option>
          <option value="8">Score 8+</option>
          <option value="9">Score 9+</option>
        </select>
      </div>
    </div>
    <div class="row">
      <div class="group" id="regionGroup"><span class="label">Region</span></div>
      <div class="group">
        <label class="label" style="display:flex;align-items:center;gap:6px;cursor:pointer;">
          <input type="checkbox" id="manualOnly" /> Manual quick-adds only
        </label>
      </div>
    </div>
  </section>

  <main class="grid" id="cards"></main>
</div>

<script>
const ITEMS = {data_json};
const PILLARS = {pillars_json};
const REGIONS = {regions_json};

let activePillar = "All";
let activeRegion = "All";

const pillarGroup = document.getElementById("pillarGroup");
const regionGroup = document.getElementById("regionGroup");
const searchInput = document.getElementById("searchInput");
const minScoreSelect = document.getElementById("minScoreSelect");
const manualOnly = document.getElementById("manualOnly");
const cardsEl = document.getElementById("cards");

function esc(s) {{
  return String(s ?? "").replace(/[&<>"']/g, m => ({{
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }}[m]));
}}

PILLARS.forEach(p => {{
  const btn = document.createElement("button");
  btn.className = "chip" + (p === "All" ? " active" : "");
  btn.textContent = p;
  btn.onclick = () => {{
    activePillar = p;
    pillarGroup.querySelectorAll("button").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    render();
  }};
  pillarGroup.appendChild(btn);
}});

REGIONS.forEach(r => {{
  const btn = document.createElement("button");
  btn.className = "chip region" + (r === "All" ? " active" : "");
  btn.textContent = r;
  btn.onclick = () => {{
    activeRegion = r;
    regionGroup.querySelectorAll("button").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    render();
  }};
  regionGroup.appendChild(btn);
}});

function render() {{
  const q = searchInput.value.trim().toLowerCase();
  const minScore = Number(minScoreSelect.value);
  const onlyManual = manualOnly.checked;

  const filtered = ITEMS.filter(item => {{
    if (activePillar !== "All" && item.pillar !== activePillar) return false;
    if (activeRegion !== "All" && item.region !== activeRegion) return false;
    if (item.score < minScore) return false;
    if (onlyManual && item.origin !== "manual") return false;
    if (q) {{
      const hay = `${{item.title}} ${{item.summary}} ${{item.why_it_matters}} ${{item.source}}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  document.getElementById("shownCount").textContent = filtered.length;
  document.getElementById("totalCount").textContent = ITEMS.length;
  document.getElementById("manualCount").textContent = ITEMS.filter(i => i.origin === "manual").length;

  if (!filtered.length) {{
    cardsEl.innerHTML = '<div class="empty">No items match the current Pillar, Region, or Score filter.</div>';
    return;
  }}

  cardsEl.innerHTML = filtered.map(item => `
    <article class="card">
      <div class="card-top">
        <a href="${{esc(item.url)}}" target="_blank" rel="noopener noreferrer">${{esc(item.title)}}</a>
        <div class="badges">
          ${{item.origin === "manual" ? '<span class="badge manual">MANUAL</span>' : ""}}
          <span class="badge">${{esc(item.pillar)}}</span>
          <span class="badge">${{esc(item.region)}}</span>
          <span class="badge score">Score ${{esc(item.score)}}/10</span>
        </div>
      </div>
      <div class="meta">
        <span>${{esc(item.source)}}</span>
        ${{item.published_at ? `<span>&bull;</span><span>${{esc(item.published_at)}}</span>` : ""}}
      </div>
      <p class="summary">${{esc(item.summary)}}</p>
      <p class="why"><strong>Why it matters for junior SWEs:</strong> ${{esc(item.why_it_matters)}}</p>
    </article>
  `).join("");
}}

searchInput.addEventListener("input", render);
minScoreSelect.addEventListener("change", render);
manualOnly.addEventListener("change", render);
render();
</script>
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")
    if open_browser:
        webbrowser.open(out_path.resolve().as_uri())
    return out_path