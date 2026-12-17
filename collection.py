"""Incremental collection and audit history in the existing SQLite database."""
import sqlite3
from datetime import datetime, timezone
from time import monotonic
from urllib.error import URLError
from xml.etree.ElementTree import ParseError

import trends

SOURCE = 'google_trends_br'


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def init(db):
    if db.execute('PRAGMA user_version').fetchone()[0] >= 1:
        return
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('''CREATE TABLE IF NOT EXISTS collection_runs(
            id INTEGER PRIMARY KEY, source TEXT NOT NULL, started TEXT NOT NULL,
            finished TEXT, status TEXT NOT NULL, total INTEGER, new_terms INTEGER,
            candidates INTEGER, duration_ms INTEGER, error TEXT
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS trend_sightings(
            run_id INTEGER NOT NULL REFERENCES collection_runs(id),
            title TEXT NOT NULL, published TEXT NOT NULL, traffic TEXT NOT NULL,
            PRIMARY KEY(run_id, title, published),
            FOREIGN KEY(title, published) REFERENCES trends(title, published)
        )''')
        db.execute('PRAGMA user_version = 1')


def ingest(db, payload):
    return store(db, trends.parse(payload))[0]


def store(db, rows, run_id=None, started=None):
    stamp = now()
    candidates = sum(trends.classify(title)[0] == 'candidato' for title, _, _ in rows)
    with db:
        new_terms = 0
        for title, published, traffic in rows:
            inserted = db.execute('''INSERT INTO trends(title,published,traffic,seen)
                VALUES(?,?,?,?) ON CONFLICT(title,published) DO NOTHING''',
                (title, published, traffic, stamp))
            new_terms += inserted.rowcount
            if not inserted.rowcount:
                db.execute('UPDATE trends SET traffic=?,seen=? WHERE title=? AND published=?',
                           (traffic, stamp, title, published))
        if run_id is not None:
            db.executemany('INSERT INTO trend_sightings VALUES(?,?,?,?)',
                           ((run_id, *row) for row in rows))
            db.execute('''UPDATE collection_runs SET finished=?,status='ok',total=?,new_terms=?,
                candidates=?,duration_ms=? WHERE id=?''',
                (stamp, len(rows), new_terms, candidates, round((monotonic() - started) * 1000), run_id))
    return len(rows), new_terms, candidates


def refresh(db):
    started = monotonic()
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('''UPDATE collection_runs SET status='error', finished=?, error='Execução interrompida.'
            WHERE source=? AND status='running' AND julianday(started) < julianday('now','-5 minutes')''',
            (now(), SOURCE))
        latest = db.execute('''SELECT status FROM collection_runs WHERE source=? AND
            (status='running' OR (status='ok' AND julianday(finished) >= julianday('now','-5 minutes')))
            ORDER BY id DESC LIMIT 1''', (SOURCE,)).fetchone()
        if latest:
            return {'status': 'busy' if latest[0] == 'running' else 'cached'}
        run = db.execute("INSERT INTO collection_runs(source,started,status) VALUES(?,?,'running')",
                         (SOURCE, now())).lastrowid

    try:
        rows = trends.parse(trends.fetch())
        total, new_terms, candidates = store(db, rows, run, started)
    except (URLError, OSError, ParseError, ValueError, sqlite3.Error) as exc:
        message = f'Falha na coleta ({type(exc).__name__}). Histórico preservado.'
        with db:
            db.execute('''UPDATE collection_runs SET finished=?,status='error',duration_ms=?,error=?
                WHERE id=?''', (now(), round((monotonic() - started) * 1000), message, run))
        return {'status': 'error', 'message': message}
    return {'status': 'ok', 'total': total, 'new_terms': new_terms, 'candidates': candidates}
