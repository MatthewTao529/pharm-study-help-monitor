# Pharm Study Help Monitor

A small personal tool for finding Reddit threads where someone is asking a pharmacology study question.

I made it for med school / Step 1 pharm topics like:

- drug mechanisms
- side effects as study facts
- autonomics
- antimicrobials
- psych meds
- drug class comparisons
- mnemonics
- Anki or study strategy
- "what drug is this?" style questions

The app only collects public Reddit posts and comments through the official Reddit API. It does not post comments, send messages, or reply for you.

## How It Works

- Checks selected med school / Step 1 subreddits every 20 minutes.
- Looks for threads that mention pharmacology plus studying, memorizing, resources, or exam prep.
- Skips or flags threads that look like personal medical advice, dosing questions, interactions, emergencies, or side effects from someone's own medication.
- Shows possible threads at `/admin/opportunities`.
- Gives you a rough reply draft that you can edit or ignore.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add your Reddit API credentials to `.env`:

```bash
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=
REDDIT_USER_AGENT=pharm-study-help-monitor/0.1 by your_reddit_username
```

Run it:

```bash
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/admin/opportunities
```

## Notes

This is meant for finding study questions, not giving medical advice. Read the full thread before replying and follow each subreddit's rules.
