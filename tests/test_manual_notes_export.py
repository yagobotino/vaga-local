"""Prepared tests for this batch; run explicitly during functional validation."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from vaga_local.core import Store


class ManualNotesExportTests(unittest.TestCase):
    def test_notes_survive_reimport_and_export(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "jobs.db")
            job = dict(url="https://example.org/jobs/7", title="Synthetic Dev",
                       company="Synthetic Co", description="Synthetic listing")
            store.add(job)
            store.move(job["url"], "Avaliar")
            store.save_notes(job["url"], "Synthetic note — ç")
            self.assertFalse(store.add(job))
            export = Path(folder) / "export.json"
            store.export_json(export)
            payload = json.loads(export.read_text(encoding="utf-8"))
            self.assertEqual(payload["format"], "vaga-local")
            self.assertEqual(len(payload["jobs"]), 1)
            self.assertEqual(payload["jobs"][0]["notes"], "Synthetic note — ç")
            self.assertEqual(payload["jobs"][0]["stage"], "Avaliar")
            store.db.close()

    def test_old_database_migrates_without_data_loss(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "old.db"
            db = sqlite3.connect(path)
            db.execute("CREATE TABLE jobs(url TEXT PRIMARY KEY, title TEXT, company TEXT, "
                       "description TEXT, stage TEXT, discovered TEXT, seen TEXT)")
            db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?)", (
                "https://example.org/7", "Synthetic", "Synthetic", "", "Entrevistas", "", ""))
            db.commit()
            db.close()
            store = Store(path)
            self.assertEqual(store.rows()[0]["stage"], "Entrevistas")
            self.assertEqual(store.rows()[0]["notes"], "")
            store.db.close()
