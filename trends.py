"""Google Trending Now BR. Search interest is not marketplace demand."""
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime

RSS = 'https://trends.google.com/trending/rss?geo=BR'
MAX_FEED = 2_000_000
PRODUCT_PATTERNS = {
    'cozinha': r'air fryer|fritadeira|garrafa termica|panela|liquidificador|cafeteira',
    'beleza': r'protetor solar|perfume|body splash|secador de cabelo|escova secadora',
    'ferramentas': r'furadeira|parafusadeira|esmerilhadeira|chave inglesa',
    'eletronicos': r'fone bluetooth|fone de ouvido|power bank|smartwatch|celular|notebook|iphone',
}
GENERAL_PATTERN = r'ao vivo|placar|campeonato|novela|loteria|lotomania|mega sena|previsao do tempo|[^ ]+ x [^ ]+'


def normalize(text):
    plain = unicodedata.normalize('NFKD', text.casefold()).encode('ascii', 'ignore').decode()
    return ' '.join(re.findall(r'[a-z0-9]+', plain))


def classify(title):
    term = normalize(title)
    if re.search(rf'\b(?:{GENERAL_PATTERN})\b', term):
        return 'geral', '', 'Tema geral ou evento'
    for category, pattern in PRODUCT_PATTERNS.items():
        match = re.search(rf'\b(?:{pattern})\b', term)
        if match:
            return 'candidato', category, f'Termo de produto: {match[0]}'
    return 'indefinida', '', 'Sem termo de produto reconhecido'


def fetch():
    with urllib.request.urlopen(RSS, timeout=12) as stream:
        return stream.read(MAX_FEED + 1)


def parse(payload):
    if len(payload) > MAX_FEED:
        raise ValueError('Feed muito grande')
    rows = {}
    for item in ET.fromstring(payload).findall('./channel/item'):
        title = item.findtext('title', '').strip()
        if not title:
            continue
        published = parsedate_to_datetime(item.findtext('pubDate', '')).astimezone(timezone.utc)
        traffic = item.findtext('{*}approx_traffic', '—')
        rows[(title, published.isoformat())] = traffic
    if not rows:
        raise ValueError('Feed sem tendências')
    return [(title, published, traffic) for (title, published), traffic in rows.items()]
