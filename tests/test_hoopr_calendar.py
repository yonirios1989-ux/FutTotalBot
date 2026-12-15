import sqlite3
import unittest
from hoopr_calendar import player_calendar,report_from_boxes
from period_store import init

class CalendarTest(unittest.TestCase):
    def test_missing_not_zero(self):
        boxes=[dict(athlete_id=7,game_id=i,game_date=f"2026-12-0{i}",did_not_play=i==2) for i in range(1,5)]
        db=sqlite3.connect(":memory:")
        init(db)
        db.execute("INSERT INTO nba_period_results VALUES(?,?,?,?,?,?,?)",("hoopr","1",1,"7",0,0,0))
        result=report_from_boxes(db,boxes,7,1,["PTS"],2.5,"over","2026-12-04")
        w=result["windows"][5]
        self.assertEqual((w["available"],w["valid"],w["missing"],w["values"]),(2,1,1,[0]))
        db.close()
    def test_conflict(self):
        r=dict(athlete_id=7,game_id=1,game_date="2026-12-01",did_not_play=False)
        with self.assertRaises(ValueError):
            player_calendar([r,dict(r,did_not_play=True)],7,"2026-12-04")
