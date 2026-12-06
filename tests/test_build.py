import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build import ROOT,build,match

class PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):build()

    def test_real_examples_are_canonical_and_linked(self):
        cfg=json.loads((ROOT/'web/config.json').read_text())
        urls=[n.text for n in ET.parse(ROOT/'dist/sitemap.xml').findall('./{*}url/{*}loc')]
        base='https://coolcode.ca/'+cfg['id']+'/'
        for page in cfg['pages']:
            path='results/'+page['slug']+'/'
            self.assertIn(base+path,urls)
            html=(ROOT/'dist'/path/'index.html').read_text()
            self.assertIn('rel="canonical" href="'+base+path+'"',html)
            self.assertIn('<tbody><tr>',html)
            self.assertIn(base+path,(ROOT/'dist/index.html').read_text())
        self.assertFalse('{{' in (ROOT/'dist/index.html').read_text())

    def test_familiar_chart_does_not_fill_gaps_or_mix_units(self):
        from familiar import history, chart
        rows = [['2024','X','Air','0','kg'],['2025','X','Air','32','tonnes'],
                ['2025','X','Water','81','kg'],['2022','X','Air','4.5','kg']]
        values = history(rows,2025,'X','Air','kg')
        self.assertEqual([n for _,n in values],[None,4.5,None,0,None])
        self.assertEqual(chart(values).count('No value'),3)
        self.assertIn('<b>0</b>',chart(values))
        with self.assertRaises(ValueError):
            history(rows+rows,2025,'X','Air','kg')

    def test_familiar_gallery_has_evidence_and_joins_sitemap(self):
        page=(ROOT/'dist/familiar/index.html').read_text()
        self.assertIn('class="open-history"',page)
        self.assertIn('NPRI source files',page)
        self.assertIn('/familiar/',(ROOT/'dist/sitemap.xml').read_text())
        self.assertIn('./familiar/',(ROOT/'dist/index.html').read_text())

    def test_shards_cover_the_capture_and_are_nonempty(self):
        data=ROOT/'web/data'; index=json.loads((data/'index.json').read_text())
        self.assertEqual(index['count'],sum(g['count'] for g in index['groups']))
        for group in index['groups']:
            rows=json.loads((data/group['file']).read_text())
            self.assertTrue(rows)
            self.assertTrue(all(row[1]==group['label'] for row in rows))

    def test_map_uses_actual_years_and_quantities(self):
        dist=ROOT/'dist'
        self.assertIn('https://coolcode.ca/pollutantledger/map/',(dist/'sitemap.xml').read_text())
        self.assertIn('Natural Earth',(dist/'map.mjs').read_text())
        index=json.loads((dist/'data/map/index.json').read_bytes())
        self.assertIn('2025',index['years'])
        rows=json.loads((dist/'data/map/2025.json').read_bytes())
        self.assertEqual(len(rows),len({r[0] for r in rows}))
        lingan=next(r for r in rows if r[0]=='3992')
        source=json.loads((dist/f'data/details/{sum(map(ord,"3992"))%257}.json').read_bytes())['3992']
        actual=sorted([*index['series'][i][:2],q,index['series'][i][2]] for i,q in lingan[-1])
        self.assertEqual(actual,sorted(r[1:] for r in source if r[0]=='2025'))
        self.assertIsNotNone(lingan[5])

    def test_dataset_provenance(self):
        from re import search
        page=(ROOT/'dist/index.html').read_text()
        data=json.loads(search(r'<script type="application/ld\+json">(.*?)</script>',page).group(1))
        ds=next(x for x in data['@graph'] if x['@type']=='Dataset')
        self.assertEqual(ds['creator']['@type'],'Organization')
        self.assertTrue(ds['license'].startswith('https://') and ds['isBasedOn'])
