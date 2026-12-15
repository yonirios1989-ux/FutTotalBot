import datetime as dt
import unittest
from nba_historicos import summarize

class NBAHistoryTest(unittest.TestCase):
    def test_missing_push_and_cutoff(self):
        rows = [
            {"Game_ID":"1","GAME_DATE":"2026-12-01","MIN":30,"PTS":10},
            {"Game_ID":"2","GAME_DATE":"2026-12-02","MIN":30,"PTS":12},
            {"Game_ID":"3","GAME_DATE":"2026-12-03","MIN":30,"PTS":None},
            {"Game_ID":"4","GAME_DATE":"2026-12-04","MIN":30,"PTS":99},
        ]
        result = summarize(rows,"puntos",10,dt.date(2026,12,4))["5"]
        self.assertEqual(result["valid"],2)
        self.assertEqual(result["missing"],1)
        self.assertEqual(result["pushes"],1)
        self.assertEqual(result["frequency"],1)
        self.assertEqual(result["values_newest_first"],[12,10])

    def test_zero_is_valid(self):
        rows = [{"Game_ID":"1","GAME_DATE":"2026-12-01","MIN":30,"FG3M":0}]
        result = summarize(rows,"triples",0.5,dt.date(2026,12,2),"under")["5"]
        self.assertEqual(result["hits"],1)

if __name__ == "__main__":
    unittest.main()
