import unittest
from sdhq_store import connect,save
from stats_report import report

class ReportTest(unittest.TestCase):
    def test_report(self):
        db=connect(":memory:")
        save(db,"soccer","1",[{"Game_ID":"a","GAME_DATE":"2026-12-01","MIN":90,"shots":3}])
        r=report(db,"soccer","1",["shots"],2.5,"over","2026-12-02")
        self.assertEqual(r["windows"][5]["hits"],1)
        self.assertEqual(r["windows"][50]["valid"],1)
        with self.assertRaises(ValueError): report(db,"soccer","1",["PTS"],2,"over","2026-12-02")
        db.close()
