from datetime import datetime, timedelta
from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Base, engine, ensure_sqlite_columns, get_db_session
from app.matcher import load_subreddit_rules
from app.models import ManualReply, MonitoredItem
from app.scheduler import build_scheduler


app = FastAPI(title='Pharm Study Help Monitor')
templates = Jinja2Templates(directory='app/templates')
rules = load_subreddit_rules()
scheduler = build_scheduler()


@app.on_event('startup')
async def startup() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await ensure_sqlite_columns()
    scheduler.start()


@app.on_event('shutdown')
async def shutdown() -> None:
    scheduler.shutdown(wait=False)


@app.get('/healthz')
async def healthz() -> dict[str, str]:
    return {'status': 'ok'}


@app.get('/admin/opportunities', response_class=HTMLResponse)
async def list_opportunities(request: Request, db: AsyncSession = Depends(get_db_session)) -> HTMLResponse:
    since = datetime.utcnow() - timedelta(hours=24)
    stmt = (
        select(MonitoredItem)
        .where(MonitoredItem.captured_at >= since)
        .where(MonitoredItem.relevance_score >= 7)
        .where(MonitoredItem.review_status != 'ignored')
        .order_by(desc(MonitoredItem.relevance_score), desc(MonitoredItem.created_utc))
        .limit(100)
    )
    items = (await db.execute(stmt)).scalars().all()

    count_stmt = (
        select(ManualReply.subreddit, func.count(ManualReply.id))
        .where(ManualReply.replied_at >= since)
        .group_by(ManualReply.subreddit)
    )
    counts = dict((await db.execute(count_stmt)).all())

    return templates.TemplateResponse(
        'opportunities.html',
        {
            'request': request,
            'items': items,
            'rules': rules,
            'reply_counts': counts,
        },
    )


@app.post('/admin/opportunities/{item_id}/status')
async def update_opportunity_status(
    item_id: int,
    status: str = Form(...),
    db: AsyncSession = Depends(get_db_session),
) -> RedirectResponse:
    allowed_statuses = {'queued', 'review', 'approved', 'sent', 'dismissed'}
    if status in allowed_statuses:
        item = await db.get(MonitoredItem, item_id)
        if item:
            item.review_status = status
            await db.commit()
    return RedirectResponse('/admin/opportunities', status_code=303)


@app.post('/admin/replies/log')
async def log_reply(subreddit: str = Form(...), source_id: str = Form(...), db: AsyncSession = Depends(get_db_session)) -> RedirectResponse:
    db.add(ManualReply(subreddit=subreddit, source_id=source_id))
    item_stmt = select(MonitoredItem).where(MonitoredItem.source_id == source_id)
    item = (await db.execute(item_stmt)).scalar_one_or_none()
    if item:
        item.review_status = 'sent'
    await db.commit()
    return RedirectResponse('/admin/opportunities', status_code=303)
