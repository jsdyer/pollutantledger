"""Render searchable inputs, edition summaries and canonical result pages offline."""
from decimal import Decimal
from html import escape
import json
from pathlib import Path
from statistics import median
import shutil
from urllib.parse import urlencode
from xml.etree import ElementTree as ET
from search_metadata import add_search_metadata
from facility_reports import render_pages
from maps import write_maps
from familiar import gallery

ROOT=Path(__file__).resolve().parents[1]
def esc(value):return escape(str(value),quote=True)
def link(url,text):return f'<a href="{esc(url)}">{esc(text)}</a>'
def fmt(value):return f'{value:,}' if isinstance(value,int) else str(value)
def read(path):return json.loads(path.read_bytes())
def match(row,p,c):
    return (not p.get('group') or row[1]==p['group']) and (not p.get('facet') or str(row[c['facetIndex']]).casefold()==p['facet'].casefold()) and all(w in ' '.join(map(str,row)).casefold() for w in p.get('q','').casefold().split()) and (p.get('where') is None or row[p['where'][0]]==p['where'][1])

def highlights(rows,c):
    if not rows: return 'No matching records in this edition.'
    slug=c['id']
    if slug=='billclock':
        parts=[]
        for i,stage in [(6,'first to second reading'),(9,'first reading to royal assent')]:
            values=[r[i] for r in rows if isinstance(r[i],int)]
            if values: parts.append(f'The median from {stage} was {median(values):g} days across {len(values):,} bills with both dates.')
        return ' '.join(parts)
    if slug=='researchgrants':
        year=max(r[2] for r in rows)
        period=[r for r in rows if r[2]==year]
        total=sum(Decimal(r[7]) for r in period)
        return f'In fiscal year {year}, NSERC recorded {len(period):,} expenditures totalling CAD {total:,.2f} for this selection.'
    if slug=='pollutantledger':
        return f'{len(rows):,} facilities have reported releases in this selection. Their earliest release year is {min(r[6] for r in rows)} and their latest is {max(r[7] for r in rows)}.'
    if slug=='saraatlas':
        return f'This selection contains {len(rows):,} Schedule 1 entries, including separately listed populations. {sum(bool(r[6]) for r in rows):,} have a dated assessment matched in the Parks Canada export.'
    if slug=='consultationwatch':
        dates=sorted(r[4] for r in rows if r[4])
        if rows[0][1]=='Accepting input' and all(r[1]=='Accepting input' for r in rows) and dates:return f'{len(rows):,} consultations are accepting input in this capture. The earliest stated deadline is {dates[0]}.'
        return f'{len(rows):,} register entries match. Departments marked {sum(r[6]=="Recorded as published" for r in rows):,} of these as having a published report.'
    if slug=='terminalpulse':
        return ' '.join(f'{r[1]} in {r[3]}: {fmt(r[4])}. Change from the comparable 2019 period: {r[6] or "unavailable"}.' for r in rows[:2])
    return f'{len(rows):,} district results match across {len({r[1] for r in rows})} election editions. Candidate totals and the winning margin refer to each edition’s boundaries.'

