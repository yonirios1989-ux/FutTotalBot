import sqlite3,unittest
from paper_tracker import record,settle,summary
class PaperTest(unittest.TestCase):
    def test_ledger(self):
        db=sqlite3.connect(":memory:")
        for i in ("a","b","c"): record(db,i,"nba","event","player","PTS",10,"over",2)
        self.assertEqual(settle(db,"a",11),"win")
        self.assertEqual(settle(db,"b",9),"loss")
        self.assertEqual(settle(db,"c",10),"void")
        self.assertEqual(summary(db)["roi"],0)
        with self.assertRaises(ValueError): settle(db,"a",12)
        db.close()
