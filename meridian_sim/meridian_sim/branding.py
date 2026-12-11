"""Branded HTML for every email we send: navy header with the logo, gold button,
navy footer. Table layout and inline styles, so it holds up in Gmail and Outlook.
"""

from frappe.utils import escape_html, get_url

NAVY_DEEP, NAVY, GOLD, GOLD_LIGHT = "#0a1e3c", "#1e5c83", "#c4a041", "#e8c56b"
INK, MUTED, BG, BORDER = "#132338", "#5b6675", "#f5f7fa", "#e3e7ee"
FONT = "-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
LOGO_PATH = "/assets/meridian_sim/images/kb-email-logo.png"


def paragraph(text: str) -> str:
    """`text` is already HTML-safe (escape user text with escape_html first)."""
    return f'<p style="margin:0 0 16px;font-size:15px;line-height:1.65;color:{INK};">{text}</p>'


def callout(text: str) -> str:
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:4px 0 18px;">'
            f'<tr><td style="background:#fbf6e6;border-left:4px solid {GOLD};padding:14px 16px;'
            f'font-size:14.5px;line-height:1.6;color:{INK};">{text}</td></tr></table>')


def task_list(tasks, date_fn) -> str:
    rows = "".join(
        f'<tr><td style="padding:11px 14px;border-top:1px solid {BORDER};font-size:14.5px;color:{INK};">'
        f"{escape_html(t.title)}</td>"
        f'<td align="right" style="padding:11px 14px;border-top:1px solid {BORDER};font-size:12.5px;'
        f'font-weight:600;color:{NAVY};white-space:nowrap;">Due {date_fn(t.due_at)}</td></tr>'
        for t in tasks
    )
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'style="margin:0 0 20px;border:1px solid {BORDER};border-radius:8px;border-collapse:separate;">'
            f"{rows}</table>")


def facts(rows) -> str:
    """(label, value) rows; values are escaped here."""
    body = "".join(
        f'<tr><td style="padding:9px 12px;border-top:1px solid {BORDER};font-size:13px;color:{MUTED};width:34%;'
        f'vertical-align:top;">{escape_html(k)}</td><td style="padding:9px 12px;border-top:1px solid {BORDER};'
        f'font-size:14.5px;color:{INK};">{escape_html(str(v)) if v else "-"}</td></tr>'
        for k, v in rows
    )
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'style="margin:0 0 20px;border:1px solid {BORDER};border-collapse:separate;border-radius:8px;">{body}</table>')


def score_card(score, band: str) -> str:
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 20px;">'
            f'<tr><td align="center" style="background:{NAVY_DEEP};border-radius:10px;padding:22px;">'
            f'<div style="font-size:44px;font-weight:800;color:{GOLD_LIGHT};line-height:1;">{score}'
            f'<span style="font-size:18px;color:#aebbd6;">/100</span></div>'
            f'<div style="margin-top:8px;font-size:14px;letter-spacing:1px;text-transform:uppercase;color:#fff;'
            f'font-weight:700;">{escape_html(band)}</div></td></tr></table>')


def button(label: str, url: str) -> str:
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 22px;"><tr>'
            f'<td align="center" bgcolor="{GOLD}" style="border-radius:999px;">'
            f'<a href="{url}" style="display:inline-block;padding:13px 30px;font-size:15px;font-weight:700;'
            f'color:#2b1d00;text-decoration:none;border-radius:999px;">{escape_html(label)}</a></td></tr></table>')


def render(preheader: str, heading: str, body_html: str, kicker: str = "Meridian Sim") -> str:
    logo = get_url(LOGO_PATH)
    site = get_url("/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>{escape_html(heading)}</title></head>
<body style="margin:0;padding:0;background:{BG};font-family:{FONT};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:{BG};">{escape_html(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{BG}" style="background:{BG};">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;">
  <tr><td align="center" bgcolor="{NAVY_DEEP}" style="background:{NAVY_DEEP};border-radius:14px 14px 0 0;
      border-bottom:3px solid {GOLD};padding:26px 20px 22px;">
    <img src="{logo}" width="84" height="84" alt="Knowledge Bridge Academy"
         style="display:block;margin:0 auto 12px;border-radius:14px;background:#fff;border:0;">
    <div style="font-size:12px;letter-spacing:2px;text-transform:uppercase;color:{GOLD_LIGHT};font-weight:700;">
      {escape_html(kicker)}</div>
    <div style="margin-top:4px;font-size:20px;font-weight:800;color:#ffffff;">Knowledge Bridge Academy</div>
  </td></tr>
  <tr><td bgcolor="#ffffff" style="background:#ffffff;padding:32px 30px 14px;border-left:1px solid {BORDER};
      border-right:1px solid {BORDER};">
    <h1 style="margin:0 0 18px;font-size:23px;line-height:1.3;color:{NAVY_DEEP};">{escape_html(heading)}</h1>
    {body_html}
  </td></tr>
  <tr><td align="center" bgcolor="{NAVY_DEEP}" style="background:{NAVY_DEEP};border-radius:0 0 14px 14px;
      padding:22px 24px;font-size:12.5px;line-height:1.6;color:#aebbd6;">
    <strong style="color:#ffffff;">Knowledge Bridge Academy</strong><br>
    A CA-community platform training students on Meridian Sim, a 12-week accounting job simulation.<br>
    <a href="{site}" style="color:{GOLD_LIGHT};text-decoration:none;">{escape_html(site.rstrip('/').split('//')[-1])}</a>
    &nbsp;&middot;&nbsp; This is a training simulation. All companies and people in it are fictional.
  </td></tr>
</table></td></tr></table></body></html>"""
