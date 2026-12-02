import tempfile,unittest,sqlite3
from pathlib import Path
from manarah_projects import save_version,list_versions,get_version,write_manifest,read_manifest
class ProjectVersionTest(unittest.TestCase):
    def test_history_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            conn=sqlite3.connect(':memory:');conn.execute('CREATE TABLE projects(name TEXT PRIMARY KEY,data TEXT NOT NULL,updated REAL NOT NULL)')
            p={'clips':[],'layers':[],'title':'منارة'}
            save_version(conn,'demo',p);save_version(conn,'demo',p)
            self.assertEqual(len(list_versions(conn,'demo')),1)
            q={**p,'title':'New'};save_version(conn,'demo',q)
            self.assertEqual(len(list_versions(conn,'demo')),2)
            old=list_versions(conn,'demo')[-1]['id'];self.assertEqual(get_version(conn,'demo',old),p)
            dest=Path(d)/'project.json';write_manifest(q,'demo',dest);self.assertEqual(read_manifest(dest)['project'],q)
            with self.assertRaises(ValueError):write_manifest(q,'demo',dest)
if __name__=='__main__':unittest.main()
