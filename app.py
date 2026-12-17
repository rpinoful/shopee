"""Local HTTP entry point for Radar Brasil."""
import argparse
import json
import os
import socket
import sqlite3
import webbrowser
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import market
import evidence

ROOT = Path(__file__).resolve().parent
HOST = '127.0.0.1'
PORT = 8765
MAX_BODY = 10_000_000


def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.execute('PRAGMA foreign_keys = ON')
    return db


def initialize(path):
    with closing(connect(path)) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS revisions(
            id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, payload TEXT
        )''')
        market.init(db)


def snapshot(db):
    row = db.execute('SELECT id,payload FROM revisions ORDER BY id DESC LIMIT 1').fetchone()
    return row if row else (0, '[]')


def valid_items(items):
    if not isinstance(items, list):
        return False
    ids = set()
    for item in items:
        if not isinstance(item, dict):
            return False
        product_id = item.get('id')
        if type(product_id) is not int or not 0 < product_id < 2**53 or product_id in ids:
            return False
        for field in ('name', 'cat'):
            if not isinstance(item.get(field), str) or not item[field].strip():
                return False
        if any(item.get(field) is not None and not isinstance(item[field], str)
               for field in ('source', 'channel', 'checked')):
            return False
        if 'history' in item and not isinstance(item['history'], list):
            return False
        ids.add(product_id)
    return True


class RadarServer(ThreadingHTTPServer):
    def __init__(self, address, path):
        self.path = path
        self.url = f'http://{address[0]}:{address[1]}'
        self.html = (ROOT / 'Radar.html').read_text(encoding='utf-8')
        super().__init__(address, Radar)
        if address[1] == 0:
            self.url = f'http://{address[0]}:{self.server_port}'

    def server_bind(self):
        if os.name == 'nt':
            self.allow_reuse_address = False
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class Radar(BaseHTTPRequestHandler):
    def respond(self, code, content, content_type):
        payload = content.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', content_type + '; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.headers.get('Host') != self.server.url.removeprefix('http://') or self.path != '/':
            self.send_error(404)
            return
        with closing(connect(self.server.path)) as db:
            revision, data = snapshot(db)
            products = json.loads(data)
            panel = market.panel(db, products)

        decisions = {item['id']: market.decision(item) for item in products}
        state = json.dumps({'revision': revision, 'products': products, 'decisions': decisions}).replace('<', r'\u003c')
        page = self.server.html.replace('/* RADAR STATE */ null', state, 1)
        page = page.replace('<!-- RADAR MARKET -->', panel, 1)
        self.respond(200, page, 'text/html')

    def do_POST(self):
        if (self.path not in ('/save', '/refresh')
                or self.headers.get('Host') != self.server.url.removeprefix('http://')
                or self.headers.get('Origin') != self.server.url):
            self.send_error(403)
            return
        with closing(connect(self.server.path)) as db:
            if self.path == '/refresh':
                result = market.refresh(db)
                _, data = snapshot(db)
                result['panel'] = market.panel(db, json.loads(data))
                self.respond(200, json.dumps(result), 'application/json')
                return
            self.save(db)

    def save(self, db):
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= MAX_BODY:
                raise ValueError()
            self.connection.settimeout(10)
            items = json.loads(self.rfile.read(size))
            if not valid_items(items):
                raise ValueError()
        except (ValueError, TimeoutError, RecursionError):
            self.send_error(400)
            return
        messages = [evidence.validate(item) for item in items]
        error = next((message for message in messages if message), None)
        if error:
            self.respond(422, error, 'text/plain')
            return
        with db:
            db.execute('BEGIN IMMEDIATE')
            if self.headers.get('X-Revision') != str(snapshot(db)[0]):
                db.rollback()
                self.send_error(409)
                return
            market.record(db, items)
            revision = db.execute('INSERT INTO revisions(payload) VALUES(?)',
                                  (json.dumps(items),)).lastrowid
        self.respond(200, str(revision), 'text/plain')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--db', type=Path, default=ROOT / 'radar.sqlite')
    parser.add_argument('--port', type=int, default=PORT)
    args = parser.parse_args()
    initialize(args.db)
    if args.refresh:
        with closing(connect(args.db)) as db:
            result = market.refresh(db)
        print(json.dumps(result, ensure_ascii=True))
        return int(result['status'] == 'error')

    with RadarServer((HOST, args.port), args.db) as server:
        print(server.url, flush=True)
        if not os.getenv('NO_BROWSER'):
            webbrowser.open(server.url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
