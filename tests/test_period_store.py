import sqlite3,unittest
from period_store import ingest,load
class StoreTest(unittest.TestCase):
    def test_invalidate(self):
        db=sqlite3.connect(":memory:")
        e=[{"game_id":"g","period":1,"player_id":"p","event_id":"1","kind":"made_3"}]
        p={("g",1,"p")}; c={("g",1)}
        totals={("g","p"):{"PTS":3,"FG3M":1,"FTM":0}}
        self.assertEqual(ingest(db,"test",e,p,c,totals,{"g":[1]})["stored"],1)
        self.assertEqual(load(db,"test","p",1)[0]["PTS"],3)
        ingest(db,"test",e,p,c,{},{"g":[1]})
        self.assertEqual(load(db,"test","p",1),[])
        db.close()
