import json, logging, os
import httpx
from dotenv import load_dotenv
from datetime import date
from flask import Flask, render_template, request, redirect, session, abort, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import ai, pdf

load_dotenv()

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ["SECRET_KEY"],
    SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL") or "sqlite:///study_supabase.db",
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("HTTPS") == "1", MAX_CONTENT_LENGTH=64 * 1024)
db = SQLAlchemy(app)
CSRFProtect(app)
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), nullable=False, index=True)
    topic = db.Column(db.String(150), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    created = db.Column(db.Date, default=date.today)
    content = db.Column(db.Text, nullable=False)

def supabase(path, email, password):
    return httpx.post(os.environ["SUPABASE_URL"] + "/auth/v1/" + path,
                      headers={"apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"]},
                      json={"email": email, "password": password}, timeout=15)

with app.app_context():
    db.create_all()

def uid():
    return session.get("uid") or abort(401)

def own(note_id):
    return Note.query.filter_by(id=note_id, user_id=uid()).first_or_404()

@app.errorhandler(401)
def login_needed(e):
    return redirect("/login")

@app.route("/<any(login, register):mode>", methods=["GET", "POST"])
@limiter.limit("10/minute", methods=["POST"])
def auth(mode):
    if request.method == "POST":
        email = request.form["email"].strip().lower()[:254]
        pw = request.form["password"]
        if mode == "register" and len(pw) < 10:
            flash("Use a password of 10 or more characters.")
            return redirect("/register")
        try:
            r = supabase("signup" if mode == "register" else "token?grant_type=password", email, pw)
            data = r.json()
        except (httpx.HTTPError, ValueError):
            flash("The login service could not be reached. Try again.")
            return redirect("/" + mode)
        if r.is_error:
            flash(data.get("msg") or data.get("error_description") or "Login failed.")
            return redirect("/" + mode)
        if not data.get("access_token"):
            flash("Check your email to confirm your account, then log in.")
            return redirect("/login")
        session.clear()
        session["uid"] = data["user"]["id"]
        return redirect("/")
    return render_template("page.html", mode=mode)

@app.post("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.get("/")
def home():
    notes = Note.query.filter_by(user_id=uid()).order_by(Note.id.desc()).all()
    return render_template("page.html", mode="home", notes=notes)

@app.post("/generate")
@limiter.limit("5/minute")
def generate():
    user_id = uid()
    f = request.form
    topic, subject = f["topic"].strip()[:150], f["subject"].strip()[:100]
    if not topic or not subject or f["level"] not in ("beginner", "intermediate", "advanced") or f["length"] not in ai.SIZES:
        abort(400)
    try:
        sections = ai.generate(topic, subject, f["level"], f["length"])
        pdf.build(topic, subject, date.today(), sections)  # reject unusable content before saving
    except Exception:
        logging.exception("generation failed")
        flash("Notes could not be generated. Try again or choose a shorter length.")
        return redirect("/")
    note = Note(user_id=user_id, topic=topic, subject=subject, content=json.dumps(sections))
    db.session.add(note)
    db.session.commit()
    return redirect(f"/notes/{note.id}")

@app.get("/notes/<int:i>")
def view(i):
    n = own(i)
    return render_template("page.html", mode="note", note=n, sections=json.loads(n.content))

@app.get("/notes/<int:i>/pdf")
def download(i):
    n = own(i)
    return send_file(pdf.build(n.topic, n.subject, n.created, json.loads(n.content)),
                     mimetype="application/pdf", as_attachment=True, download_name=f"notes-{n.id}.pdf")
