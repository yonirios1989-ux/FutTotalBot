import unittest
from history_windows import windows

class WindowTest(unittest.TestCase):
    def test_missing_push_and_cutoff(self):
        rows=[{"Game_ID":str(i),"GAME_DATE":"2026-12-%02d"%i,"MIN":30,"shots":v} for i,v in enumerate([3,None,2,0,9],1)]
        r=windows(rows,["shots"],2,cutoff="2026-12-05")[5]
        self.assertEqual((r["valid"],r["missing"],r["hits"],r["pushes"]),(3,1,1,1))
        self.assertEqual(r["frequency"],.5)
    def test_combined(self):
        r=windows([{"Game_ID":"1","GAME_DATE":"2026-12-01","MIN":20,"PTS":10,"REB":4,"AST":3}],["PTS","REB","AST"],16.5)
        self.assertEqual(r[5]["values"],[17])
