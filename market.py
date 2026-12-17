"""Public RSS and local campaign analysis. No credentials required."""
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from html import escape
from urllib.parse import quote

RSS = 'https://trends.google.com/trending/rss?geo=BR'


def init(db):
    db.execute('''CREATE TABLE IF NOT EXISTS trends(
        title TEXT, published TEXT, traffic TEXT, seen TEXT,
        PRIMARY KEY(title,published))''')
    db.execute('''CREATE TABLE IF NOT EXISTS observations(
        product INTEGER, day TEXT, source TEXT, units INTEGER, videos INTEGER,
        PRIMARY KEY(product,day,source))''')


def refresh(db):
    with urllib.request.urlopen(RSS, timeout=12) as stream:
        payload = stream.read(2000001)
    if len(payload)>2000000:
        raise ValueError('Feed muito grande')
    return ingest(db, payload)


def ingest(db, payload):
    stamp = datetime.now(timezone.utc).isoformat()
    rows = []
    for item in ET.fromstring(payload).findall('./channel/item'):
        title = item.findtext('title','').strip()
        published = parsedate_to_datetime(item.findtext('pubDate')).astimezone(timezone.utc)
        if title:
            rows.append((title,published.isoformat(),item.findtext('{*}approx_traffic','—'),stamp))
    if not rows:
        raise ValueError('Feed vazio')
    with db:
        db.executemany('INSERT OR REPLACE INTO trends VALUES(?,?,?,?)', rows)
    return len(rows)


def words(text):
    plain = unicodedata.normalize('NFKD',text.lower()).encode('ascii','ignore').decode()
    return set(re.findall('[a-z]{3,}',plain))-{'com','para','kit','sem','uma','das','dos','mais','por'}


def count(x):
    return int(x) if re.fullmatch('[0-9]{1,10}',str(x)) else None


def metrics(item):
    units, videos = count(item.get('units')),count(item.get('videos'))
    total,buy = count(item.get('total')),count(item.get('buy'))
    intent = buy/total if total and total>=20 and buy is not None and buy<=total else None
    if units is None or videos is None or not str(item.get('source') or '').strip():
        return None
    try:
        day=date.fromisoformat(item.get('checked',''))
    except (ValueError,TypeError):
        return None
    return day,units,videos,intent


def record(db,items):
    for item in items:
        m=metrics(item)
        if m and m[0]<=date.today():
            db.execute('INSERT OR REPLACE INTO observations VALUES(?,?,?,?,?)',
                       (item['id'],m[0].isoformat(),item['source'],m[1],m[2]))


def panel(db,items):
    terms=db.execute("SELECT title,traffic,published,seen FROM trends ORDER BY seen DESC,published DESC LIMIT 50").fetchall()
    groups={}
    for x in items:
        m=metrics(x)
        if not m:
            continue
        day,u,v,intent=m
        if not (0<=(date.today()-day).days<7 and u>=10 and v<=2):
            continue
        old=db.execute("SELECT units FROM observations WHERE product=? AND source=? AND day=date(?,'-7 days')",
                       (x['id'],x['source'],day.isoformat())).fetchone()
        change=f'{u-old[0]:+d}' if old else '—'
        signal='—' if intent is None else f'{intent:.1%}'
        score=u/(v+1)
        line=f"<li>{escape(x['name'])} · {u} vendas / {v} vídeos · índice {score:.1f} · intenção {signal} · variação semanal em unidades {change}</li>"
        groups.setdefault(x['cat'],[]).append((score,intent or 0,line))
    out=['<article><b>Seleção por categoria · até 10 anúncios</b><p>Vendas Shopee 7d ÷ (vídeos observados + 1). Desempate por intenção com 20+ comentários. Variação exige o mesmo anúncio há 7 dias.</p>']
    for cat,rows in sorted(groups.items()):
        out.append(escape(cat.upper())+'<ol>'+''.join(t[2] for t in sorted(rows,reverse=True)[:10])+'</ol>')
    if not groups:
        out.append('Sem candidatos verificados pelos critérios de teste.')
    out.append('''<hr><form style="display:block" method="post" action="/refresh"><button class="on">Atualizar Google Trends BR</button></form>
    <p>Buscas gerais, não vendas. Confira os termos antes de investigar. Horários em UTC.</p>''')
    if terms:
        out.append('Última coleta '+escape(terms[0][3][:16]))
    out.append('<details><summary>Explorar buscas e possíveis correspondências</summary>')
    for title,traffic,pub,_ in terms:
        hits=[str(x['id']) for x in items if len(words(title)&words(x['name']))>=2]
        out.append(f'<p>{escape(pub[:16])} · <a target="_blank" href="https://shopee.com.br/search?keyword={quote(title)}">{escape(title)}</a> · {escape(traffic)} '+(' · IDs possíveis '+', '.join(hits) if hits else '')+'</p>')
    return ''.join(out)+'</details></article>'
