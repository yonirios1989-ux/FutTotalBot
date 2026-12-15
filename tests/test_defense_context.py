import unittest
from defense_context import summarize_defense
class DefenseTest(unittest.TestCase):
    def test_coverage(self):
        rows=[{"game_id":str(i),"date":f"2025-01-0{i}","defending_team":"A","complete":i!=2,"allowed":{"shots":10*i}} for i in range(1,4)]
        r=summarize_defense(rows,"A","shots","2025-01-03")
        self.assertEqual(r["mean_allowed"],10)
        self.assertEqual(r["missing"],1)
        self.assertEqual(r["valid"],1)
