import sqlite3,unittest
from period_store import init
from period_history import report_period
class PeriodHistoryTest(unittest.TestCase):
    def test_missing(self):
        db=sqlite3.connect(":memory:")
        init(db)
        db.execute("INSERT INTO nba_period_results VALUES(?,?,?,?,?,?,?)",("s","a",1,"p",0,0,0))
        db.execute("INSERT INTO nba_period_results VALUES(?,?,?,?,?,?,?)",("s","b",1,"p",3,1,0))
        calendar=[{"Game_ID":k,"GAME_DATE":f"2025-01-0{i}","played":True} for i,k in enumerate("abcd",1)]
        r=report_period(db,"s","p",1,calendar,["PTS"],2.5,"over","2025-01-04")["windows"][5]
        self.assertEqual(r["valid"],2)
        self.assertEqual(r["missing"],1)
        self.assertEqual(r["frequency"],0.5)
        db.close()
