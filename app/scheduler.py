from datetime import datetime, timedelta
import json
import logging
import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal
from app.digest import build_digest_rows, send_digest_email, subreddit_cooldown_map
from app.matcher import build_reply_draft, heuristic_stage2_score, load_drug_list, stage1_match
from app.models import MonitoredItem
from app.reddit_client import RedditCollector


settings = get_settings()
logger = logging.getLogger(__name__)


async def run_poll() -> None:
    drugs = load_drug_list()

    if not all([settings.reddit_client_id, settings.reddit_client_secret, settings.reddit_user_agent]):
        logger.warning('Skipping Reddit poll because Reddit API credentials are not configured.')
        return

    collector = RedditCollector()
    try:
        items = await collector.fetch_recent()
    except Exception as exc:
        logger.warning('Skipping Reddit poll after Reddit API error: %s', exc)
        return
    finally:
        await collector.close()

    async with SessionLocal() as session:
        since = datetime.utcnow() - timedelta(hours=24)
        for item in items:
            exists_stmt = select(MonitoredItem.id).where(MonitoredItem.source_id == item['source_id'])
            exists = (await session.execute(exists_stmt)).scalar_one_or_none()
            if exists:
                continue

            stage1 = stage1_match(item['title'], item['body'], drugs)
            relevance = 0.0
            angle = ''
            reason = 'No Stage 1 match.'
            slug = None
            reply_draft = ''
            safety_flags = stage1.safety_flags or []
            review_status = 'ignored'

            if stage1.matched and item['created_utc'] >= since:
                relevance, angle, reason = heuristic_stage2_score(
                    stage1_reasons=stage1.reasons,
                    body=f"{item['title']}\n\n{item['body']}",
                )
                draft = build_reply_draft(
                    title=item['title'],
                    body=item['body'],
                    subreddit=item['subreddit'],
                    suggested_angle=angle,
                    safety_flags=safety_flags,
                )
                reply_draft = draft.text
                safety_flags = list({*safety_flags, *draft.safety_flags})
                review_status = 'queued' if relevance >= 7 and not safety_flags else 'review'

            db_item = MonitoredItem(
                source='reddit',
                subreddit=item['subreddit'],
                item_type=item['item_type'],
                source_id=item['source_id'],
                title=item['title'][:512],
                body=item['body'],
                permalink=item['permalink'],
                author=item['author'],
                created_utc=item['created_utc'],
                stage1_match=stage1.matched,
                relevance_score=relevance,
                suggested_slug=slug,
                suggested_angle=angle,
                reasoning=reason,
                reply_draft=reply_draft,
                safety_flags=json.dumps(safety_flags),
                review_status=review_status,
            )
            session.add(db_item)

        await session.commit()


async def send_daily_digest() -> None:
    async with SessionLocal() as session:
        rows = await build_digest_rows(session)
        cooldowns = await subreddit_cooldown_map(session)
        send_digest_email(rows, cooldowns)


def build_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=pytz.utc)
    scheduler.add_job(run_poll, 'interval', minutes=settings.poll_interval_minutes)

    ct = pytz.timezone('US/Central')
    scheduler.add_job(
        send_daily_digest,
        'cron',
        hour=settings.digest_hour_ct,
        minute=settings.digest_minute_ct,
        timezone=ct,
    )
    return scheduler
