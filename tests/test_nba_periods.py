import unittest
from nba_periods import aggregate

class PeriodTest(unittest.TestCase):
    def test_scoring_and_coverage(self):
        event={"game_id":"g","event_id":"e","period":1,"player_id":"p","kind":"made_3"}
        rows=aggregate([event,event], [("g",1,"p"),("g",1,"z"),("g",2,"p")],[("g",1)])
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["PTS"],3)
        self.assertEqual(rows[0]["FG3M"],1)
        self.assertEqual(rows[1]["PTS"],0)
    def test_unknown_participation(self):
        event={"game_id":"g","event_id":"e","period":1,"player_id":"p","kind":"made_ft"}
        with self.assertRaises(ValueError):
            aggregate([event],[],[("g",1)])
