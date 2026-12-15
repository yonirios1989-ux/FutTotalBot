import sqlite3
import unittest
from nba_agenda import save
from nba_cache import connect, store, load

def result(rows): return {"complete":True,"data":rows}

class AgendaTest(unittest.TestCase):
    def test_snapshot_and_rollback(self):
        db=sqlite3.connect(":memory:")
        teams=result([{"id":1},{"id":2}])
        players=result([{"id":3,"team":{"id":1}}])
        games=result([{"id":4,"home_team":{"id":1},"visitor_team":{"id":2}}])
        save(db,"2026-12-15",teams,players,games)
        save(db,"2026-12-15",teams,players,games)
        self.assertEqual(db.execute("SELECT count(*) FROM agenda").fetchone()[0],1)
        with self.assertRaises(ValueError):
            save(db,"2026-12-15",teams,players,result([{"id":5,"home_team":{"id":1},"visitor_team":{"id":1}}]))
        self.assertEqual(db.execute("SELECT game_id FROM agenda").fetchone()[0],4)
        with self.assertRaises(ValueError):
            save(db,"2026-12-15",teams,players,{"complete":False,"data":[]})
        db.close()
    def test_cache(self):
        db=connect(":memory:")
        row={"Game_ID":"1","PTS":20}
        store(db,"source1",3,"2026",[row,row])
        self.assertEqual(len(load(db,"source1",3,"2026")),1)
        self.assertEqual(load(db,"source2",3,"2026"),[])
        db.close()
