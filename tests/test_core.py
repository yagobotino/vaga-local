import tempfile
import unittest
from pathlib import Path
from vaga_local.core import Store, canonical_url, matches, DEFAULT_PROFILE

class CoreTests(unittest.TestCase):
    def test_links(self):
        self.assertEqual(canonical_url('https://example.org/job?id=7&utm_source=test'),
                         'https://example.org/job?id=7')
        with self.assertRaises(ValueError):
            canonical_url('file:///etc/passwd')

    def test_profile(self):
        profile = {**DEFAULT_PROFILE, 'required': ['gestao'], 'excluded': ['presencial']}
        self.assertTrue(matches({'title':'Gestão de projetos','description':''}, profile))
        self.assertFalse(matches({'title':'Gestão presencial','description':''}, profile))

    def test_reimport_preserves_stage(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / 'jobs.db')
            job = {'url':'https://example.org/7', 'title':'Dev',
                   'company':'Example', 'description':'Synthetic fixture'}
            self.assertTrue(store.add(job))
            store.move(job['url'], 'Entrevistas')
            self.assertFalse(store.add(job))
            self.assertEqual(len(store.rows()), 1)
            self.assertEqual(store.rows()[0]['stage'], 'Entrevistas')
            store.db.close()
