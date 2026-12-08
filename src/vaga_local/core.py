import json
import os
import sqlite3
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

STAGES = ("Encontradas", "Avaliar", "Candidatar", "Candidatadas", "Entrevistas", "Finalizadas")
DEFAULT_PROFILE = {
    "query": "desenvolvedor python", "location": "Brazil", "remote": True,
    "required": [], "excluded": [], "results": 20,
}


def data_dir():
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share"))
    folder = base / "VagaLocal"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def normalize(value):
    return "".join(c for c in unicodedata.normalize("NFKD", value.casefold())
                   if not unicodedata.combining(c))


def canonical_url(value):
    parts = urlsplit(value.strip())
    if parts.scheme not in ("https", "http") or not parts.hostname:
        raise ValueError("Link da vaga precisa ser HTTP ou HTTPS")
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in ("trk", "trackingid")]
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/"),
                       urlencode(sorted(query)), ""))


def matches(job, profile):
    haystack = normalize(job.get("title", "") + " " + job.get("description", ""))
    return (all(normalize(term) in haystack for term in profile["required"])
            and not any(normalize(term) in haystack for term in profile["excluded"]))


def load_profile(path):
    if not path.exists():
        return dict(DEFAULT_PROFILE)
    return {**DEFAULT_PROFILE, **json.loads(path.read_text(encoding="utf-8"))}


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            url TEXT PRIMARY KEY, title TEXT NOT NULL, company TEXT NOT NULL,
            description TEXT NOT NULL, stage TEXT NOT NULL,
            discovered TEXT DEFAULT CURRENT_TIMESTAMP,
            seen TEXT DEFAULT CURRENT_TIMESTAMP)""")
        # Additive migration: preserve every existing card and its stage.
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(jobs)")}
        if "notes" not in columns:
            self.db.execute("ALTER TABLE jobs ADD COLUMN notes TEXT NOT NULL DEFAULT ''")
        self.db.commit()

    def add(self, job):
        url = canonical_url(job["url"])
        exists = self.db.execute("SELECT 1 FROM jobs WHERE url=?", (url,)).fetchone()
        with self.db:
            self.db.execute("""INSERT INTO jobs(url,title,company,description,stage)
                VALUES(?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET
                title=excluded.title,company=excluded.company,
                description=excluded.description,seen=CURRENT_TIMESTAMP""",
                (url, job["title"], job["company"], job["description"], STAGES[0]))
        return not exists

    def rows(self):
        return self.db.execute("SELECT * FROM jobs ORDER BY discovered DESC, title").fetchall()

    def move(self, url, stage):
        if stage not in STAGES:
            raise ValueError("Coluna inválida")
        with self.db:
            self.db.execute("UPDATE jobs SET stage=? WHERE url=?", (stage, url))

    def save_notes(self, url, notes):
        with self.db:
            self.db.execute("UPDATE jobs SET notes=? WHERE url=?", (notes, url))

    def export_json(self, path):
        # Export cards only, never the search profile or credentials.
        document = {"format": "vaga-local", "version": 1,
                    "jobs": [dict(row) for row in self.rows()]}
        Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=2),
                              encoding="utf-8")
