from datetime import datetime
from sqlalchemy import DateTime, Integer, String, Text, Float, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class MonitoredItem(Base):
    __tablename__ = 'monitored_items'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(32), default='reddit')
    subreddit: Mapped[str] = mapped_column(String(64), index=True)
    item_type: Mapped[str] = mapped_column(String(16))  # post/comment
    source_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(512), default='')
    body: Mapped[str] = mapped_column(Text, default='')
    permalink: Mapped[str] = mapped_column(String(1024))
    author: Mapped[str] = mapped_column(String(128), default='[deleted]')
    created_utc: Mapped[datetime] = mapped_column(DateTime)
    captured_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    stage1_match: Mapped[bool] = mapped_column(Boolean, default=False)
    relevance_score: Mapped[float] = mapped_column(Float, default=0)
    suggested_slug: Mapped[str | None] = mapped_column(String(256), nullable=True)
    suggested_angle: Mapped[str] = mapped_column(Text, default='')
    reasoning: Mapped[str] = mapped_column(Text, default='')
    reply_draft: Mapped[str] = mapped_column(Text, default='')
    safety_flags: Mapped[str] = mapped_column(Text, default='')
    review_status: Mapped[str] = mapped_column(String(32), default='queued', index=True)


class ManualReply(Base):
    __tablename__ = 'manual_replies'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subreddit: Mapped[str] = mapped_column(String(64), index=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    replied_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
