# Authentic Reach — Flask Backend

REST API for the Authentic Reach frontend (social media organic vs paid analytics).

## Frontend → Backend integration map

| Frontend call | Method | Path | Auth | Body / query |
|---------------|--------|------|------|----------------|
| `API.register` | POST | `/api/auth/register` | No | `{ full_name, email, password }` |
| `API.login` | POST | `/api/auth/login` | No | `{ email, password }` → `{ token, user }` |
| `API.logout` | POST | `/api/auth/logout` | Bearer | — |
| `API.getDashboardSummary` | GET | `/api/dashboard/summary` | Bearer | `?attribution=all\|organic\|paid` |
| `API.getAnalytics` | GET | `/api/analytics` | Bearer | filters optional |
| `API.getSocialData` | GET | `/api/social-data` | Bearer | filters optional |
| `API.createSocialData` | POST | `/api/social-data` | Bearer | post metrics JSON |
| `API.importCsv` | POST | `/api/social-data/import-csv` | Bearer | `{ records: [...] }` |
| `API.getReports` | GET | `/api/reports` | Bearer | filters optional |
| `API.getProfile` | GET | `/api/profile` | Bearer | — |
| `API.updateProfile` | PUT | `/api/profile` | Bearer | `{ full_name, email, notify_email? }` |

Headers: `Authorization: Bearer <token>`, `Content-Type: application/json`.

Errors return JSON: `{ "error": "...", "message": "..." }` (frontend reads `message`).

## Architecture

```
backend/
├── app/
│   ├── __init__.py          # App factory
│   ├── config.py
│   ├── db.py                # SQLAlchemy models
│   ├── extensions.py        # CORS, Supabase clients
│   ├── auth/routes.py
│   ├── dashboard/routes.py
│   ├── social_data/routes.py
│   ├── analytics/routes.py
│   ├── reports/routes.py
│   ├── profile/routes.py
│   ├── services/
│   │   ├── analytics_service.py
│   │   └── csv_service.py
│   └── utils/
│       ├── auth_utils.py
│       └── validators.py
├── migrations/001_schema.sql
├── tests/test_api.py
├── run.py
├── requirements.txt
└── .env.example
```

## Auth modes

1. **Local (default for development)**  
   `USE_SQLITE=1`, no Supabase keys. Passwords hashed with Werkzeug; JWT issued by Flask.

2. **Supabase Auth + Postgres**  
   Set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and preferably `DATABASE_URL` for SQLAlchemy.  
   Run `migrations/001_schema.sql` in the Supabase SQL editor (RLS + profile trigger).

Never put the service role key in frontend code.

## Quick start (local SQLite)

```bash
cd authentic-reach-backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# SECRET_KEY=... optional for local

python run.py
# → http://127.0.0.1:5000
curl http://127.0.0.1:5000/api/health
```

Point the frontend at this API (`js/config.js` or `localStorage ar_api_base`).

## Metric formulas (aligned with frontend)

- **Total Engagement** = likes + comments + shares  
- **Engagement Rate** = engagement / reach × 100  
- **Cost Per Click** = ad_spend / clicks  
- **Conversion Rate** = conversions / clicks × 100  

Division by zero → `null` (frontend shows N/A).

## Security

- Bearer tokens required on all data routes  
- User-scoped queries (`user_id = current user`)  
- Password hashing (local mode); Supabase Auth for production  
- CORS allow-list via `CORS_ORIGINS`  
- Input validation (platforms, non-negative metrics, Paid ad_spend)  
- No secrets committed; use `.env`

## Tests

```bash
pytest -q
```

## Deploy (Render)

1. Web Service, root = backend folder  
2. Build: `pip install -r requirements.txt`  
3. Start: `gunicorn -b 0.0.0.0:$PORT "app:create_app()"`  
4. Set env vars (Supabase + `SECRET_KEY` + `CORS_ORIGINS` including Vercel URL)  
5. Run SQL migration in Supabase  

## Connect frontend

```js
// authentic-reach/js/config.js
API_BASE_URL: 'https://your-service.onrender.com'
// or local:
API_BASE_URL: 'http://127.0.0.1:5000'
```

After a real login, dashboard uses API data (`is_demo: false`) instead of demo fallbacks.
