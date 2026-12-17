import sqlite3,unittest
from hoopr_batch import ingest_batch
from period_store import load

class BatchTest(unittest.TestCase):
    def test_batch(self):
        db=sqlite3.connect(":memory:")
        plays=[{"game_id":"g","period_number":q,"type_text":"End Period","scoring_play":False} for q in range(1,5)]
        plays.append({"game_id":"g","period_number":1,"type_text":"Jump Shot","scoring_play":True,"shooter_player_id":"p","score_value":3,"id":"s"})
        boxes=[{"game_id":"g","athlete_id":"p","did_not_play":False,"points":3,"three_point_field_goals_made":1,"free_throws_made":0}]
        self.assertEqual(ingest_batch(db,plays,boxes)["stored"],1)
        self.assertEqual(load(db,"hoopr","p",1)[0]["PTS"],3)
        self.assertIn("g",ingest_batch(db,plays,[])["rejected"])
        self.assertEqual(load(db,"hoopr","p",1)[0]["PTS"],3)
        self.assertEqual(ingest_batch(db,plays,boxes)["stored"],1)
        self.assertEqual(len(load(db,"hoopr","p",1)),1)
        db.close()
