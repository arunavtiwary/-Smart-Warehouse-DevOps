import logging
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def smtp_configured():
    return bool((os.getenv("SMTP_HOST") or "").strip())


def send_low_stock_alert(product, extra_recipients=None):
    """Send a low-stock email alert if SMTP_HOST is configured.

    Returns True if an email was sent, False when SMTP is not configured or fails.
    """
    host = (os.getenv("SMTP_HOST") or "").strip()
    if not host:
        return False

    port = int(os.getenv("SMTP_PORT", "587"))
    username = (os.getenv("SMTP_USER") or "").strip()
    password = os.getenv("SMTP_PASSWORD") or ""
    use_tls = (os.getenv("SMTP_USE_TLS") or "true").lower() == "true"
    from_addr = (os.getenv("ALERT_FROM_EMAIL") or username or "noreply@smartwarehouse.local").strip()

    recipients = []
    env_to = (os.getenv("ALERT_TO_EMAIL") or "").strip()
    if env_to:
        recipients.extend([addr.strip() for addr in env_to.split(",") if addr.strip()])
    if extra_recipients:
        for addr in extra_recipients:
            if addr and addr.strip() and addr.strip() not in recipients:
                recipients.append(addr.strip())

    if not recipients:
        return False

    msg = EmailMessage()
    msg["Subject"] = f"[Smart Warehouse] Low Stock Alert: {product.name} ({product.sku})"
    msg["From"] = from_addr
    msg["To"] = ", ".join(recipients)
    msg.set_content(
        f"Low stock alert triggered for {product.name} (SKU: {product.sku}).\n"
        f"Available quantity: {product.quantity}\n"
        f"Minimum threshold: {product.min_stock}\n"
        f"Please restock at your earliest convenience."
    )

    try:
        with smtplib.SMTP(host, port, timeout=10) as server:
            if use_tls:
                server.starttls()
            if username and password:
                server.login(username, password)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Low-stock email alert failed: %s", exc)
        return False
