import unittest
from period_reconcile import reconcile
class ReconcileTest(unittest.TestCase):
    def test_totals(self):
        e=[{"game_id":"g","period":1,"player_id":"p","event_id":"1","kind":"made_3"}]
        p={("g",1,"p")}; c={("g",1)}
        good={("g","p"):{"PTS":3,"FG3M":1,"FTM":0}}
        self.assertEqual(len(reconcile(e,p,c,good,{"g":[1]})["rows"]),1)
        self.assertIn("g",reconcile(e,p,c,{},{"g":[1]})["rejected"])
        self.assertIn("g",reconcile(e,p,c,good,{"g":[1,2]})["rejected"])
