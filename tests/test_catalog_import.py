import unittest,tempfile
from pathlib import Path
from sdhq_store import connect
from catalog_import import import_catalog
from player_catalog import search
class ImportTest(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"players.csv"
            p.write_text("id,name\n1,Ángel Correa\n1,Ángel Correa\n",encoding="utf-8")
            db=connect(":memory:")
            self.assertEqual(import_catalog(db,"soccer","sdhq",p),1)
            self.assertEqual(search(db,"soccer","angel")[0]["id"],"1")
            p.write_text("id,name\n1,A\n1,B\n")
            with self.assertRaises(ValueError): import_catalog(db,"soccer","sdhq",p)
            db.close()
