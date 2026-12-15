import sqlite3,unittest
from player_catalog import save_players,search
class CatalogTest(unittest.TestCase):
    def test_search(self):
        db=sqlite3.connect(":memory:")
        save_players(db,"soccer","sdhq",[{"id":1,"name":"Ángel Correa"}])
        save_players(db,"soccer","other",[{"id":2,"name":"Ángel Correa"}])
        self.assertEqual(search(db,"soccer","angel")[0]["id"],"1")
        self.assertEqual(len(search(db,"soccer","correa")),1)
        self.assertEqual(search(db,"nba","angel"),[])
        db.close()
