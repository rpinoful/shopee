"""Public RSS and local campaign analysis. No credentials required."""
import re
from datetime import date
from html import escape
from urllib.parse import quote

import collection
import evidence
import trends

ingest = collection.ingest
refresh = collection.refresh


def init(db):
    db.execute('''CREATE TABLE IF NOT EXISTS trends(
        title TEXT, published TEXT, traffic TEXT, seen TEXT,
        PRIMARY KEY(title,published))''')
    db.execute('''CREATE TABLE IF NOT EXISTS observations(
        product INTEGER, day TEXT, source TEXT, units INTEGER, videos INTEGER,
        PRIMARY KEY(product,day,source))''')
    collection.init(db)
    evidence.init(db)


def words(text):
    return set(re.findall('[a-z]{3,}', trends.normalize(text)))-{'com','para','kit','sem','uma','das','dos','mais','por'}


def count(x):
    return evidence.count(x)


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
    evidence.record(db, items)
    for item in items:
        m=metrics(item)
        if (m and m[0]<=date.today() and item.get('sales_basis') in (None, '', 'weekly_exact')
                and item.get('competition_status') not in ('unavailable', 'pending')):
            db.execute('''INSERT INTO observations VALUES(?,?,?,?,?)
                ON CONFLICT(product,day,source) DO UPDATE SET units=excluded.units,videos=excluded.videos''',
                       (item['id'],m[0].isoformat(),item['source'],m[1],m[2]))


def verified(item):
    if (item.get('sales_basis') != 'weekly_exact' or item.get('competition_status') != 'sampled'
            or evidence.validate(item)):
        return None
    data = metrics(item)
    if not data:
        return None
    latest = evidence.stamp(item.get('competition_checked'))
    today = date.today()
    if not latest or any(not 0 <= (today - observed).days < 7 for observed in (data[0], latest)):
        return None
    return data


def decision(item):
    data = verified(item)
    if not data:
        return 'Verificar'
    return 'Testar' if data[1] >= 10 and data[2] <= 2 else 'Monitorar'


def panel(db,items):
    terms=db.execute("SELECT title,traffic,published,seen FROM trends ORDER BY seen DESC,published DESC LIMIT 50").fetchall()
    groups={}
    for x in items:
        m=verified(x)
        if not m:
            continue
        day,u,v,intent=m
        if u<10 or v>2:
            continue
        old=db.execute('''SELECT amount FROM commercial_evidence
            WHERE product=? AND source=? AND observed_on=date(?,'-7 days') AND kind='sales'
            AND basis='weekly_exact' ORDER BY rowid DESC LIMIT 1''',
            (x['id'],evidence.listing_url(x['source']) or x['source'].strip(),day.isoformat())).fetchone()
        change=f'{u-old[0]:+d}' if old else '—'
        signal='—' if intent is None else f'{intent:.1%}'
        score=u/(v+1)
        line=f"<li>{escape(x['name'])} · {u} vendas / {v} vídeos · índice {score:.1f} · intenção {signal} · variação semanal em unidades {change}</li>"
        groups.setdefault(x['cat'],[]).append((score,intent or 0,line))
    out=['<article class="market"><h2>Inteligência de mercado</h2>'
         '<button class="on" id="refresh" type="button">Atualizar inteligência de mercado</button>'
         '<p id="refresh-status" role="status" aria-live="polite"></p>'
         '<div id="market-results">', results(db, terms, items, groups), '</div></article>']
    return ''.join(out)


def results(db, terms, items, groups):
    out = ['<h3>Seleção por categoria · até 10 anúncios</h3><p>Vendas exatas de 7 dias ÷ (vídeos únicos na amostra + 1). Exige fonte, escopo e datas recentes. Variação exige o mesmo anúncio há 7 dias.</p>']
    for cat,rows in sorted(groups.items()):
        out.append(escape(cat.upper())+'<ol>'+''.join(t[2] for t in sorted(rows,reverse=True)[:10])+'</ol>')
    if not groups:
        out.append('Sem candidatos verificados pelos critérios de teste.')
    out.append('<hr><h3>Google Trends Brasil</h3><p>Volume aproximado de buscas. Os candidatos exigem verificação na Shopee. Horários em UTC.</p>')
    if terms:
        out.append('<p>Último recebimento: '+escape(terms[0][3].replace('T', ' ')[:16])+'</p>')
    candidates, general = [], []
    catalog_words = [(item['id'], words(item['name'])) for item in items]
    for title,traffic,pub,_ in terms:
        label, category, reason = trends.classify(title)
        tokens = words(title)
        hits = [str(product_id) for product_id, names in catalog_words if len(tokens & names) >= 2]
        evidence = f'{escape(pub[:10])} · {escape(title)} · {escape(traffic)} · {escape(reason)}'
        if hits:
            evidence += ' · IDs possíveis ' + ', '.join(hits)
        if label == 'candidato':
            evidence += (f' · <a target="_blank" rel="noopener noreferrer" href="https://shopee.com.br/search?keyword={quote(title)}">Buscar na Shopee</a>'
                         f' <button type="button" data-candidate="{escape(title)}" data-category="{category}" data-date="{escape(pub[:10])}">Pesquisar produto</button>')
            candidates.append(f'<p>{evidence}</p>')
        else:
            general.append(f'<p>{evidence}</p>')
    out.extend(candidates or ['<p>Nenhum candidato comercial identificado nas buscas recentes.</p>'])
    out.extend(['<details><summary>Outras buscas recentes</summary>', *general,
                '</details><details><summary>Histórico de coletas</summary>'])
    runs = db.execute('''SELECT started,status,total,new_terms,candidates,duration_ms,error
        FROM collection_runs ORDER BY id DESC LIMIT 10''').fetchall()
    for started, status, total, new_terms, count_found, ms, error in runs:
        descriptions = {'ok': f'{total} buscas, {new_terms} novas, {count_found} candidatas',
                        'error': error or 'Falha na coleta.', 'running': 'Em andamento'}
        out.append(f'<p>{escape(started.replace("T", " ")[:16])} · {escape(descriptions[status])}'
                   + (f' · {ms / 1000:.1f} s' if ms is not None else '') + '</p>')
    if not runs:
        out.append('<p>Nenhuma execução registrada nesta versão.</p>')
    return ''.join(out)+'</details>'
