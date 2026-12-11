"""The completion certificate and ratings report as HTML for wkhtmltopdf.

Pure (no frappe): CI tests it without a bench.
"""

import base64
from html import escape
from pathlib import Path

LOGO = Path(__file__).resolve().parent / "public" / "images" / "kb-cert-logo.png"
NAVY_DEEP, NAVY, GOLD = "#0a1e3c", "#1e5c83", "#c4a041"
DIMENSIONS = [
    ("accuracy", "Accuracy", 25), ("ownership", "Ownership", 20), ("responsiveness", "Responsiveness", 15),
    ("communication", "Communication", 15), ("analytical", "Analytical thinking", 15), ("ai_usage", "AI usage", 10),
]
PASS_SCORE = 60
# Frappe always applies 15mm top and bottom, so the page below is A4 minus those.
PDF_OPTIONS = {"margin-left": "0.1mm", "margin-right": "0.1mm", "page-size": "A4"}

CSS = f"""
@page {{ size: A4; margin: 0; }}
body {{ margin: 0; font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #132338; }}
.page {{ width: 210mm; height: 264mm; box-sizing: border-box; padding: 4mm 10mm; overflow: hidden; page-break-after: always; }}
.page:last-child {{ page-break-after: auto; }}
.rep {{ padding: 2mm 12mm; }}
.frame {{ border: 2.2mm solid {NAVY_DEEP}; height: 100%; box-sizing: border-box; padding: 2mm; }}
.inner {{ border: 0.6mm solid {GOLD}; height: 100%; box-sizing: border-box; padding: 7mm 14mm; text-align: center; overflow: hidden; }}
.logo {{ width: 28mm; height: 28mm; }}
.kicker {{ margin-top: 3mm; letter-spacing: 3px; font-size: 11pt; color: {GOLD}; font-weight: bold; text-transform: uppercase; }}
h1 {{ font-size: 30pt; margin: 2mm 0 0; color: {NAVY_DEEP}; font-family: Georgia, 'Times New Roman', serif; font-weight: normal; }}
.line {{ width: 40mm; height: 0.8mm; background: {GOLD}; margin: 5mm auto; }}
.small {{ font-size: 11.5pt; color: #5b6675; }}
.name {{ font-size: 27pt; color: {NAVY}; font-family: Georgia, serif; margin: 3mm 0 3mm; }}
.body {{ font-size: 12.5pt; line-height: 1.6; margin: 0 8mm; }}
.score {{ margin: 5mm auto 2mm; background: {NAVY_DEEP}; color: #fff; width: 78mm; padding: 3.5mm 0; }}
.score b {{ font-size: 30pt; color: #e8c56b; }}
.band {{ letter-spacing: 2px; text-transform: uppercase; font-size: 11pt; font-weight: bold; }}
table.bars {{ width: 128mm; margin: 4mm auto 0; border-collapse: collapse; font-size: 10.5pt; text-align: left; }}
table.bars td {{ padding: 1.6mm 0; }}
.track {{ background: #e3e7ee; height: 3.2mm; width: 62mm; }}
.fill {{ background: {NAVY}; height: 3.2mm; }}
.sign {{ margin-top: 7mm; font-size: 10pt; color: #5b6675; }}
.sign span {{ display: inline-block; border-top: 0.3mm solid #8a94a6; padding-top: 1.5mm; width: 62mm; margin: 0 6mm; }}
.report {{ padding: 6mm 4mm; text-align: left; }}
.report h2 {{ color: {NAVY_DEEP}; font-size: 18pt; margin: 0 0 2mm; font-family: Georgia, serif; font-weight: normal; }}
.report h3 {{ color: {NAVY}; font-size: 12pt; margin: 6mm 0 2mm; }}
.report p, .report li {{ font-size: 10pt; line-height: 1.5; margin: 0 0 2mm; }}
table.t {{ width: 100%; border-collapse: collapse; font-size: 9pt; }}
table.t tr {{ page-break-inside: avoid; }}
table.t th {{ background: {NAVY_DEEP}; color: #fff; text-align: left; padding: 1.6mm 2mm; }}
table.t td {{ padding: 1.3mm 2mm; border-bottom: 0.2mm solid #e3e7ee; }}
.fail {{ color: #9b1c12; }}
"""


def _logo() -> str:
    return "data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode()


def _bars(scores: dict) -> str:
    rows = "".join(
        f'<tr><td width="42%">{label} <span class="small">({weight}%)</span></td>'
        f'<td><div class="track"><div class="fill" style="width:{scores.get(key, 0)}%"></div></div></td>'
        f'<td width="12%" align="right"><b>{scores.get(key, 0)}</b></td></tr>'
        for key, label, weight in DIMENSIONS
    )
    return f'<table class="bars">{rows}</table>'


def _list(items) -> str:
    return "<ul>" + "".join(f"<li>{escape(str(i))}</li>" for i in (items or [])) + "</ul>"


def build(d: dict) -> str:
    """d: student, instance, certificate_no, date, report (aggregate + narrative), tasks [{week,title,score}]."""
    r = d["report"]
    passed = r["overall"] >= PASS_SCORE
    logo = _logo()
    cert = ""
    if passed:
        cert = f"""<div class="page"><div class="frame"><div class="inner">
          <img class="logo" src="{logo}">
          <div class="kicker">Knowledge Bridge Academy</div>
          <h1>Certificate of Completion</h1><div class="line"></div>
          <div class="small">This is to certify that</div>
          <div class="name">{escape(d['student'])}</div>
          <div class="body">has completed the 12-week <b>Meridian Sim</b> accounting job simulation as the
            accountant of Meridian Trading, completing {r['completed']} of {r['released']} tasks and passing
            {r['passed']}, each marked against a Chartered Accountant's marking guide.</div>
          <div class="score"><b>{r['overall']}</b> / 100<div class="band">{escape(r['band'])}</div></div>
          {_bars(r['scores'])}
          <div class="sign"><span>Knowledge Bridge Academy</span><span>Date: {escape(d['date'])}</span></div>
          <div class="small" style="margin-top:4mm;">Certificate no. {escape(d['certificate_no'])}</div>
        </div></div></div>"""
    rows = "".join(
        f'<tr><td>{t["week"]}</td><td>{escape(t["title"])}</td>'
        f'<td class="{"fail" if t["score"] is None or t["score"] < PASS_SCORE else ""}">'
        f'{"Not done" if t["score"] is None else t["score"]}</td></tr>'
        for t in d["tasks"]
    )
    verdict = "" if passed else (
        '<p class="fail"><b>Certificate not issued:</b> the overall score is below the pass mark of '
        f'{PASS_SCORE}.</p>')
    report = f"""<div class="rep"><div class="report">
      <h2>Performance report: {escape(d['student'])}</h2>
      <p class="small">Overall <b>{r['overall']}/100 ({escape(r['band'])})</b> &middot; {escape(d['date'])}
        &middot; Ref. {escape(d['certificate_no'])}</p>{verdict}
      {_bars(r['scores'])}
      <h3>Appraisal</h3>{"".join(f"<p>{escape(p)}</p>" for p in str(r.get('narrative') or '').split(chr(10)) if p.strip())}
      <h3>Strengths</h3>{_list(r.get('strengths'))}
      <h3>Development areas</h3>{_list(r.get('development_areas'))}
      <h3>Recommended next steps</h3>{_list(r.get('recommended_next_steps'))}
      <h3>Marks for each task</h3>
      <table class="t"><tr><th width="8%">Week</th><th>Task</th><th width="14%">Score</th></tr>{rows}</table>
    </div></div>"""
    return f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{cert}{report}</body></html>"
