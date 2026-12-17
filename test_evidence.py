import sqlite3
import unittest
from contextlib import closing
from datetime import date

import evidence
import market


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        today = date.today().isoformat()
        self.item = dict(id=1, name='Ficha de teste', cat='cozinha', units='20', videos='0',
                         source='Anúncio de teste', checked=today, sales_basis='weekly_exact',
                         competition_status='sampled', competition_scope='Busca por modelo',
                         competition_source='App Shopee', competition_checked=today, creators='0')

    def test_measurements_keep_zero_unavailable_and_approximations_distinct(self):
        self.assertEqual(market.decision(self.item), 'Testar')
        no_access = self.item | {'competition_status': 'unavailable'}
        self.assertEqual(market.decision(no_access), 'Verificar')
        self.assertEqual(evidence.measurements(no_access)[1][4:7], ('Busca por modelo', None, None))
        rounded = self.item | {'sales_basis': 'weekly_rounded', 'sales_raw': '1,2 mil'}
        self.assertEqual(market.decision(rounded), 'Verificar')
        self.assertEqual(evidence.measurements(rounded)[0][4:6], ('1,2 mil', None))

    def test_counts_and_money_keep_exactness(self):
        self.assertEqual(evidence.count('1.200'), 1200)
        self.assertIsNone(evidence.count('1,2 mil'))
        self.assertEqual(evidence.brl_cents('R$ 1.234,56'), 123456)
        self.assertEqual(evidence.brl_cents('12.34'), 1234)
        self.assertEqual(evidence.brl_cents(0), 0)
        self.assertIsNone(evidence.brl_cents('1.234'))
        self.assertIsNotNone(evidence.validate(self.item | {'creators': '1'}))

    def test_idempotent_archive_keeps_changed_measurements(self):
        with closing(sqlite3.connect(':memory:')) as db:
            market.init(db)
            paid = self.item | {'fee': '4,50', 'commission_channel': 'shopee_video'}
            market.record(db, [paid])
            market.record(db, [paid | {'notes': 'Alteração sem nova evidência'}])
            market.record(db, [paid | {'units': '21'}])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM commercial_evidence').fetchone()[0], 4)
            self.assertEqual(db.execute("SELECT amount FROM commercial_evidence WHERE kind='sales' ORDER BY rowid").fetchall(), [(20,), (21,)])
            self.assertEqual(db.execute("SELECT cents FROM commercial_evidence WHERE kind='commission'").fetchone(), (450,))
