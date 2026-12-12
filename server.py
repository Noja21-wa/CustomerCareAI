import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from rag import ask, confidence

BASE = Path(__file__).parent
DB_PATH = BASE / "tickets.db"
app = FastAPI(title="CustomerCare AI")

# ---------- données historiques (pour le tableau de bord) ----------
df = pd.read_csv(BASE / "data" / "complaints_clean.csv")
df["year"] = pd.to_datetime(df["Date received"]).dt.year


def top(serie, n):
    return [{"label": str(k), "count": int(v)} for k, v in serie.value_counts().head(n).items()]


# ---------- base des réclamations reçues ----------
def db():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with db() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS tickets(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT, text TEXT, status TEXT,
                created TEXT, analysis TEXT, reply TEXT, replied TEXT)"""
        )


init_db()


def ref(i):
    return f"CC-{1000 + i}"


def parse_ref(s):
    m = re.search(r"(\d+)", s or "")
    if not m:
        return None
    n = int(m.group(1)) - 1000
    return n if n > 0 else None


def split_report(text):
    parts = re.split(r"\*{0,2}\s*(\d)\.\s+[^\n*]*\*{0,2}\n", text)[1:]
    sec = {parts[i]: parts[i + 1].strip() for i in range(0, len(parts) - 1, 2)}
    return {
        "summary": sec.get("1", ""),
        "steps": sec.get("3", ""),
        "draft": re.sub(r"\*\*", "", sec.get("4", "")).strip(),
        "raw": text if not sec else "",
    }


def row_out(r, full=False):
    out = {
        "id": r["id"], "ref": ref(r["id"]), "name": r["name"] or "Client",
        "text": r["text"], "status": r["status"], "created": r["created"],
        "replied": r["replied"],
    }
    if full:
        out["analysis"] = json.loads(r["analysis"]) if r["analysis"] else None
        out["reply"] = r["reply"]
    return out


class NewTicket(BaseModel):
    name: str = ""
    text: str


class Reply(BaseModel):
    reply: str


# ---------- pages ----------
@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")


# ---------- espace client ----------
@app.post("/api/tickets")
def create_ticket(t: NewTicket):
    text = t.text.strip()
    if len(text) < 15:
        raise HTTPException(400, "Décris ton problème en une ou deux phrases au moins.")
    with db() as c:
        cur = c.execute(
            "INSERT INTO tickets(name,text,status,created) VALUES(?,?,?,?)",
            (t.name.strip()[:60], text, "new", datetime.now().isoformat(timespec="seconds")),
        )
        return {"ref": ref(cur.lastrowid)}


@app.get("/api/track/{code}")
def track(code: str):
    i = parse_ref(code)
    with db() as c:
        r = c.execute("SELECT * FROM tickets WHERE id=?", (i,)).fetchone() if i else None
    if not r:
        raise HTTPException(404, "Aucune réclamation avec ce numéro. Vérifie qu'il ressemble à CC-1001.")
    return {
        "ref": ref(r["id"]), "created": r["created"], "text": r["text"],
        "status": "replied" if r["status"] == "replied" else "processing",
        "reply": r["reply"] if r["status"] == "replied" else None,
        "replied": r["replied"],
    }


# ---------- espace agent ----------
@app.get("/api/agent/tickets")
def list_tickets():
    with db() as c:
        rows = c.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()
    return [row_out(r) for r in rows]


@app.get("/api/agent/tickets/{tid}")
def get_ticket(tid: int):
    with db() as c:
        r = c.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
    if not r:
        raise HTTPException(404, "Réclamation introuvable.")
    return row_out(r, full=True)


@app.post("/api/agent/tickets/{tid}/analyze")
def analyze(tid: int):
    with db() as c:
        r = c.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
    if not r:
        raise HTTPException(404, "Réclamation introuvable.")
    try:
        cases, report = ask(r["text"])
    except Exception as e:
        raise HTTPException(503, "Gemini ne répond pas (quota ou connexion). Réessaie dans quelques minutes. " + str(e)[:120])
    analysis = {
        **split_report(report),
        "confidence": confidence(cases),
        "cases": [
            {
                "id": x["meta"]["complaint_id"], "product": x["meta"]["product"],
                "issue": x["meta"]["issue"], "company": x["meta"]["company"],
                "response": x["meta"]["response"], "date": x["meta"]["date"],
                "similarity": x["similarite"], "text": x["text"][:700],
            }
            for x in cases
        ],
    }
    new_status = "replied" if r["status"] == "replied" else "analyzed"
    with db() as c:
        c.execute("UPDATE tickets SET analysis=?, status=? WHERE id=?", (json.dumps(analysis), new_status, tid))
    return analysis


@app.post("/api/agent/tickets/{tid}/send")
def send_reply(tid: int, body: Reply):
    text = body.reply.strip()
    if len(text) < 10:
        raise HTTPException(400, "La réponse est vide ou trop courte.")
    with db() as c:
        r = c.execute("SELECT id FROM tickets WHERE id=?", (tid,)).fetchone()
        if not r:
            raise HTTPException(404, "Réclamation introuvable.")
        c.execute(
            "UPDATE tickets SET reply=?, status='replied', replied=? WHERE id=?",
            (text, datetime.now().isoformat(timespec="seconds"), tid),
        )
    return {"ok": True}


# ---------- espace qualité ----------
@app.get("/api/stats")
def stats():
    years = df["year"].value_counts().sort_index()
    with db() as c:
        live = {k: v for k, v in c.execute("SELECT status, COUNT(*) FROM tickets GROUP BY status").fetchall()}
    return {
        "total": int(len(df)),
        "products": top(df["Product"], 7),
        "issues": top(df["Issue"], 8),
        "responses": top(df["Company response to consumer"], 6),
        "years": [{"label": str(k), "count": int(v)} for k, v in years.items()],
        "companies": int(df["Company"].nunique()),
        "live": {"new": live.get("new", 0), "analyzed": live.get("analyzed", 0), "replied": live.get("replied", 0)},
    }
