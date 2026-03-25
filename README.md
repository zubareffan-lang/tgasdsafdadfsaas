# TG Automation SaaS

Professional Telegram channel management and automation platform for SMM specialists, content managers, and business owners.

---

## Architecture

```
┌─────────────┐    ┌──────────────┐    ┌──────────────┐
│  Next.js    │───▶│  FastAPI     │───▶│  PostgreSQL  │
│  Frontend   │    │  Backend     │    │  + Redis     │
│  :3000      │    │  :8000       │    │              │
└─────────────┘    └──────┬───────┘    └──────────────┘
                          │
              ┌───────────┴───────────┐
              │                       │
     ┌────────▼───────┐    ┌──────────▼──────┐
     │ Celery Worker  │    │  Celery Beat    │
     │ (task runner)  │    │  (scheduler)    │
     └────────────────┘    └─────────────────┘
              │
     ┌────────▼───────────────────────┐
     │   Telethon (Telegram MTProto)  │
     │   Session pool + proxy support │
     └────────────────────────────────┘
```

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- OpenAI API key
- Telegram API credentials (api_id + api_hash) from https://my.telegram.org

### 1. Clone and configure

```bash
git clone <repo>
cd tg-saas

cp backend/.env.example backend/.env
# Edit backend/.env — set SECRET_KEY, OPENAI_API_KEY
```

### 2. Launch all services

```bash
docker compose up -d --build
```

Services started:
| Service        | URL                         |
|----------------|-----------------------------|
| Frontend       | http://localhost:3000       |
| Backend API    | http://localhost:8000       |
| API Docs       | http://localhost:8000/api/docs |
| Nginx proxy    | http://localhost:80         |

### 3. Create your account

Open http://localhost:3000/login → Register → Login

---

## Local Development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Start PostgreSQL & Redis locally, then:
cp .env.example .env             # fill in your values

# Run migrations (creates tables)
psql -U postgres -d tgsaas -f ../infra/schema.sql

# Start FastAPI
uvicorn main:app --reload --port 8000

# Start Celery worker (separate terminal)
celery -A app.workers.celery_app worker --loglevel=info

# Start Celery beat (separate terminal)
celery -A app.workers.celery_app beat --loglevel=info
```

### Frontend

```bash
cd frontend
npm install

# Create .env.local
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local

npm run dev     # → http://localhost:3000
```

---

## Obtaining a Telegram Session String

You need a **StringSession** to import an account. Use this helper script:

```python
# get_session.py  (run locally, NOT in Docker)
from telethon.sync import TelegramClient
from telethon.sessions import StringSession

api_id   = int(input("API ID: "))
api_hash = input("API Hash: ")
phone    = input("Phone (+7...): ")

with TelegramClient(StringSession(), api_id, api_hash) as client:
    client.start(phone=phone)
    print("\nYour session string:\n")
    print(client.session.save())
