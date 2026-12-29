import os
os.environ.update(SECRET_KEY="test", DATABASE_URL="sqlite://",
                  SUPABASE_URL="https://example.supabase.co", SUPABASE_PUBLISHABLE_KEY="test")
import app as m

def test_flow(monkeypatch):
    m.app.config["WTF_CSRF_ENABLED"] = False
    monkeypatch.setattr(m.ai, "generate", lambda *a: [{"heading": "Definition", "paragraphs": ["<b>x"], "bullets": ["y"], "table": [["a", "b"], ["1"]]}])
    class Reply:
        is_error = False
        def __init__(self, email): self.email = email
        def json(self): return {"access_token": "t", "user": {"id": self.email}}
    monkeypatch.setattr(m, "supabase", lambda path, email, pw: Reply(email))
    c = m.app.test_client()
    assert c.get("/").status_code == 302
    c.post("/register", data={"email": "a@b.com", "password": "long-password"})
    r = c.post("/generate", data={"topic": "OS", "subject": "CS", "level": "beginner", "length": "short"})
    assert c.get(r.location).status_code == 200
    assert c.get(r.location + "/pdf").data.startswith(b"%PDF")
    other = m.app.test_client()
    other.post("/register", data={"email": "c@d.com", "password": "long-password"})
    assert other.get(r.location).status_code == 404
