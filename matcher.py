"""
seek-hunter / matcher.py
Scores unscored jobs in the DB using Claude API.

Scoring dimensions (inspired by career-ops A-F system, simplified for NZ market):
  1. Tech stack match      — does the JD match your core skills?
  2. Role level fit        — junior/intermediate, not senior?
  3. Location fit          — Christchurch or remote?
  4. Career progression    — does this move you toward dev, not support?
  5. Company quality       — is this a real dev role at a real company?

Output per job: score 0-100, grade A-F, matched skills, gaps, recommendation
"""

import json
import os
import sqlite3
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from config import DB_PATH

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

CV_PATH = Path("cv.md")
SCORE_THRESHOLD = 60  # Only show jobs scoring >= this in the report


def load_cv() -> str:
    if CV_PATH.exists():
        return CV_PATH.read_text(encoding="utf-8")
    return "No CV profile found. Please create cv.md."


def get_unscored_jobs(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("""
        SELECT id, job_title, company, location, job_type, salary, posted_date, jd, keyword
        FROM jobs
        WHERE score IS NULL AND jd != ''
        ORDER BY scraped_at DESC
    """).fetchall()

    return [
        {
            "id": r[0], "title": r[1], "company": r[2], "location": r[3],
            "job_type": r[4], "salary": r[5], "posted_date": r[6],
            "jd": r[7][:3000],  # Truncate very long JDs to save tokens
            "keyword": r[8],
        }
        for r in rows
    ]


def build_prompt(job: dict, cv: str) -> str:
    return f"""You are a job-match evaluator for a developer transitioning into software development in New Zealand.

## Candidate Profile
{cv}

## Job to Evaluate
**Title:** {job['title']}
**Company:** {job['company']}
**Location:** {job['location']}
**Type:** {job['job_type']}
**Salary:** {job['salary'] or 'Not specified'}
**Posted:** {job['posted_date']}

**Job Description:**
{job['jd']}

## Instructions
Evaluate this job against the candidate profile. Return ONLY a valid JSON object, no other text.

Score each dimension 0-20:
- tech_match: How well does the tech stack align? (.NET/C#/Python/Django/React gets high scores)
- level_fit: Is this junior/intermediate level? (senior/lead = 0, junior/mid = 20)
- location_fit: Christchurch or remote NZ? (overseas = 0, remote NZ = 15, Christchurch = 20)
- career_progression: Does this move candidate toward dev career? (pure support = 0, dev role = 20)
- opportunity_quality: Is this a real quality opportunity? (recruiter spam/vague = 0, clear real company = 20)

Return this exact JSON structure:
{{
  "score": <total 0-100>,
  "grade": "<A/B/C/D/F>",
  "tech_match": <0-20>,
  "level_fit": <0-20>,
  "location_fit": <0-20>,
  "career_progression": <0-20>,
  "opportunity_quality": <0-20>,
  "matched_skills": ["skill1", "skill2"],
  "missing_skills": ["skill1", "skill2"],
  "recommendation": "<apply/consider/skip>",
  "summary": "<2-3 sentence honest assessment in plain English>"
}}

Grade scale: A=85+, B=70-84, C=55-69, D=40-54, F=below 40
"""


def score_job(job: dict, cv: str) -> dict | None:
    prompt = build_prompt(job, cv)
    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=600,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.content[0].text.strip()

        # Strip markdown fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"  [!] JSON parse error for '{job['title']}': {e}")
        return None
    except Exception as e:
        print(f"  [!] API error for '{job['title']}': {e}")
        return None


def save_score(conn: sqlite3.Connection, job_id: str, result: dict):
    conn.execute("""
        UPDATE jobs SET score = ?, score_data = ? WHERE id = ?
    """, (result["score"], json.dumps(result), job_id))
    conn.commit()


def run_matcher():
    conn = sqlite3.connect(DB_PATH)
    cv = load_cv()
    jobs = get_unscored_jobs(conn)

    if not jobs:
        print("✅ No unscored jobs found. Run scraper.py first.")
        conn.close()
        return

    print(f"Scoring {len(jobs)} jobs with Claude API...\n")

    scored = 0
    for i, job in enumerate(jobs, 1):
        print(f"[{i}/{len(jobs)}] {job['title']} @ {job['company']}")
        result = score_job(job, cv)

        if result:
            save_score(conn, job["id"], result)
            grade = result.get("grade", "?")
            score = result.get("score", 0)
            rec = result.get("recommendation", "?")
            print(f"  → Grade {grade} ({score}/100) — {rec}")
            print(f"  → {result.get('summary', '')[:100]}...")
            scored += 1
        else:
            print(f"  → Failed to score")

    conn.close()
    print(f"\n✅ Done. Scored {scored}/{len(jobs)} jobs.")
    print(f"   Run report.py to generate HTML report.")


if __name__ == "__main__":
    run_matcher()
