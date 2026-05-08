"""
Notification service for scan alerts.

Supports (configure via env vars):
  • Gmail / SMTP   — SMTP_USER + SMTP_PASS + ALERT_EMAIL
  • SendGrid       — SENDGRID_API_KEY + SENDGRID_FROM_EMAIL + ALERT_EMAIL
  • Email-to-SMS   — CARRIER_SMS_EMAIL  (free, no Twilio required)
  • Twilio SMS     — TWILIO_ACCOUNT_SID + TWILIO_AUTH_TOKEN + ALERT_PHONE

All channels are optional and fail gracefully when credentials are missing.
"""
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ── Email ─────────────────────────────────────────────────────────────────────
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
ALERT_EMAIL = os.environ.get("ALERT_EMAIL", "")
SENDGRID_API_KEY = os.environ.get("SENDGRID_API_KEY", "")
SENDGRID_FROM = os.environ.get("SENDGRID_FROM_EMAIL", "")

# ── SMS ───────────────────────────────────────────────────────────────────────
TWILIO_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM = os.environ.get("TWILIO_FROM_NUMBER", "")
ALERT_PHONE = os.environ.get("ALERT_PHONE", "")
CARRIER_SMS_EMAIL = os.environ.get("CARRIER_SMS_EMAIL", "")  # e.g. 5551234@vtext.com

# ── Feature flags ─────────────────────────────────────────────────────────────
NOTIFY_EMAIL = os.environ.get("SCAN_NOTIFY_EMAIL", "true").lower() == "true"
NOTIFY_SMS = os.environ.get("SCAN_NOTIFY_SMS", "false").lower() == "true"
APP_URL = os.environ.get("APP_URL", "")


# ── Message builders ──────────────────────────────────────────────────────────

def _plain_body(setups: List[Dict[str, Any]], market_ctx: Dict[str, Any]) -> str:
    regime = market_ctx.get("regime", "UNKNOWN")
    vix = market_ctx.get("vix", "--")
    n = len(setups)
    lines = [
        f"SwingScanner Alert — {n} Setup{'s' if n != 1 else ''} Found",
        f"Market: {regime} | VIX: {vix}",
        "",
    ]
    for i, s in enumerate(setups, 1):
        lines += [
            f"{i}. {s['ticker']} — {s['strategy']} (Grade {s['grade']})",
            f"   Entry: ${s['entry']} | Stop: ${s['stop']} | Target: ${s['target']}",
            f"   R/R: {s['risk_reward']} | Score: {s['composite_score']}",
        ]
        if s.get("rationale"):
            lines.append(f"   {s['rationale']}")
        lines.append("")
    if APP_URL:
        lines.append(f"Open scanner: {APP_URL}")
    return "\n".join(lines)


def _html_body(setups: List[Dict[str, Any]], market_ctx: Dict[str, Any]) -> str:
    regime = market_ctx.get("regime", "UNKNOWN")
    vix = market_ctx.get("vix", "--")
    n = len(setups)

    color = {"BULL": "#22c55e", "BEAR": "#ef4444", "CHOPPY": "#f97316", "NEUTRAL": "#eab308"}.get(
        regime, "#6b7280"
    )
    rows = ""
    for s in setups:
        rows += f"""
        <tr>
          <td style="font-weight:bold">{s['ticker']}</td>
          <td>{s['strategy']}</td>
          <td style="text-align:center">{s['grade']}</td>
          <td>${s['entry']}</td>
          <td>${s['stop']}</td>
          <td>${s['target']}</td>
          <td style="text-align:center">{s['risk_reward']}</td>
          <td style="text-align:center">{s['composite_score']}</td>
        </tr>
        <tr>
          <td colspan="8" style="font-size:12px;color:#6b7280;padding-bottom:8px">
            {s.get('rationale', '')}
          </td>
        </tr>"""

    url_row = f'<p><a href="{APP_URL}" style="color:#3b82f6">Open SwingScanner →</a></p>' if APP_URL else ""

    return f"""<!DOCTYPE html><html><body style="font-family:sans-serif;max-width:700px;margin:auto">
<h2 style="color:#1e293b">SwingScanner Alert — {n} Setup{'s' if n != 1 else ''} Found</h2>
<p>Market regime: <span style="color:{color};font-weight:bold">{regime}</span> &nbsp;|&nbsp; VIX: <b>{vix}</b></p>
<table border="0" cellpadding="6" cellspacing="0" style="border-collapse:collapse;width:100%">
  <thead style="background:#f1f5f9">
    <tr>
      <th align="left">Ticker</th><th align="left">Strategy</th><th>Grade</th>
      <th align="left">Entry</th><th align="left">Stop</th><th align="left">Target</th>
      <th>R/R</th><th>Score</th>
    </tr>
  </thead>
  <tbody>{rows}</tbody>
</table>
{url_row}
<p style="font-size:11px;color:#94a3b8">This is an automated alert from your SwingScanner.</p>
</body></html>"""


