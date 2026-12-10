import logging
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def smtp_configured():
    return bool((os.getenv("SMTP_HOST") or "").strip())


def _send_email(subject, body, extra_recipients=None):
    """Send an email through the configured SMTP server (e.g. AWS SES SMTP)."""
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
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = ", ".join(recipients)
    msg.set_content(body)

    try:
        with smtplib.SMTP(host, port, timeout=10) as server:
            if use_tls:
                server.starttls()
            if username and password:
                server.login(username, password)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Alert email failed: %s", exc)
        return False


def send_low_stock_alert(product, extra_recipients=None):
    """Email a low-stock alert. Returns True if sent."""
    return _send_email(
        f"[Smart Warehouse] Low Stock Alert: {product.name} ({product.sku})",
        f"Low stock alert triggered for {product.name} (SKU: {product.sku}).\n"
        f"Available quantity: {product.quantity}\n"
        f"Minimum threshold: {product.min_stock}\n"
        f"Please restock at your earliest convenience.",
        extra_recipients,
    )


def send_dispatch_blocked_alert(product, requested, extra_recipients=None):
    """Email an alert when a dispatch (stock-out) is refused for lack of stock."""
    return _send_email(
        f"[Smart Warehouse] Dispatch blocked - low stock: {product.name} ({product.sku})",
        f"A dispatch of {requested} units of {product.name} (SKU: {product.sku}) was refused.\n"
        f"Available quantity: {product.quantity}\n"
        f"Minimum threshold: {product.min_stock}\n"
        f"Please restock this item.",
        extra_recipients,
    )
