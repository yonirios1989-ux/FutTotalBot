import unittest
from sdhq_store import connect,save
from backtest_markets import evaluate
class BacktestTest(unittest.TestCase):
    def test_cutoff(self):
        db=connect(":memory:")
        save(db,"nba","1",[{"Game_ID":str(i),"GAME_DATE":f"2025-01-{i:02}","MIN":30,"PTS":15} for i in range(1,21)])
        m={"sport":"nba","player":"1","fields":["PTS"],"line":10.5,"side":"over","odds":2}
        r=evaluate(db,[{"date":"2025-01-20","market":m,"actual":15},{"date":"2025-01-21","market":m,"actual":15}])
        self.assertEqual(len(r["excluded"]),1)
        self.assertEqual(r["profit_units"],1)
        db.close()