def build(root=ROOT):
    web=root/'web'; c=read(web/'config.json');tool=read(root/'tool.json'); snap=read(web/'data/index.json')
    dist=root/'dist'
    if dist.is_symlink():raise ValueError('Unsafe output path')
    if dist.exists():shutil.rmtree(dist)
    shutil.copytree(web,dist)
    allrows=[]
    for group in snap['groups']:
        rows=read(web/'data'/group['file'])
        if len(rows)!=group['count'] or any(r[1]!=group['label'] for r in rows):raise ValueError('Group count or key mismatch')
        allrows.extend(rows)
    if len(allrows)!=snap['count'] or not allrows:raise ValueError('Incomplete snapshot')
    base='https://coolcode.ca'+tool['url'];paths=[]
    def render(route,title,desc,body):
        paths.append(route); prefix='../'*route.count('/') or './'; target=dist/route;target.mkdir(exist_ok=True,parents=True)
        sources=' · '.join(link(url,label) for label,url in c['sources'])
        related=' · '.join(link(url,label) for label,url in c['related'])
        shell=(web/'page.html').read_text()
        edition=snap['period']
        if route in ('facility-reports/','results/alma-greenhouse-gas-history/','results/hamilton-disposals-and-transfers/'):
            periods=read(web/'data/facility-reports/index.json')['periods']
            ranges=', '.join(f'{k} {v[0]}–{v[1]}' for k,v in periods.items() if k!='ghgrp')
            edition=f'NPRI {ranges}. GHGRP {periods["ghgrp"][0]}–{periods["ghgrp"][1]}'
        for token,value in {'TITLE':esc(title),'DESCRIPTION':esc(desc),'CSS':prefix+'style.css?v=familiar','NAME':esc(c['name']),'TOOL':base,'BODY':body,'SOURCES':sources,'NOTE':esc(c['note']),'RELATED':related,'SLUG':tool['id'],'EDITION':esc(edition)+' · Source checked '+esc(snap['checked_at'][:10]),'SOURCE_REPO':esc(tool['source'])}.items():
            shell=shell.replace('{{'+token+'}}',value)
        if route in ('', 'map/'):
            shell = shell.replace('{{MAP}}', (web/'map-panel.html').read_text())
            shell = shell.replace('</head>', f'<link rel="stylesheet" href="{prefix}vendor/leaflet.css"><link rel="stylesheet" href="{prefix}map.css"><script src="{prefix}vendor/leaflet.js" defer></script></head>')
        shell = shell.replace('<nav><a href=', f'<nav><a href="{prefix}map/">Map by year</a><a href=', 1)
        if route:
            shell=shell.replace('</head>','<link rel="canonical" href="'+base+route+'"></head>')
        else:
            dataset={'@type':'Dataset','@id':base+'#dataset','name':tool['dataset']['title'],
                     'description':c['description']+' '+snap['period'],'url':base+'#sources',
                     'creator':{'@type':'Organization','name':c['creator']},'license':c['license'],
                     'isBasedOn':[url for _,url in c['sources']]}
            shell=add_search_metadata(shell,tool,category='ReferenceApplication',datasets=[dataset])
        (target/'index.html').write_text(shell)
    def links():
        return '<ul class="pages">'+''.join('<li>'+link(base+'results/'+p['slug']+'/',p['title'])+'</li>' for p in c['pages'])+'</ul>'
    listings=[]
    for p in c['pages']:
        selected=[r for r in allrows if match(r,p,c)]
        if not selected:raise ValueError('Empty example: '+p['slug'])
        intro=highlights(selected,c)
        query={k:p[k] for k in ['group','facet','q'] if p.get(k)}
        if p.get('where'):query['extra']=p['where'][1]
        if p.get('facet') and selected:query['facet']=selected[0][c['facetIndex']]
        url=base+('?'+urlencode(query) if query else '')
        columns=[0]+[i for i in c['show'] if i and i not in [10,11] and i!=c.get('detailFile')][:6]
        table='<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(c['columns'][i])+'</th>' for i in columns)+'</tr></thead><tbody>'
        for row in selected[:25]:
            table+='<tr>'+''.join('<td>'+esc(fmt(row[i]) if row[i] not in ('',None) else '—')+'</td>' for i in columns)+'</tr>'
        table+='</tbody></table></div>'
        render('results/'+p['slug']+'/',p['title'],intro or c['description'],'<h1>'+esc(p['title'])+'</h1><p class="intro">'+esc(intro)+'</p><p>'+link(url,'Explore these records')+'</p><p>Showing '+str(min(len(selected),25))+' of '+fmt(len(selected))+' matching records.</p>'+table+'<p>'+link(base+'results/','Browse all saved results')+'</p>')
        listings.append((p,intro))
    reports_path='data/facility-reports'
    gh_npri_ids={key for f in read(web/reports_path/'index.json')['facilities'] for key in f[8]}
    release_groups={row[4]:row[1] for row in allrows if row[4] in gh_npri_ids}
    (dist/reports_path/'release-links.json').write_text(json.dumps(release_groups,separators=(',',':')))
    more_results=render_pages(web/'data',render,base,esc,link)
    directory='<h1>'+esc(c['directoryTitle'])+'</h1>'+''.join('<section><h2>'+link(base+'results/'+p['slug']+'/',p['title'])+'</h2><p>'+esc(intro)+'</p></section>' for p,intro in listings)
    title, intro, cards, quick = gallery(web,allrows,c['sources'][0][1])
    render('familiar/',title,intro,cards)
    directory=directory.replace('</h1>','</h1><p>'+link(base+'familiar/',title)+'</p>',1)
    render('results/',c['directoryTitle'],c['description'],directory+more_results)
    body=(web/'search.html').read_text().replace('<!-- familiar -->',quick)
    for token,value in {'HEADING':esc(c['name']),'DESCRIPTION':esc(c['description']),'GROUP':esc(c['columns'][1]),'FACET':esc(c['columns'][c['facetIndex']]),'EXAMPLE':esc(c['example']),'RESULTS':links()+more_results,'TOTAL':fmt(snap['count']),'SNAP':esc(snap['period'])}.items():body=body.replace('{{'+token+'}}',value)
    body=body.replace('<!-- extra-control -->', '<label>'+esc(c['columns'][c['extraFacet']])+'<select id="extra"></select></label>' if 'extraFacet' in c else '')
    body=body.replace('<!-- distance-control -->', (web/'distance.html').read_text() if (web/'distance.html').is_file() else '')
    render('map/', 'Map Canadian industrial pollutant releases by year and substance',
           'Explore NPRI facilities on a map of Canada. Compare reported quantities by year, province, substance, release category and unit.',
           write_maps(dist,allrows,c,snap))
    render('',c['searchTitle'],c['description'],body)
    for name in ['page.html','search.html','report-search.html','annual.html','map-panel.html']:(dist/name).unlink()
    xml=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in sorted(paths):ET.SubElement(ET.SubElement(xml,'url'),'loc').text=base+path
    ET.ElementTree(xml).write(dist/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    (dist/'.nojekyll').touch()

if __name__=='__main__':build()
