import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import app
import collection
import market
import trends

FEED = b'''<rss xmlns:ht="https://example.com/trends"><channel>
<item><title>Garrafa termica</title><pubDate>Wed, 16 Dec 2026 20:00:00 +0000</pubDate><ht:approx_traffic>500+</ht:approx_traffic></item>
<item><title>Time A x Time B</title><pubDate>Wed, 16 Dec 2026 21:00:00 +0000</pubDate></item>
</channel></rss>'''


class CollectionTests(unittest.TestCase):
    def test_classification_handles_accents_and_event_context(self):
        self.assertEqual(trends.classify('Garrafa térmica')[0:2], ('candidato', 'cozinha'))
        self.assertEqual(trends.classify('Novela com celular ao vivo')[0], 'geral')
        self.assertEqual(trends.classify('atriz famosa')[0], 'indefinida')

    def test_incremental_run_cache_and_error_preserve_history(self):
        with closing(app.connect(':memory:')) as db:
            market.init(db)
            with patch('trends.fetch', return_value=FEED) as fetch:
                self.assertEqual(collection.refresh(db), {'status': 'ok', 'total': 2, 'new_terms': 2, 'candidates': 1})
                self.assertEqual(collection.refresh(db), {'status': 'cached'})
                fetch.assert_called_once()
            with db:
                db.execute("UPDATE collection_runs SET finished='2000-01-01'")
            with patch('trends.fetch', return_value=FEED.replace(b'500+', b'1000+')):
                self.assertEqual(collection.refresh(db)['new_terms'], 0)
            with db:
                db.execute("UPDATE collection_runs SET finished='2000-01-01'")
            with patch('trends.fetch', side_effect=URLError('no connection')):
                self.assertEqual(collection.refresh(db)['status'], 'error')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM trends').fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT traffic FROM trend_sightings WHERE title='Garrafa termica' ORDER BY run_id").fetchall(), [('500+',), ('1000+',)])
            self.assertEqual(db.execute('SELECT status FROM collection_runs ORDER BY id').fetchall(), [('ok',), ('ok',), ('error',)])

    def test_migration_preserves_revision_and_old_trend(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'legacy.sqlite'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE revisions(id INTEGER PRIMARY KEY, at TEXT, payload TEXT)')
                db.execute("INSERT INTO revisions VALUES(5,'2026-12-16','[]')")
                db.execute('CREATE TABLE trends(title TEXT,published TEXT,traffic TEXT,seen TEXT,PRIMARY KEY(title,published))')
                db.execute("INSERT INTO trends VALUES('termo','2026-12-16','500+','2026-12-16')")
            app.initialize(path)
            app.initialize(path)
            with closing(app.connect(path)) as db:
                self.assertEqual(app.snapshot(db), (5, '[]'))
                self.assertEqual(db.execute('SELECT traffic FROM trends').fetchone(), ('500+',))
                self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(), ('ok',))


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        path = Path(self.folder.name) / 'test.sqlite'
        app.initialize(path)
        self.server = app.RadarServer((app.HOST, 0), path)
        self.addCleanup(self.server.server_close)
        thread = Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(self.server.shutdown)

    def request(self, path='/', data=None, headers=None):
        request = Request(self.server.url + path, data=data, headers=headers or {})
        with urlopen(request, timeout=5) as response:
            return response.read().decode()

    def test_panel_save_and_stale_revision(self):
        page = self.request()
        self.assertIn('Atualizar inteligência de mercado', page)
        self.assertIn('"products": []', page)
        entry = json.dumps([{'id': 1, 'cat': 'cozinha', 'name': '</script><em>Produto</em>'}]).encode()
        headers = {'Origin': self.server.url, 'X-Revision': '0'}
        self.assertEqual(self.request('/save', entry, headers), '1')
        page = self.request()
        self.assertIn(r'\u003c/script>', page)
        self.assertNotIn('</script><em>Produto</em>', page)
        with self.assertRaises(HTTPError) as error:
            self.request('/save', entry, headers)
        self.assertEqual(error.exception.code, 409)
        with self.assertRaises(HTTPError) as error:
            self.request('/refresh', b'', {'Origin': 'https://example.com'})
        self.assertEqual(error.exception.code, 403)

    def test_refresh_returns_candidates_separately_from_catalog(self):
        with patch('trends.fetch', return_value=FEED):
            result = json.loads(self.request('/refresh', b'', {'Origin': self.server.url}))
        self.assertEqual(result['status'], 'ok')
        self.assertIn('data-candidate="Garrafa termica"', result['panel'])
        self.assertNotIn('data-candidate="Time A x Time B"', result['panel'])
        self.assertIn('"products": []', self.request())


if __name__ == '__main__':
    unittest.main()
