import unittest
from rival_context import opponent_context
class RivalTest(unittest.TestCase):
    def test_split(self):
        rows=[{"Game_ID":str(i),"GAME_DATE":"2026-12-0"+str(i),"MIN":90,"shots":i,"opponent":o} for i,o in [(1,"A"),(2,"B"),(3,"a")]]
        r=opponent_context(rows,["shots"],1.5,"A",cutoff="2026-12-03")
        self.assertEqual(r["overall"][5]["valid"],2)
        self.assertEqual(r["head_to_head"][5]["valid"],1)
        self.assertEqual(r["head_to_head"][5]["hits"],0)
