"""
seek-hunter / report.py
Generates a clean HTML report of scored jobs, sorted by score descending.
Open the output HTML file in any browser — no server needed.
"""

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from config import DB_PATH, REPORT_OUTPUT_PATH, SCORE_THRESHOLD

GRADE_COLORS = {
    "A": "#22c55e",   # green
    "B": "#84cc16",   # lime
    "C": "#f59e0b",   # amber
    "D": "#f97316",   # orange
    "F": "#ef4444",   # red
}

REC_COLORS = {
    "apply":    "#22c55e",
    "consider": "#f59e0b",
    "skip":     "#ef4444",
}


def get_scored_jobs(conn: sqlite3.Connection, threshold: int) -> list[dict]:
    rows = conn.execute("""
        SELECT id, job_url, job_title, company, location, job_type,
               salary, posted_date, keyword, score, score_data
        FROM jobs
        WHERE score IS NOT NULL AND score >= ?
        ORDER BY score DESC
    """, (threshold,)).fetchall()

    jobs = []
    for r in rows:
        score_data = {}
        if r[10]:
            try:
                score_data = json.loads(r[10])
            except Exception:
                pass
        jobs.append({
            "id": r[0], "url": r[1], "title": r[2], "company": r[3],
            "location": r[4], "job_type": r[5], "salary": r[6],
            "posted_date": r[7], "keyword": r[8], "score": r[9],
            **score_data,
        })
    return jobs


def job_card_html(job: dict) -> str:
    grade = job.get("grade", "?")
    score = job.get("score", 0)
    rec = job.get("recommendation", "consider")
    summary = job.get("summary", "")
    matched = job.get("matched_skills", [])
    missing = job.get("missing_skills", [])

    grade_color = GRADE_COLORS.get(grade, "#94a3b8")
    rec_color = REC_COLORS.get(rec, "#94a3b8")

    matched_pills = "".join(
        f'<span class="pill pill-green">{s}</span>' for s in matched
    )
    missing_pills = "".join(
        f'<span class="pill pill-red">{s}</span>' for s in missing
    )

    return f"""
    <div class="job-card">
      <div class="card-header">
        <div class="grade-badge" style="background:{grade_color}">{grade}</div>
        <div class="job-info">
          <a class="job-title" href="{job['url']}" target="_blank">{job['title']}</a>
          <div class="job-meta">
            <span>🏢 {job['company']}</span>
            <span>📍 {job['location']}</span>
            <span>💼 {job['job_type']}</span>
            {"<span>💰 " + job['salary'] + "</span>" if job.get('salary') else ""}
            <span>🕐 {job['posted_date']}</span>
          </div>
        </div>
        <div class="score-section">
          <div class="score">{int(score)}</div>
          <div class="rec-badge" style="background:{rec_color}">{rec.upper()}</div>
        </div>
      </div>

      <p class="summary">{summary}</p>

      <div class="skills-row">
        <div>
          <span class="skills-label">✅ Matched:</span>
          {matched_pills if matched else '<span class="pill pill-grey">—</span>'}
        </div>
        <div>
          <span class="skills-label">⚠️ Gaps:</span>
          {missing_pills if missing else '<span class="pill pill-grey">None</span>'}
        </div>
      </div>

      <div class="score-breakdown">
        <span title="Tech stack match">🛠 Tech {job.get('tech_match', '?')}/20</span>
        <span title="Level fit">📊 Level {job.get('level_fit', '?')}/20</span>
        <span title="Location fit">📍 Location {job.get('location_fit', '?')}/20</span>
        <span title="Career progression">🚀 Career {job.get('career_progression', '?')}/20</span>
        <span title="Opportunity quality">⭐ Quality {job.get('opportunity_quality', '?')}/20</span>
      </div>
    </div>
    """


