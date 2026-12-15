import sqlite3,unittest
from period_calendar_store import save_boxes,report_saved
from period_store import init

class CalendarStoreTest(unittest.TestCase):
    def test_missing_and_zero(self):
        with sqlite3.connect(":memory:") as db:
            boxes=[dict(game_id=str(i),athlete_id="p",game_date="2026-12-0"+str(i),did_not_play=i==3) for i in range(1,5)]
            self.assertEqual(save_boxes(db,boxes),4)
            init(db)
            db.execute("INSERT INTO nba_period_results VALUES('hoopr','1',1,'p',0,0,0)")
            r=report_saved(db,"p",1,["PTS"],2.5,"over","2026-12-04")["windows"][5]
            self.assertEqual((r["available"],r["valid"],r["missing"],r["values"]),(2,1,1,[0]))
            with self.assertRaises(ValueError):
                save_boxes(db,[boxes[0],dict(boxes[0],did_not_play=True)])
