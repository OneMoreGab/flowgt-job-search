# seek-hunter / config.py

KEYWORD_GROUPS = [
    "software developer",
    "software engineer",
    "web developer",
    "devops engineer",
    "ai engineer",
    "solutions architect",
]

LOCATIONS = [
    {"label": "Christchurch", "seek_where": "Christchurch-Canterbury"},
    {"label": "All NZ",       "seek_where": "All-New-Zealand"},
    {"label": "Remote",       "seek_where": "remote"},
]

DATE_POSTED_DAYS = 7
MAX_PAGES_PER_KEYWORD = 2

TITLE_BLACKLIST = [
    "senior", "lead", "principal", "manager", "director", "head of",
    "mechanical", "electrical", "civil", "structural", "firmware",
    "maintenance", "pavement", "transmission",
]

COMPANY_BLACKLIST = []

REPORT_OUTPUT_PATH = "output/report.html"
DB_PATH = "jobs.db"