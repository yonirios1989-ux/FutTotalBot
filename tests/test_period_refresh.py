import sqlite3
import unittest
from hoopr_refresh import refresh

class RefreshTest(unittest.TestCase):
    def test_missing_events_and_atomic_rejection(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        box={"game_id":"g","athlete_id":"p","game_date":"2026-12-01","did_not_play":False}
        result=refresh(db,[],[box])
        self.assertEqual(result["calendar"],1)
        self.assertEqual(result["stored"],0)
        self.assertEqual(db.execute("SELECT played FROM nba_period_calendar").fetchall(),[(1,)])
        with self.assertRaises(ValueError):
            refresh(db,[],[dict(box,did_not_play=None)])
        self.assertEqual(db.execute("SELECT played FROM nba_period_calendar").fetchall(),[(1,)])
        with self.assertRaises(ValueError):
            refresh(db,[{"game_id":"unknown"}],[box])
