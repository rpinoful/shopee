"""Typed, append-only Shopee observations. Blank fields represent unknowns."""
import hashlib
import json
import re
from datetime import date
from decimal import Decimal
from urllib.parse import urlsplit

SALES_BASES = {
    'weekly_exact', 'weekly_rounded', 'monthly_exact', 'monthly_rounded',
    'cumulative_exact', 'cumulative_rounded', 'unknown_period',
}
VIDEO_STATES = {'sampled', 'unavailable', 'pending'}


def count(value):
    text = str(value).strip()
    if re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{3}){1,3}', text):
        text = text.replace('.', '')
    return int(text) if re.fullmatch(r'[0-9]{1,10}', text) else None


def brl_cents(value):
    text = str(value if value is not None else '').strip().removeprefix('R$').strip()
    if re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+),[0-9]{1,2}', text):
        text = text.replace('.', '').replace(',', '.')
    if not re.fullmatch(r'[0-9]{1,9}(?:\.[0-9]{1,2})?', text):
        return None
    return int(Decimal(text) * 100)


def stamp(value):
    try:
        found = date.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return found if found.isoformat() == value and found <= date.today() else None


def listing_url(value):
    """Canonicalize direct Shopee BR listing links without a network request."""
    try:
        url = urlsplit(value.strip())
    except (ValueError, AttributeError):
        return None
    host = url.hostname or ''
    if url.scheme != 'https' or (host != 'shopee.com.br' and not host.endswith('.shopee.com.br')):
        return None
    if url.username is not None or url.password is not None:
        return None
    ids = re.fullmatch(r'/product/([0-9]+)/([0-9]+)/?', url.path)
    if not ids:
        ids = re.fullmatch(r'/[^/]+-i\.([0-9]+)\.([0-9]+)/?', url.path)
    if not ids or len(ids[1]) > 20 or len(ids[2]) > 20 or min(int(ids[1]), int(ids[2])) == 0:
        return None
    return f'https://shopee.com.br/product/{int(ids[1])}/{int(ids[2])}'


def validate(item):
    for key in ('sales_basis', 'sales_raw', 'source', 'competition_status', 'competition_source',
                'competition_scope', 'competition_checked', 'checked', 'commission_channel'):
        if item.get(key) is not None and not isinstance(item[key], str):
            return 'Confira os campos de evidência.'

    basis = item.get('sales_basis') or ''
    if basis:
        if basis not in SALES_BASES or not (item.get('source') or '').strip() or not stamp(item.get('checked')):
            return 'Informe a definição, a fonte e a data das vendas.'
        value = item.get('units') if basis == 'weekly_exact' else item.get('sales_raw')
        if basis.endswith('_exact') and count(value) is None:
            return 'Informe um número inteiro de vendas para a medição exata.'
        if not basis.endswith('_exact') and not (value or '').strip():
            return 'Informe o contador como aparece na fonte.'

    status = item.get('competition_status') or ''
    if status and status not in VIDEO_STATES:
        return 'Selecione o estado da pesquisa de concorrência.'
    if status == 'sampled':
        fields = ('competition_scope', 'competition_source')
        if not stamp(item.get('competition_checked')) or not all((item.get(k) or '').strip() for k in fields):
            return 'Informe fonte, escopo e data da amostra de vídeos.'
        videos, creators = count(item.get('videos')), count(item.get('creators'))
        if videos is None:
            return 'Informe quantos vídeos únicos foram efetivamente observados.'
        if item.get('creators') not in ('', None) and (creators is None or creators > videos):
            return 'Confira a quantidade de criadores únicos na amostra.'
    if status == 'unavailable' and (not stamp(item.get('competition_checked'))
            or not (item.get('competition_source') or '').strip()):
        return 'Informe fonte e data da tentativa de acesso.'
    for key in ('price', 'fee'):
        typed = key == 'price' or basis or item.get('commission_channel')
        if typed and item.get(key) not in ('', None) and brl_cents(item[key]) is None:
            return 'Confira o preço e a comissão em reais.'
    return None


def measurements(item):
    basis = item.get('sales_basis') or ''
    status = item.get('competition_status') or ''
    if validate(item):
        return []
    rows = []
    if basis:
        raw = str(item['units'] if basis == 'weekly_exact' else item['sales_raw']).strip()
        source = item['source'].strip()
        rows.append(('sales', item['checked'], listing_url(source) or source, basis, raw,
                     count(raw) if basis.endswith('_exact') else None, None, None))
    if status in ('sampled', 'unavailable'):
        sampled = status == 'sampled'
        rows.append(('competition', item['competition_checked'], item['competition_source'].strip(), status,
                     (item.get('competition_scope') or '').strip(),
                     count(item.get('videos')) if sampled else None,
                     count(item.get('creators')) if sampled else None, None))
    if stamp(item.get('checked')) and (item.get('source') or '').strip():
        for kind, key in (('price', 'price'), ('commission', 'fee')):
            cents = brl_cents(item.get(key))
            if cents is not None:
                basis = (item.get('commission_channel') or 'unknown') if kind == 'commission' else 'BRL'
                source = item['source'].strip()
                rows.append((kind, item['checked'], listing_url(source) or source, basis,
                             str(item[key]).strip(), None, None, cents))
    return rows


def init(db):
    if db.execute('PRAGMA user_version').fetchone()[0] >= 2:
        return
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('''CREATE TABLE IF NOT EXISTS commercial_evidence(
            fingerprint TEXT PRIMARY KEY, product INTEGER NOT NULL, kind TEXT NOT NULL,
            observed_on TEXT NOT NULL, source TEXT NOT NULL, basis TEXT NOT NULL,
            raw TEXT NOT NULL, amount INTEGER, creators INTEGER, cents INTEGER,
            recorded_at TEXT DEFAULT CURRENT_TIMESTAMP
        )''')
        db.execute('''CREATE INDEX IF NOT EXISTS commercial_evidence_lookup
            ON commercial_evidence(product, kind, observed_on, source)''')
        db.execute('PRAGMA user_version = 2')


def record(db, items):
    for item in items:
        for row in measurements(item):
            values = (item['id'], *row)
            fingerprint = hashlib.sha256(json.dumps(values, ensure_ascii=False).encode('utf-8')).hexdigest()
            db.execute('''INSERT INTO commercial_evidence(
                fingerprint,product,kind,observed_on,source,basis,raw,amount,creators,cents)
                VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(fingerprint) DO NOTHING''',
                (fingerprint, *values))
