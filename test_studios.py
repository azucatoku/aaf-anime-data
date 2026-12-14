"""Run with python -m unittest test_studios."""
import unittest

from studios import normalize_studios, studio_names


class StudioTests(unittest.TestCase):
    def test_distinct_labels(self):
        table = studio_names()
        korean = studio_names(korean=True)
        self.assertEqual(korean['SHAFT'], '샤프트')
        self.assertEqual(korean['ボンズ'], '본즈')
        self.assertEqual(korean['Production I.G'], '프로덕션 I.G')
        self.assertEqual(table['シャフト'], 'SHAFT')
        self.assertEqual(table['◇ J.C.STAFF'], 'J.C.STAFF')
        self.assertEqual(table['■bones'], table['ボンズ'])
        self.assertEqual(table['＊ Kyoto Animation'], table['京都アニメーション'])
        self.assertEqual(table['△ AIC ASTA'], table['AIC A.S.T.A.'])
        self.assertEqual(table['マッドハウス'], table['MAD HOUSE'])
        self.assertEqual(table['PRODUCTION I.G'], 'Production I.G')
        self.assertEqual(table['グループ・タック'], table['グループタック'])
        for a, b in [('studioぴぇろ', 'studioぴぇろ＋'), ('AIC', 'AIC ASTA'),
                     ('OLM', 'OLM TEAM KATO'), ('Seven', 'Seven Arcs'),
                     ('ボンズ', 'ボンズフィルム'), ('SUNRISE', 'SUNRISE BEYOND')]:
            self.assertNotEqual(table[a], table[b])

    def test_credits(self):
        original = ['■bones', 'ボンズ', '×', 'シャフト', 'OLM(#5)', '◇ 未確認', 'OLM']
        row = dict(studios=original.copy(), edition={}, committee=['ボンズ'])
        normalize_studios([row])
        normalize_studios([row])
        self.assertEqual(row['studios'], ['bones', 'SHAFT', 'OLM(#5)', '◇ 未確認', 'OLM'])
        self.assertEqual(row['edition']['studio_credits'], original)
        self.assertEqual(row['committee'], ['ボンズ'])
        for credits in ([], ['XEBECzwei'], ['OLM(#5)', 'Unknown Studio']):
            item = dict(studios=credits.copy(), edition={})
            normalize_studios([item])
            self.assertEqual(item, dict(studios=credits, edition={}))


if __name__ == '__main__':
    unittest.main()
