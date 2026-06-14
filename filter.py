"""
seek-hunter / filter.py
Accurate filter for software dev roles only. No scoring.
"""

import json, glob, re
from pathlib import Path
from datetime import datetime

# Dev roles
DEV_KEYWORDS = [
    "developer", "devops", "full stack", "fullstack", "full-stack",
    "software engineer", "web engineer", "cloud engineer",
    "platform engineer", "site reliability", "sre", "solutions architect",
    "solution architect", "automation engineer",
    "mobile application", "mobile developer", "integration engineer",
    "process automation", "graduate software", "graduate developer",
]

# Data roles
DATA_KEYWORDS = [
    "data analyst", "data scientist", "machine learning engineer", "data engineer",
    "business intelligence", "associate engineer",
]

KEEP = DEV_KEYWORDS + DATA_KEYWORDS

def categorize_job(title):
    """Returns 'dev', 'data', or None"""
    t = title.lower()
    if any(kw in t for kw in DEV_KEYWORDS):
        return "dev"
    if any(kw in t for kw in DATA_KEYWORDS):
        return "data"
    return None

# Exclude if title contains ANY of these (takes priority over KEEP)
EXCLUDE = [
    "mechanical", "civil", "electrical", "structural", "geotechnical",
    "pavement", "firmware", "hardware", "electronics", "transmission",
    "maintenance", "procurement", "manufacturing", "landscape", "architectural",
    "lecturer", "tutor", "shift engineer", "asset engineer", "field engineer",
    "project engineer", "supplier quality", "euc engineer", "intune engineer",
    "desktop engineer", "security engineer", "physical security",
    "design engineer", "level 3 engineer", "network engineer",
]

# Load latest raw jobs file (skip filtered ones)
output_dir = Path("output")
json_files = sorted([f for f in glob.glob(str(output_dir / "jobs_*.json"))
                     if "filtered" not in f], reverse=True)

if not json_files:
    print("No jobs JSON found. Run scraper.py first.")
    exit(1)

latest = json_files[0]
print(f"Loading {latest}...")
data = json.loads(Path(latest).read_text(encoding="utf-8"))
jobs = data.get("jobs", data) if isinstance(data, dict) else data
print(f"Total raw jobs:  {len(jobs)}")

# Deduplicate by job ID (strip all URL params and tracking)
def extract_job_id(url):
    try:
        return re.search(r'/job/(\d+)', url).group(1)
    except Exception:
        return url

seen_ids = set()
unique = []
for job in jobs:
    jid = extract_job_id(job.get("url", ""))
    if jid not in seen_ids:
        seen_ids.add(jid)
        job["url"] = f"https://www.seek.co.nz/job/{jid}"
        unique.append(job)

print(f"After dedup:     {len(unique)}")

# Filter
filtered, excl, no_match = [], 0, 0
for job in unique:
    t = job.get("title", "").lower()
    if any(ex in t for ex in EXCLUDE):
        excl += 1
        continue
    category = categorize_job(job.get("title", ""))
    if category:
        job["category"] = category
        filtered.append(job)
    else:
        no_match += 1

print(f"Excluded:        {excl + no_match} (wrong field: {excl}, no match: {no_match})")
print(f"✅ Kept:         {len(filtered)}")

# Save
out = output_dir / "jobs_filtered.json"
out.write_text(json.dumps({
    "scraped_at": data.get("scraped_at", "") if isinstance(data, dict) else "",
    "filtered_at": datetime.now().isoformat(),
    "total": len(filtered),
    "jobs": filtered,
}, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"\nSaved → {out}")
print("Run: python notify.py")