def _sms_text(setups: List[Dict[str, Any]], market_ctx: Dict[str, Any]) -> str:
    regime = market_ctx.get("regime", "?")
    vix = market_ctx.get("vix", "--")
    lines = [f"SwingScanner [{regime}] VIX:{vix}"]
    for s in setups[:3]:
        lines.append(
            f"{s['ticker']} {s['strategy']} G{s['grade']} "
            f"${s['entry']} R/R:{s['risk_reward']}"
        )
    if APP_URL:
        lines.append(APP_URL)
    return "\n".join(lines)


# ── Transport helpers ─────────────────────────────────────────────────────────

def _smtp_send(to: str, subject: str, plain: str, html: Optional[str] = None) -> bool:
    if not (SMTP_USER and SMTP_PASS and to):
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = SMTP_USER
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(plain, "plain"))
        if html:
            msg.attach(MIMEText(html, "html"))
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as srv:
            srv.ehlo()
            srv.starttls()
            srv.login(SMTP_USER, SMTP_PASS)
            srv.sendmail(SMTP_USER, to, msg.as_string())
        logger.info("SMTP email sent to %s", to)
        return True
    except Exception as exc:
        logger.error("SMTP failed (%s): %s", to, exc)
        return False


def _sendgrid_send(to: str, subject: str, plain: str, html: Optional[str] = None) -> bool:
    if not (SENDGRID_API_KEY and SENDGRID_FROM and to):
        return False
    try:
        from sendgrid import SendGridAPIClient  # type: ignore
        from sendgrid.helpers.mail import Mail  # type: ignore

        mail = Mail(from_email=SENDGRID_FROM, to_emails=to, subject=subject,
                    plain_text_content=plain, html_content=html)
        resp = SendGridAPIClient(SENDGRID_API_KEY).send(mail)
        logger.info("SendGrid sent (%s): status %s", to, resp.status_code)
        return True
    except Exception as exc:
        logger.error("SendGrid failed (%s): %s", to, exc)
        return False


def _twilio_send(message: str) -> bool:
    if not (TWILIO_SID and TWILIO_TOKEN and TWILIO_FROM and ALERT_PHONE):
        return False
    try:
        from twilio.rest import Client  # type: ignore

        Client(TWILIO_SID, TWILIO_TOKEN).messages.create(
            to=ALERT_PHONE, from_=TWILIO_FROM, body=message[:1600]
        )
        logger.info("Twilio SMS sent to %s", ALERT_PHONE)
        return True
    except Exception as exc:
        logger.error("Twilio failed: %s", exc)
        return False


# ── Public API ────────────────────────────────────────────────────────────────

def send_scan_alert(setups: List[Dict[str, Any]], market_ctx: Dict[str, Any]) -> None:
    """
    Send alert across all configured notification channels.
    Safe to call when nothing is configured — just logs and returns.
    """
    if not setups:
        return

    n = len(setups)
    regime = market_ctx.get("regime", "UNKNOWN")
    subject = f"SwingScanner: {n} Setup{'s' if n != 1 else ''} [{regime}]"

    plain = _plain_body(setups, market_ctx)
    html = _html_body(setups, market_ctx)

    # ── Email ──
    if NOTIFY_EMAIL and ALERT_EMAIL:
        sent = False
        if SENDGRID_API_KEY:
            sent = _sendgrid_send(ALERT_EMAIL, subject, plain, html)
        if not sent and SMTP_USER:
            _smtp_send(ALERT_EMAIL, subject, plain, html)

    # ── Free email-to-SMS via carrier gateway ──
    if CARRIER_SMS_EMAIL:
        sms = _sms_text(setups, market_ctx)
        if SENDGRID_API_KEY:
            _sendgrid_send(CARRIER_SMS_EMAIL, subject, sms)
        elif SMTP_USER:
            _smtp_send(CARRIER_SMS_EMAIL, "", sms)

    # ── Twilio SMS ──
    if NOTIFY_SMS:
        _twilio_send(_sms_text(setups, market_ctx))


def send_test_notification() -> Dict[str, Any]:
    """Send a test alert with dummy data. Used by /api/notify/test endpoint."""
    dummy_setups = [
        {
            "ticker": "TEST",
            "strategy": "Pullback",
            "grade": "A",
            "entry": 100.00,
            "stop": 96.00,
            "target": 112.00,
            "risk_reward": 3.0,
            "composite_score": 0.82,
            "rationale": "Test alert — notifications are working.",
        }
    ]
    dummy_ctx = {"regime": "TEST", "vix": 22.5}
    send_scan_alert(dummy_setups, dummy_ctx)

    channels = []
    if NOTIFY_EMAIL and ALERT_EMAIL and (SMTP_USER or SENDGRID_API_KEY):
        channels.append(f"email ({ALERT_EMAIL})")
    if CARRIER_SMS_EMAIL:
        channels.append(f"email-sms ({CARRIER_SMS_EMAIL})")
    if NOTIFY_SMS and TWILIO_SID:
        channels.append(f"twilio-sms ({ALERT_PHONE})")

    return {
        "sent_to": channels,
        "configured": bool(channels),
        "message": "Test alert dispatched." if channels else "No channels configured. Check your env vars.",
    }
