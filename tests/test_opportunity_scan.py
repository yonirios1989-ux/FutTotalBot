import unittest
from sdhq_store import connect,save
from opportunity_scan import screen
class ScanTest(unittest.TestCase):
    def test_screen(self):
        db=connect(":memory:")
        save(db,"nba","1",[{"Game_ID":str(i),"GAME_DATE":f"2025-01-{i:02}","MIN":30,"PTS":15} for i in range(1,21)])
        m={"sport":"nba","player":"1","fields":["PTS"],"line":10.5,"side":"over","odds":2}
        result=screen(db,[m,dict(m,player="2")],"2025-02-01")
        self.assertEqual(len(result["observations"]),1)
        self.assertEqual(result["observations"][0]["break_even"],0.5)
        self.assertEqual(len(result["excluded"]),1)
        db.close()
