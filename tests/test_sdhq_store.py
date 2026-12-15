import unittest
from sdhq_store import connect,save,load

class StoreTest(unittest.TestCase):
    def test_upsert_and_cutoff(self):
        db=connect(":memory:")
        row={"Game_ID":"1","GAME_DATE":"2026-12-01","PTS":10}
        save(db,"nba",1,[row])
        save(db,"nba",1,[dict(row,PTS=12)])
        save(db,"soccer",1,[row])
        self.assertEqual(load(db,"nba",1,"2026-12-02")[0]["PTS"],12)
        self.assertEqual(len(load(db,"nba",1,"2026-12-02")),1)
        self.assertEqual(load(db,"nba",1,"2026-12-01"),[])
        self.assertEqual(load(db,"nba",2,"2026-12-02"),[])
        db.close()
