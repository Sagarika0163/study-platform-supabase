# Study notes: stage 1 with Supabase login
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

Open `.env` and fill in ANTHROPIC_API_KEY and SECRET_KEY (make one with
`python -c "import secrets;print(secrets.token_hex(32))"`), then:

    flask run        # http://127.0.0.1:5000
    pytest

Login uses Supabase Auth (Authentication > Sign In / Providers > Email must be on).
If email confirmation is on, click the emailed link, then log in.

Optional Supabase database: set DATABASE_URL, `pip install psycopg2-binary`, start the app once,
then run in the SQL Editor: `alter table public.note enable row level security;`
If an earlier version already made tables there, drop `note` and `user` first (this deletes their data).

Production: `gunicorn app:app` behind HTTPS with HTTPS=1.
