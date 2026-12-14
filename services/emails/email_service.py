import smtplib
from email.message import EmailMessage
from email.utils import formataddr

from core.config import settings
from core.logging_config import get_logger

logger = get_logger(__name__)

host = settings.smtp_host
port = settings.smtp_port
from_email = settings.form_email
username = settings.smtp_user_name
app_password = settings.smtp_password.get_secret_value()

def send_email(
    to_email: str,
    subject: str,
    body: str,
    is_html: bool = False
) -> bool:

    if settings.environment == "test":
        logger.info(
            "email_skipped_in_test",
            email_type="notification"
        )
        return True

    msg = EmailMessage()

    msg["From"] = formataddr((settings.app_name, settings.form_email))
    msg["To"] = to_email
    msg["Subject"] = subject

    if is_html:
        msg.set_content("Please use an HTML-compatible email client.")
        msg.add_alternative(body, subtype="html")
    else:
        msg.set_content(body)

    try:
        with smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            timeout=15
        ) as server:

            server.login(
                settings.smtp_user_name,
                settings.smtp_password.get_secret_value()
            )

            server.send_message(msg)

        logger.info("email_sent",email_type="notification")

        return True

    except (smtplib.SMTPException, OSError):
        logger.exception("email_send_failed")
        raise

def send_admin_email(to_email: str, subject: str, body: str, is_html: bool = False):
    return send_email(
        to_email, subject, body, is_html
    )

    

def send_user_email(to_email: str, subject: str, body: str, is_html: bool = False):
    return send_email(
        to_email, subject, body, is_html
    )