```

```bash
pip install telethon
python get_session.py
```

Copy the printed string into the **Import Session** dialog in the dashboard.

---

## Module Overview

### Account Manager
- Import Telethon StringSession or `.session` file
- Bind SOCKS5 / HTTP / MTProto proxies per account
- Live status: `active | inactive | banned | flood_wait`
- Automatic daily health checks via Celery Beat

### Channel Analyzer
- Search public channels by keyword
- Fetch stats: subscribers, avg views, post frequency, engagement rate
- AI scoring (0–100) via GPT-4o-mini
- Store channels for monitoring

### Content Interaction Engine
- Listen to new posts in monitored channels (Telethon event handlers)
- Generate AI comments per persona: **Expert / Friendly / Informative**
- Simulate typing indicator + random human delays (3–12 s)
- Auto-reactions (emoji pool, configurable)
- Delayed self-edit of sent comments
- Admin-reply detection → automatic task pause

### Post Scheduler
- Schedule posts to any channel at a specific datetime
- Optional auto-edit after N minutes
- Celery Beat dispatches posts every minute

### Safety built-ins
- Per-account daily caps (30 comments, 100 reactions by default)
- `FloodWaitError` handling with automatic backoff
- `flood_wait_until` persisted in DB — skips account until cooldown expires
- All actions only on accounts owned by the authenticated user

---

## API Reference

Interactive docs: **http://localhost:8000/api/docs**

Key endpoints:

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/auth/register` | Create account |
| POST | `/api/v1/auth/token` | Login → JWT |
| GET  | `/api/v1/accounts/` | List TG accounts |
| POST | `/api/v1/accounts/import-session` | Import StringSession |
| POST | `/api/v1/accounts/health-check` | Verify all sessions |
| GET  | `/api/v1/channels/` | List saved channels |
| POST | `/api/v1/channels/analyze` | Fetch + AI-score a channel |
| POST | `/api/v1/channels/search` | Search public channels |
| GET  | `/api/v1/automation/tasks` | List automation tasks |
| POST | `/api/v1/automation/tasks` | Create task |
| PATCH | `/api/v1/automation/tasks/{id}/status` | Pause / resume |
| GET  | `/api/v1/automation/logs` | Activity log |
| POST | `/api/v1/automation/scheduled-posts` | Schedule post |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | — | JWT signing key (required) |
| `DATABASE_URL` | — | Async PostgreSQL DSN |
| `REDIS_URL` | — | Redis connection |
| `OPENAI_API_KEY` | — | OpenAI key |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model for generation |
| `MIN_ACTION_DELAY` | `3.0` | Min seconds between TG actions |
| `MAX_ACTION_DELAY` | `12.0` | Max seconds between TG actions |
| `MAX_DAILY_COMMENTS` | `30` | Comment cap per account per day |
| `MAX_DAILY_REACTIONS` | `100` | Reaction cap per account per day |
| `SESSION_DIR` | `/app/sessions` | Path to `.session` files |

---

## Project Structure

```
tg-saas/
├── backend/
│   ├── main.py                      # FastAPI app factory
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── .env.example
│   └── app/
│       ├── core/config.py           # Settings (pydantic-settings)
│       ├── db/session.py            # Async SQLAlchemy engine
│       ├── models/__init__.py       # ORM models
│       ├── api/routes/__init__.py   # All API routers
│       ├── services/
│       │   ├── account_manager.py   # Session pool, health checks
│       │   ├── ai_content.py        # GPT-4o-mini integration
│       │   ├── channel_analyzer.py  # Channel stats + AI score
│       │   └── content_engine.py   # Monitor, comment, react
│       └── workers/
│           └── celery_app.py        # Celery tasks + beat schedule
├── frontend/
│   ├── package.json
│   ├── tailwind.config.js
│   └── src/
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── globals.css
│       │   ├── login/page.tsx
│       │   └── dashboard/
│       │       ├── page.tsx          # Overview + charts
│       │       ├── accounts/page.tsx # Account + proxy mgmt
│       │       ├── channels/page.tsx # Channel search + analysis
│       │       ├── automation/page.tsx # Task management
│       │       ├── scheduler/page.tsx  # Post scheduler
│       │       ├── logs/page.tsx       # Activity log
│       │       └── settings/page.tsx   # Config + API keys
│       ├── components/
│       │   ├── ui/index.tsx          # Shared components
│       │   └── dashboard/Layout.tsx  # Sidebar layout
│       ├── lib/api.ts                # Axios API client
│       └── store/index.ts            # Zustand state
├── infra/
│   ├── schema.sql                   # PostgreSQL schema
│   └── nginx/nginx.conf             # Reverse proxy
└── docker-compose.yml
```

---

## Legal & Compliance

This platform is designed for **legitimate use only**:

✅ Managing your own Telegram accounts  
✅ Analyzing public channels  
✅ Scheduling your own content  
✅ AI-assisted commenting as yourself  

❌ Spam or unsolicited mass messaging  
❌ Creating fake identities or bots  
❌ Bypassing Telegram bans or restrictions  
❌ Harvesting user data  

All rate limits are deliberately conservative to ensure natural behavior patterns. The platform respects Telegram's Terms of Service and MTProto protocol limits.

---

## License

MIT — use freely for commercial and personal projects.
