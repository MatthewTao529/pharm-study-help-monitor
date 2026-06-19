from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_env: str = 'dev'
    database_url: str = 'sqlite+aiosqlite:///./pharm_study_monitor.db'

    reddit_client_id: str = ''
    reddit_client_secret: str = ''
    reddit_user_agent: str = 'pharm-study-help-monitor/0.1'

    manual_reply_limit_per_subreddit_24h: int = 3
    poll_interval_minutes: int = 20
    digest_hour_ct: int = 18
    digest_minute_ct: int = 0

    smtp_host: str = ''
    smtp_port: int = 587
    smtp_username: str = ''
    smtp_password: str = ''
    email_from: str = ''
    email_to: str = ''


@lru_cache
def get_settings() -> Settings:
    return Settings()
