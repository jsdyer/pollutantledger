from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'dist')))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        page=browser.new_page(viewport={'width':390,'height':844}); errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto('http://127.0.0.1:'+str(server.server_port))
        expect(page.locator('#rows li').first).to_be_visible(timeout=20000)
        page.locator('#query').fill('zzzz-nonexistent-example')
        page.get_by_role('button',name='Search',exact=True).click()
        expect(page.locator('#status')).to_contain_text('No matches')
        page.get_by_role('button',name='Clear',exact=True).click()
        expect(page.locator('#rows li').first).to_be_visible()
        if page.locator('#rows details').count():
            page.locator('#rows summary').first.click()
            expect(page.locator('#rows details table tbody tr').first).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        (ROOT/'browser-checks').mkdir(exist_ok=True)
        page.screenshot(path=str(ROOT/'browser-checks/mobile.png'))
        page.goto('http://127.0.0.1:'+str(server.server_port)+'/facility-reports/?id=G10001')
        fid='G10001'
        folder=ROOT/'dist/data/facility-reports'
        latest=json.loads((folder/f'{sum(map(ord,fid))%127}.json').read_text())[fid][0]
        expect(page.locator('#matches details table')).to_contain_text(str(latest[2]))
        page.get_by_label('Indicator').select_option(label='CH4 (tonnes)')
        indicators=json.loads((folder/'index.json').read_text())['indicators']
        methane=dict(latest[3]).get(indicators.index('CH4 (tonnes)'), 'Unreported')
        expect(page.locator('#matches details table')).to_contain_text(str(methane))
        page.get_by_role('link',name='NPRI releases for 983',exact=True).click()
        expect(page.locator('#rows li')).to_have_count(1)
        expect(page.locator('#rows li')).to_contain_text('983')
        page.goto('http://127.0.0.1:'+str(server.server_port)+'/facility-reports/?npri=983')
        expect(page.locator('#matches')).to_contain_text('G10001')
        expected={r[0] for r in json.loads((folder/'index.json').read_bytes())['facilities'] if r[0]=='983' or '983' in r[8]}
        displayed={line.split(' · ')[1] for line in page.locator('#matches li > p').all_text_contents()}
        assert displayed==expected,(displayed,expected)
        page.goto('http://127.0.0.1:'+str(server.server_port)+'/results/hamilton-disposals-and-transfers/')
        # Production canonical links are absolute, so open the linked query on the preview origin.
        from urllib.parse import urlsplit
        query=urlsplit(page.get_by_role('link',name='Explore Hamilton disposal and transfer histories').get_attribute('href')).query
        page.goto('http://127.0.0.1:'+str(server.server_port)+'/facility-reports/?'+query)
        facilities=json.loads((folder/'index.json').read_bytes())['facilities']
        matches=sum(r[3].casefold()=='hamilton' and r[4]=='ON' and not r[0].startswith('G') for r in facilities)
        expect(page.locator('#report-status')).to_contain_text(str(matches)+' matching facilities.')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        root='http://127.0.0.1:'+str(server.server_port)
        for width in (320,1200):
            page.set_viewport_size(dict(width=width,height=800))
            page.goto(root+'/map/')
            expect(page.locator('#summary')).to_contain_text('matching facilities')
            expect(page.locator('.group-pin').first).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.locator('.group-pin').first.click()
            page.get_by_text('Browse this group').click()
            expect(page.locator('#near-list li').first).to_be_visible()
            page.locator('#dismiss').click()
            page.route('https://tile.openstreetmap.org/**',lambda route:route.abort())
            page.locator('#streets').check()
            expect(page.locator('#map-note')).to_contain_text('did not load')
            assert page.evaluate("getComputedStyle(document.querySelector('.leaflet-outlines-pane')).zIndex < getComputedStyle(document.querySelector('.leaflet-tile-pane')).zIndex")
            page.locator('#streets').uncheck()
            page.locator('#narrow').fill('sulphur dioxide air')
            assert page.locator('#series option').count()>1
            page.locator('#series').select_option(index=1)
            assert 'medium=' in page.url
            page.goto(root+'/map/?year=2025&province=NS&q=3992')
            expect(page.locator('#list')).to_contain_text('Lingan Generating Station')
            page.get_by_text('Show on map').click()
            popup=page.locator('.leaflet-popup-content')
            expect(popup).to_contain_text('NPRI 3992')
            assert popup.bounding_box()['width']>130
            popup.get_by_text('Release history').click()
            expect(page.locator('#rows details table')).to_contain_text('2025')
            page.goto(root+'/map/?year=2023&province=NS&q=3698')
            expect(page.locator('#list')).to_contain_text('Location withheld')
            expect(page.locator('#summary')).to_contain_text('0 mapped')
            page.locator('#place').fill('zzzz')
            expect(page.locator('#summary')).to_contain_text('No matching reports')
            page.goto(root+'/map/?year=2025&substance=Sulphur+dioxide&medium=Releases+to+Air&unit=tonnes')
            expect(page.locator('.amount-fill').first).to_be_visible()
            page.locator('#year').select_option('2024')
            expect(page.locator('#headline')).to_contain_text('2024')
            page.goto(root+'/map/?year=1800')
            expect(page.locator('#summary')).to_contain_text('unavailable')
        assert not errors,errors
        page.set_viewport_size(dict(width=320,height=820))
        page.goto(root)
        page.locator('.familiar-start a').first.click()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        links = page.locator('.open-history').evaluate_all('(a)=>a.map(n=>n.href)')
        assert links
        page.locator('.familiar-grid a[href*="map/?"]').first.click()
        expect(page.locator('#headline')).to_contain_text('tonnes')
        for url in links:
            page.goto(url)
            expect(page.locator('#rows > li')).to_have_count(1)
            expect(page.locator('#rows details table tbody tr').first).to_be_visible()
        assert not errors,errors
        browser.close()
finally:server.shutdown()
