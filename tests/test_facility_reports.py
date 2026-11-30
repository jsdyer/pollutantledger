import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'web/data/facility-reports'


class FacilityReports(unittest.TestCase):
    def test_every_facility_is_present_with_annual_or_route_records(self):
        index = json.loads((DATA/'index.json').read_bytes())
        expected = {f[0]:f for f in index['facilities']}
        visited = set()
        gh_years = 0
        for shard in DATA.glob('*.json'):
            if shard.stem == 'index':
                continue
            for fid, rows in json.loads(shard.read_bytes()).items():
                self.assertNotIn(fid, visited)
                visited.add(fid)
                f = expected[fid]
                self.assertEqual((min(r[0] for r in rows),max(r[0] for r in rows)),(f[5],f[6]))
                if fid.startswith('G'):
                    gh_years += len(rows)
                    self.assertEqual(len(rows),len({r[0] for r in rows}))
                    self.assertEqual(set(f[8]),{r[1] for r in rows if r[1]})
                    self.assertNotIn('0',f[8])
                else:
                    self.assertTrue(all(len(r)==6 for r in rows))
        self.assertEqual(gh_years,index['ghFacilityYears'])
        self.assertEqual(visited,set(expected))
