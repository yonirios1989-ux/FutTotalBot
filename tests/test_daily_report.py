import unittest
from daily_report import format_report
class DailyTest(unittest.TestCase):
    def test_empty(self):
        self.assertIn("Sin mercados",format_report({"observations":[],"excluded":[]},"2026-12-15"))
    def test_bound(self):
        x={"market":{"sport":"nba","player":"1","fields":["PTS"],"side":"over","line":10.5},"frequency10":0.8,"frequency20":0.7,"break_even":0.5}
        self.assertEqual(format_report({"observations":[x]*5,"excluded":[]},"2026-12-15").count("ID 1"),3)
