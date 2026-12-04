"""Run notify.py as usual, then also save the HTML email it built to output/email-preview.html.

Run from the repository root after filter.py:  python3 docs/demo/save_email_preview.py
Without GMAIL_* settings no email is sent; you still get the WeChat text and this preview.
"""
import runpy
from pathlib import Path

g = runpy.run_path("notify.py")
out = Path("output/email-preview.html")
out.write_text(g["html_msg"], encoding="utf-8")
print(f"Saved → {out}")
