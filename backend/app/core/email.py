import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import get_settings


class EmailDeliveryError(RuntimeError):
    pass


def _connect_smtp() -> smtplib.SMTP:
    settings = get_settings()
    client: smtplib.SMTP | None = None
    try:
        client = smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=10,
        )
        if settings.smtp_starttls:
            client.starttls(context=ssl.create_default_context())
        if settings.smtp_username:
            if settings.smtp_password is None:
                raise EmailDeliveryError("SMTP credentials are incomplete.")
            client.login(
                settings.smtp_username,
                settings.smtp_password.get_secret_value(),
            )
        return client
    except (OSError, smtplib.SMTPException) as error:
        if client is not None:
            client.close()
        raise EmailDeliveryError("Email delivery failed.") from error


def ensure_email_transport() -> None:
    client = _connect_smtp()
    try:
        client.noop()
    except (OSError, smtplib.SMTPException) as error:
        client.close()
        raise EmailDeliveryError("Email delivery failed.") from error
    finally:
        try:
            client.quit()
        except (OSError, smtplib.SMTPException):
            client.close()


def send_action_email(recipient: str, subject: str, body: str) -> None:
    settings = get_settings()
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    client = _connect_smtp()
    try:
        client.send_message(message)
        client.quit()
    except (OSError, smtplib.SMTPException) as error:
        client.close()
        raise EmailDeliveryError("Email delivery failed.") from error