def generate_report(jobs: list[dict], generated_at: str) -> str:
    total = len(jobs)
    apply_count = sum(1 for j in jobs if j.get("recommendation") == "apply")
    consider_count = sum(1 for j in jobs if j.get("recommendation") == "consider")

    cards_html = "\n".join(job_card_html(j) for j in jobs)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Seek Hunter Report — {generated_at}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: #0f172a; color: #e2e8f0; min-height: 100vh; padding: 24px; }}
    .header {{ max-width: 900px; margin: 0 auto 24px; }}
    h1 {{ font-size: 1.8rem; font-weight: 700; color: #f8fafc; }}
    .meta {{ color: #94a3b8; font-size: 0.85rem; margin-top: 4px; }}
    .stats {{ display: flex; gap: 16px; margin-top: 16px; flex-wrap: wrap; }}
    .stat {{ background: #1e293b; border-radius: 8px; padding: 12px 20px; }}
    .stat-val {{ font-size: 1.4rem; font-weight: 700; }}
    .stat-label {{ font-size: 0.75rem; color: #94a3b8; }}

    .filters {{ max-width: 900px; margin: 0 auto 16px; display: flex; gap: 8px; flex-wrap: wrap; }}
    .filter-btn {{ background: #1e293b; border: 1px solid #334155; border-radius: 6px;
                   color: #e2e8f0; padding: 6px 14px; cursor: pointer; font-size: 0.85rem; }}
    .filter-btn.active {{ background: #3b82f6; border-color: #3b82f6; }}

    .jobs {{ max-width: 900px; margin: 0 auto; display: flex; flex-direction: column; gap: 16px; }}
    .job-card {{ background: #1e293b; border-radius: 12px; padding: 20px;
                 border: 1px solid #334155; transition: border-color 0.2s; }}
    .job-card:hover {{ border-color: #3b82f6; }}
    .card-header {{ display: flex; align-items: flex-start; gap: 16px; }}
    .grade-badge {{ width: 48px; height: 48px; border-radius: 10px; display: flex;
                    align-items: center; justify-content: center; font-size: 1.4rem;
                    font-weight: 800; color: white; flex-shrink: 0; }}
    .job-info {{ flex: 1; }}
    .job-title {{ font-size: 1.05rem; font-weight: 600; color: #60a5fa;
                  text-decoration: none; }}
    .job-title:hover {{ text-decoration: underline; }}
    .job-meta {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 6px;
                 font-size: 0.8rem; color: #94a3b8; }}
    .score-section {{ text-align: center; flex-shrink: 0; }}
    .score {{ font-size: 1.8rem; font-weight: 800; color: #f8fafc; line-height: 1; }}
    .rec-badge {{ border-radius: 6px; padding: 2px 8px; font-size: 0.7rem;
                  font-weight: 700; color: white; margin-top: 4px; }}
    .summary {{ margin-top: 12px; font-size: 0.85rem; color: #cbd5e1; line-height: 1.5; }}
    .skills-row {{ display: flex; gap: 20px; margin-top: 12px; flex-wrap: wrap; }}
    .skills-label {{ font-size: 0.75rem; color: #94a3b8; margin-right: 6px; }}
    .pill {{ display: inline-block; border-radius: 4px; padding: 2px 8px;
             font-size: 0.72rem; font-weight: 500; margin: 2px; }}
    .pill-green {{ background: #14532d; color: #86efac; }}
    .pill-red   {{ background: #450a0a; color: #fca5a5; }}
    .pill-grey  {{ background: #1e293b; color: #64748b; border: 1px solid #334155; }}
    .score-breakdown {{ display: flex; gap: 16px; margin-top: 12px; flex-wrap: wrap;
                        font-size: 0.75rem; color: #64748b; border-top: 1px solid #334155;
                        padding-top: 10px; }}
    .no-jobs {{ text-align: center; color: #64748b; padding: 60px 0; }}
  </style>
</head>
<body>
  <div class="header">
    <h1>🎯 Seek Hunter Report</h1>
    <div class="meta">Generated {generated_at} · Showing {total} jobs scored ≥ {SCORE_THRESHOLD}/100</div>
    <div class="stats">
      <div class="stat">
        <div class="stat-val" style="color:#22c55e">{apply_count}</div>
        <div class="stat-label">Apply</div>
      </div>
      <div class="stat">
        <div class="stat-val" style="color:#f59e0b">{consider_count}</div>
        <div class="stat-label">Consider</div>
      </div>
      <div class="stat">
        <div class="stat-val" style="color:#e2e8f0">{total}</div>
        <div class="stat-label">Total shown</div>
      </div>
    </div>
  </div>

  <div class="jobs">
    {cards_html if jobs else '<div class="no-jobs">No jobs scored above threshold yet. Run matcher.py first.</div>'}
  </div>
</body>
</html>"""


def run_report():
    Path("output").mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    jobs = get_scored_jobs(conn, SCORE_THRESHOLD)
    conn.close()

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    html = generate_report(jobs, generated_at)

    output_path = Path(REPORT_OUTPUT_PATH)
    output_path.write_text(html, encoding="utf-8")
    print(f"✅ Report saved to {output_path}")
    print(f"   Open in browser: file://{output_path.resolve()}")
    print(f"   {len(jobs)} jobs shown (score ≥ {SCORE_THRESHOLD})")


if __name__ == "__main__":
    run_report()
