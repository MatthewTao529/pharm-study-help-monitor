from datetime import datetime, timezone
from typing import Any

import asyncpraw

from app.config import get_settings


settings = get_settings()
SUBREDDITS = ['medicalschool', 'step1', 'premed', 'medicalschoolanki', 'USMLE', 'medschool']


class RedditCollector:
    def __init__(self) -> None:
        self.reddit = asyncpraw.Reddit(
            client_id=settings.reddit_client_id,
            client_secret=settings.reddit_client_secret,
            user_agent=settings.reddit_user_agent,
        )

    async def close(self) -> None:
        await self.reddit.close()

    async def fetch_recent(self, per_subreddit_limit: int = 30) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []

        for sub_name in SUBREDDITS:
            subreddit = await self.reddit.subreddit(sub_name)
            async for submission in subreddit.new(limit=per_subreddit_limit):
                items.append(
                    {
                        'source_id': submission.id,
                        'item_type': 'post',
                        'subreddit': sub_name.lower(),
                        'title': submission.title,
                        'body': submission.selftext or '',
                        'permalink': f'https://reddit.com{submission.permalink}',
                        'author': str(submission.author) if submission.author else '[deleted]',
                        'created_utc': datetime.fromtimestamp(submission.created_utc, tz=timezone.utc).replace(tzinfo=None),
                    }
                )

            async for comment in subreddit.comments(limit=per_subreddit_limit):
                items.append(
                    {
                        'source_id': comment.id,
                        'item_type': 'comment',
                        'subreddit': sub_name.lower(),
                        'title': f'Comment in r/{sub_name}',
                        'body': comment.body or '',
                        'permalink': f'https://reddit.com{comment.permalink}',
                        'author': str(comment.author) if comment.author else '[deleted]',
                        'created_utc': datetime.fromtimestamp(comment.created_utc, tz=timezone.utc).replace(tzinfo=None),
                    }
                )

        return items
