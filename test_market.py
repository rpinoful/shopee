import unittest, sqlite3
from datetime import date,timedelta
import market

class TestRadar(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        market.init(self.db)
        today = str(date.today())
        self.x=dict(id=1,name='Garrafa térmica',cat='cozinha',source='loja',units='20',videos='0',
                    checked=today,buy='4',total='20',sales_basis='weekly_exact',
                    competition_status='sampled',competition_checked=today,
                    competition_scope='Primeiros 20 resultados para o modelo; anúncio conferido',
                    competition_source='Busca do aplicativo')
    def test_selection(self):
        for patch in [{'videos':''},{'videos':3},{'units':9},{'source':''},
                      {'competition_status':'unavailable'}, {'competition_scope':''},
                      {'sales_basis':'cumulative_exact','sales_raw':'20'},
                      {'checked':str(date.today()-timedelta(days=7))}]:
            self.assertNotIn('<li>',market.panel(self.db,[self.x|patch]))
        rows=[self.x|{'id':i} for i in range(12)]
        self.assertEqual(market.panel(self.db,rows).count('<li>'),10)
        self.assertEqual(market.metrics(self.x)[3],0.2)
    def test_history(self):
        market.record(self.db,[self.x|dict(checked=str(date.today()-timedelta(days=7)),units=12)])
        self.assertIn('+8',market.panel(self.db,[self.x]))
    def test_rss(self):
        feed='<rss><channel><item><title>Garrafa termica &lt;x&gt;</title><pubDate>Wed, 16 Dec 2026 16:30:00 -0800</pubDate></item></channel></rss>'
        for _ in range(2): market.ingest(self.db,feed)
        self.assertEqual(self.db.execute('SELECT count(*) FROM trends').fetchone()[0],1)
        self.assertIn('IDs possíveis 1',market.panel(self.db,[self.x]))
        self.assertNotIn('<x>',market.panel(self.db,[self.x]))
