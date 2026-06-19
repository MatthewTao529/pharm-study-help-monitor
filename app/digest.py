from datetime import datetime, timedelta
from email.message import EmailMessage
import smtplib

from sqlalchemy import Select, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import ManualReply, MonitoredItem


settings = get_settings()


async def build_digest_rows(session: AsyncSession) -> list[MonitoredItem]:
    since = datetime.utcnow() - timedelta(hours=24)
    stmt: Select[tuple[MonitoredItem]] = (
        select(MonitoredItem)
        .where(MonitoredItem.captured_at >= since)
        .where(MonitoredItem.relevance_score >= 7)
        .order_by(desc(MonitoredItem.relevance_score), desc(MonitoredItem.created_utc))
        .limit(8)
    )
    rows = (await session.execute(stmt)).scalars().all()
    return list(rows)


async def subreddit_cooldown_map(session: AsyncSession) -> dict[str, bool]:
    since = datetime.utcnow() - timedelta(hours=24)
    stmt = (
        select(ManualReply.subreddit, func.count(ManualReply.id))
        .where(ManualReply.replied_at >= since)
        .group_by(ManualReply.subreddit)
    )
    counts = (await session.execute(stmt)).all()
    return {subreddit: count >= settings.manual_reply_limit_per_subreddit_24h for subreddit, count in counts}


def send_digest_email(rows: list[MonitoredItem], cooldowns: dict[str, bool]) -> None:
    if not all([settings.smtp_host, settings.smtp_username, settings.smtp_password, settings.email_to, settings.email_from]):
        return

    lines: list[str] = ['Top opportunities (last 24h):\n']
    for idx, row in enumerate(rows, start=1):
        cooldown = 'review pace before replying again' if cooldowns.get(row.subreddit, False) else 'ok'
        lines.append(
            f"{idx}. [{row.subreddit}] score={row.relevance_score:.1f} ({cooldown})\n"
            f"{row.title}\n{row.permalink}\nAngle: {row.suggested_angle}\nReason: {row.reasoning}\n"
        )

    msg = EmailMessage()
    msg['Subject'] = 'Pharm study Reddit opportunities digest'
    msg['From'] = settings.email_from
    msg['To'] = settings.email_to
    msg.set_content('\n'.join(lines) if lines else 'No opportunities met threshold today.')

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        server.starttls()
        server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(msg)
