"""
seek-hunter / notify.py
Generates WeChat message + sends email with new jobs only.
"""

import json, sqlite3, re, smtplib, os
from datetime import datetime
from pathlib import Path
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

MAX_JOBS          = 30
SENT_DB           = "sent_jobs.db"
GMAIL_USER        = os.getenv("GMAIL_USER")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
GMAIL_TO          = os.getenv("GMAIL_TO")

# ── Sent tracking ─────────────────────────────────────────────────────────────
def init_sent_db():
    conn = sqlite3.connect(SENT_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sent (
            job_id  TEXT PRIMARY KEY,
            title   TEXT,
            company TEXT,
            sent_at TEXT
        )
    """)
    conn.commit()
    return conn

def already_sent(conn, job_id):
    return conn.execute("SELECT 1 FROM sent WHERE job_id=?", (job_id,)).fetchone() is not None

def mark_sent(conn, job_id, title, company):
    conn.execute("INSERT OR IGNORE INTO sent (job_id,title,company,sent_at) VALUES (?,?,?,?)",
                 (job_id, title, company, datetime.now().isoformat()))
    conn.commit()

# ── Helpers ───────────────────────────────────────────────────────────────────
def extract_job_id(url):
    try:
        return re.search(r'/job/(\d+)', url).group(1)
    except:
        return None

def short_url(url):
    jid = extract_job_id(url)
    return f"nz.seek.com/job/{jid}" if jid else url

def full_url(url):
    jid = extract_job_id(url)
    return f"https://www.seek.co.nz/job/{jid}" if jid else url

# ── Load jobs ─────────────────────────────────────────────────────────────────
filtered_path = Path("output/jobs_filtered.json")
if not filtered_path.exists():
    print("No filtered jobs. Run scraper.py and filter.py first.")
    exit(1)

data = json.loads(filtered_path.read_text(encoding="utf-8"))
jobs = data.get("jobs", data) if isinstance(data, dict) else data

# ── Split by category and location ────────────────────────────────────────────
def is_christchurch(job):
    loc = job.get("location", "").lower()
    return any(w in loc for w in ["christchurch", "riccarton", "burnside", "hornby", "papanui", "sydenham", "addington", "canterbury"])

dev_jobs  = [j for j in jobs if j.get("category") == "dev"]
data_jobs = [j for j in jobs if j.get("category") == "data"]

dev_chch = [j for j in dev_jobs if is_christchurch(j)]
dev_nz   = [j for j in dev_jobs if not is_christchurch(j)]

data_chch = [j for j in data_jobs if is_christchurch(j)]
data_nz   = [j for j in data_jobs if not is_christchurch(j)]

# ── Find new jobs only ────────────────────────────────────────────────────────
conn = init_sent_db()

def filter_new(job_list):
    new = []
    for job in job_list:
        jid = extract_job_id(job.get("url", ""))
        if jid and not already_sent(conn, jid):
            new.append(job)
    return new

new_dev_chch = filter_new(dev_chch)
new_dev_nz   = filter_new(dev_nz)
new_data_chch = filter_new(data_chch)
new_data_nz   = filter_new(data_nz)
all_new      = new_dev_chch + new_dev_nz + new_data_chch + new_data_nz

today = datetime.now().strftime("%m/%d")

# ── Build plain text (WeChat) ─────────────────────────────────────────────────
def build_text(dev_chch, dev_nz, data_chch, data_nz, today):
    lines = [f"💼 NZ 职位更新 {today}"]

    if not dev_chch and not dev_nz and not data_chch and not data_nz:
        lines.append("\n今日暂无新职位 🙂")
        return "\n".join(lines)

    # Dev section
    if dev_chch or dev_nz:
        lines.append(f"\n═══ 🧑‍💻 开发职位 Dev Jobs ═══")
        if dev_chch:
            lines.append(f"\n📍 Christchurch 本地 ({len(dev_chch)} 个)")
            lines.append("─" * 22)
            for i, j in enumerate(dev_chch[:20], 1):
                lines.append(f"{i}. {j.get('title','')}")
                lines.append(f"   🏢 {j.get('company','')}")
                if j.get('salary'): lines.append(f"   💰 {j['salary']}")
                lines.append(f"   🔗 {short_url(j.get('url',''))}")
                lines.append("")

        if dev_nz:
            lines.append(f"🌏 全 NZ + Remote ({len(dev_nz)} 个)")
            lines.append("─" * 22)
            for i, j in enumerate(dev_nz[:50], 1):
                lines.append(f"{i}. {j.get('title','')}")
                lines.append(f"   🏢 {j.get('company','')}")
                lines.append(f"   📍 {j.get('location','')}")
                if j.get('salary'): lines.append(f"   💰 {j['salary']}")
                lines.append(f"   🔗 {short_url(j.get('url',''))}")
                lines.append("")

    # Data section
    if data_chch or data_nz:
        lines.append(f"\n═══ 📊 数据职位 Data Jobs ═══")
        if data_chch:
            lines.append(f"\n📍 Christchurch 本地 ({len(data_chch)} 个)")
            lines.append("─" * 22)
            for i, j in enumerate(data_chch[:20], 1):
                lines.append(f"{i}. {j.get('title','')}")
                lines.append(f"   🏢 {j.get('company','')}")
                if j.get('salary'): lines.append(f"   💰 {j['salary']}")
                lines.append(f"   🔗 {short_url(j.get('url',''))}")
                lines.append("")

        if data_nz:
            lines.append(f"🌏 全 NZ + Remote ({len(data_nz)} 个)")
            lines.append("─" * 22)
            for i, j in enumerate(data_nz[:50], 1):
                lines.append(f"{i}. {j.get('title','')}")
                lines.append(f"   🏢 {j.get('company','')}")
                lines.append(f"   📍 {j.get('location','')}")
                if j.get('salary'): lines.append(f"   💰 {j['salary']}")
                lines.append(f"   🔗 {short_url(j.get('url',''))}")
                lines.append("")

    lines.append("─" * 22)
    lines.append("🤖 Seek Hunter 自动整理 · 每日更新")
    return "\n".join(lines)

# ── Build HTML email ──────────────────────────────────────────────────────────
def build_html(dev_chch, dev_nz, data_chch, data_nz, today):
    def job_rows(job_list, limit=20):
        rows = ""
        for j in job_list[:limit]:
            url   = full_url(j.get("url",""))
            title = j.get("title","")
            co    = j.get("company","")
            loc   = j.get("location","")
            sal   = f"<br><span style='color:#16a34a;font-size:13px'>💰 {j['salary']}</span>" if j.get("salary") else ""
            rows += f"""
            <tr>
              <td style="padding:10px 8px;border-bottom:1px solid #f1f5f9">
                <a href="{url}" style="font-weight:600;color:#2563eb;text-decoration:none;font-size:14px">{title}</a>
                <br><span style="color:#64748b;font-size:13px">🏢 {co} &nbsp;·&nbsp; 📍 {loc}</span>{sal}
              </td>
            </tr>"""
        return rows

    # Dev section
    dev_header = ""
    if dev_chch or dev_nz:
        dev_header = f"""
      <h1 style="color:#0f172a;font-size:18px;margin:20px 0 12px;padding-bottom:8px;border-bottom:3px solid #3b82f6">
        🧑‍💻 开发职位 Dev Jobs
      </h1>"""

    dev_chch_section = ""
    if dev_chch:
        dev_chch_section = f"""
        <h2 style="color:#0f172a;font-size:16px;margin:16px 0 8px;padding-bottom:6px;border-bottom:2px solid #3b82f6">
          📍 Christchurch 本地 &nbsp;<span style="font-weight:400;color:#64748b;font-size:14px">{len(dev_chch)} 个新职位</span>
        </h2>
        <table width="100%" cellpadding="0" cellspacing="0">{job_rows(dev_chch, limit=20)}</table>"""

    dev_nz_section = ""
    if dev_nz:
        dev_nz_section = f"""
        <h2 style="color:#0f172a;font-size:16px;margin:16px 0 8px;padding-bottom:6px;border-bottom:2px solid #3b82f6">
          🌏 全 NZ + Remote &nbsp;<span style="font-weight:400;color:#64748b;font-size:14px">{len(dev_nz)} 个新职位</span>
        </h2>
        <table width="100%" cellpadding="0" cellspacing="0">{job_rows(dev_nz, limit=50)}</table>"""

    # Data section
    data_header = ""
    if data_chch or data_nz:
        data_header = f"""
      <h1 style="color:#0f172a;font-size:18px;margin:20px 0 12px;padding-bottom:8px;border-bottom:3px solid #8b5cf6">
        📊 数据职位 Data Jobs
      </h1>"""

    data_chch_section = ""
    if data_chch:
        data_chch_section = f"""
        <h2 style="color:#0f172a;font-size:16px;margin:16px 0 8px;padding-bottom:6px;border-bottom:2px solid #8b5cf6">
          📍 Christchurch 本地 &nbsp;<span style="font-weight:400;color:#64748b;font-size:14px">{len(data_chch)} 个新职位</span>
        </h2>
        <table width="100%" cellpadding="0" cellspacing="0">{job_rows(data_chch, limit=20)}</table>"""

    data_nz_section = ""
    if data_nz:
        data_nz_section = f"""
        <h2 style="color:#0f172a;font-size:16px;margin:16px 0 8px;padding-bottom:6px;border-bottom:2px solid #8b5cf6">
          🌏 全 NZ + Remote &nbsp;<span style="font-weight:400;color:#64748b;font-size:14px">{len(data_nz)} 个新职位</span>
        </h2>
        <table width="100%" cellpadding="0" cellspacing="0">{job_rows(data_nz, limit=50)}</table>"""

    return f"""
    <html><body style="font-family:-apple-system,sans-serif;max-width:600px;margin:0 auto;padding:20px;color:#0f172a">
      <div style="background:#1e293b;color:white;padding:16px 20px;border-radius:10px;margin-bottom:20px">
        <h1 style="margin:0;font-size:18px">💼 NZ 职位更新</h1>
        <p style="margin:4px 0 0;color:#94a3b8;font-size:13px">{today} · Seek Hunter</p>
      </div>
      {dev_header}
      {dev_chch_section}
      {dev_nz_section}
      {data_header}
      {data_chch_section}
      {data_nz_section}
      <p style="color:#94a3b8;font-size:12px;margin-top:24px;text-align:center">
        🤖 由 Seek Hunter 自动整理 · 每日更新
      </p>
    </body></html>"""

# ── Send email ────────────────────────────────────────────────────────────────
def send_email(subject, html_body):
    if not GMAIL_USER or not GMAIL_APP_PASSWORD or not GMAIL_TO:
        print("  [!] Email config missing in .env — skipping email")
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = GMAIL_USER
        msg["To"]      = GMAIL_TO
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        # Split comma-separated recipients and strip whitespace
        recipients = [addr.strip() for addr in GMAIL_TO.split(",")]

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_USER, recipients, msg.as_string())
        return True
    except Exception as e:
        print(f"  [!] Email failed: {e}")
        return False

# ── Run ───────────────────────────────────────────────────────────────────────
text_msg = build_text(new_dev_chch, new_dev_nz, new_data_chch, new_data_nz, today)
html_msg = build_html(new_dev_chch, new_dev_nz, new_data_chch, new_data_nz, today)

total_new = len(all_new)
dev_total = len(new_dev_chch) + len(new_dev_nz)
data_total = len(new_data_chch) + len(new_data_nz)
subject   = f"💼 NZ 职位 {today} — Dev: {dev_total} | Data: {data_total}"

# Print WeChat text
print("\n" + "=" * 50)
print("  COPY THIS TO WECHAT:")
print("=" * 50 + "\n")
print(text_msg)
print("\n" + "=" * 50)

# Send email
if total_new > 0:
    print("\nSending email...")
    ok = send_email(subject, html_msg)
    print("  ✅ Email sent!" if ok else "  ❌ Email failed")
else:
    print("\nNo new jobs today — email skipped")

# Mark all as sent
for job in all_new:
    jid = extract_job_id(job.get("url",""))
    if jid:
        mark_sent(conn, jid, job.get("title",""), job.get("company",""))

conn.close()

# Save text file
out = Path("output/wechat_message.txt")
out.write_text(text_msg, encoding="utf-8")
print(f"Saved → {out}")
print(f"\nNew today:")
print(f"  💼 Dev: {len(new_dev_chch)} Christchurch + {len(new_dev_nz)} NZ/Remote = {dev_total} total")
print(f"  📊 Data: {len(new_data_chch)} Christchurch + {len(new_data_nz)} NZ/Remote = {data_total} total")
print(f"  Total: {total_new}")