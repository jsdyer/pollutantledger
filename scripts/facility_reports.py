"""Keep waste-management routes and greenhouse-gas facility reports in their original units."""
from collections import defaultdict
import csv
from decimal import Decimal
import json
from pathlib import Path
from store_data import dump

REPORTS = 'facility-reports'
ALMA = 'results/alma-greenhouse-gas-history/'
HAMILTON = 'results/hamilton-disposals-and-transfers/'
PROVINCES = dict(zip(
    ['Alberta','British Columbia','Manitoba','New Brunswick','Newfoundland and Labrador','Nova Scotia','Northwest Territories','Nunavut','Ontario','Prince Edward Island','Quebec','Saskatchewan','Yukon'],
    ['AB','BC','MB','NB','NL','NS','NT','NU','ON','PE','QC','SK','YT']))


def number(raw):
    amount = Decimal(raw.replace(',', ''))
    if not amount.is_finite():
        raise ValueError('Non-finite source quantity')
    return format(amount.normalize(),'f')


def collect(source, inputs, stage, locations):
    labels, npri, latest = {}, defaultdict(dict), {}
    def code(text):
        return labels.setdefault(text,len(labels))
    years = defaultdict(set)
    for series in ('disposals','transfers'):
        with source.get(series+'.csv',inputs[series]).open(encoding='cp1252',newline='') as stream:
            reader = csv.reader(stream)
            header = next(reader)
            for i, name in [(0,'Reporting_Year'),(1,'NPRI_ID'),(9,'Substance'),(11,'Group'),(13,'Category'),(15,'Quantity'),(16,'Units')]:
                if not header[i].startswith(name):
                    raise ValueError('Unexpected NPRI route file schema')
            accepted=0
            for row in reader:
                if not row or not row[15].strip():
                    continue
                year, fid = int(row[0]), row[1]
                if not fid.isdigit() or not all(row[i].strip() for i in (9,11,13,16)):
                    raise ValueError('Incomplete NPRI route')
                key = year,code(row[9]),code(row[11]),code(row[13]),code(row[16])
                history = npri[fid]
                history[key] = history.get(key, Decimal(0))+Decimal(number(row[15]))
                if fid not in latest or year>latest[fid][0]:
                    latest[fid] = year,row[3] or row[2],row[2],row[7]
                years[series].add(year)
                accepted+=1
            if accepted<10000:
                raise ValueError('Incomplete NPRI route source')

    gh, gh_names, gh_links = defaultdict(dict), {}, defaultdict(set)
    with source.get('ghgrp.csv',inputs['ghgrp']).open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.reader(stream)
        header=next(reader)
        for i,part in [(0,'GHGRP ID'),(1,'Reference Year'),(2,'Facility Name'),(9,'Facility NPRI ID'),(26,'CO2 (tonnes)'),(76,'Total Emissions (tonnes CO2e)')]:
            if not header[i].startswith(part):
                raise ValueError('Unexpected GHGRP gas file schema')
        # Each indicator retains its source unit. ECCC supplies the total separately.
        indicators=[h.split(' / ')[0].split(' (')[0] + (' (tonnes CO₂e)' if 'tonnes CO2e' in h else ' (tonnes)') for h in header[26:76]]
        if len(set(indicators)) != len(indicators):
            raise ValueError('Ambiguous gas column labels')
        for row in reader:
            if not row:
                continue
            gid, yr = row[0],int(row[1])
            if not gid.startswith('G') or yr in gh[gid]:
                raise ValueError('Invalid or duplicate GHGRP facility-year')
            npri_id = row[9] if row[9].isdigit() and int(row[9])>0 else ''
            if npri_id:
                gh_links[gid].add(npri_id)
            amounts = [[i,number(raw)] for i,raw in enumerate(row[26:76]) if raw.strip()]
            gh[gid][yr] = [yr,npri_id,number(row[76]) if row[76].strip() else None,amounts]
            if gid not in gh_names or yr>gh_names[gid][0]:
                gh_names[gid]=(yr,row[2],row[13],row[4],PROVINCES.get(row[5],row[5]))
            years['ghgrp'].add(yr)
    if sum(len(x) for x in gh.values())<15000:
        raise ValueError('Incomplete GHGRP source')
    facilities, shards = [],defaultdict(dict)
    def add(record, history):
        key=record[0]
        facilities.append(record)
        shards[sum(map(ord,key))%127][key]=history
    for fid,history in npri.items():
        last,name,company,province=latest[fid]
        _,city,_,_=locations.get(fid,('','','',''))
        rows=[[*key,number(str(amount))] for key,amount in sorted(history.items(), key=lambda kv:(-kv[0][0],*kv[0][1:]))]
        add([fid,name,company,city,province,min(r[0] for r in rows),last,sorted({r[1] for r in rows}),[]],rows)
    for gid,history in gh.items():
        last,name,company,city,province=gh_names[gid]
        add([gid,name,company,city,province,min(history),last,[],sorted(gh_links[gid])],
            [history[yr] for yr in sorted(history,reverse=True)])
    dest=stage/REPORTS
    for bucket,values in shards.items():
        dump(dest/f'{bucket}.json',values)
    index=dict(labels=list(labels),indicators=indicators,facilities=sorted(facilities,key=lambda f:(f[4],f[3].lower(),f[1].lower(),f[0])),
               periods={k:[min(s),max(s)] for k,s in years.items()},
               npriFacilities=len(npri),ghFacilities=len(gh),ghFacilityYears=sum(len(x) for x in gh.values()))
    dump(dest/'index.json',index)


def render_pages(data,render,base,esc,link):
    folder=data/REPORTS
    index=json.loads((folder/'index.json').read_bytes())
    def history(key):
        return json.loads((folder/f'{sum(map(ord,key))%127}.json').read_bytes())[key]
    def table(headers,rows):
        return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    alma=history('G10001')
    titles=[(ALMA,'Division Alma greenhouse gas emissions by year'),(HAMILTON,'Hamilton industrial disposals and transfers')]
    description=f"ECCC reports {len(alma)} facility-years for Division Alma. The most recent is {alma[0][0]}, with {Decimal(alma[0][2]):,} tonnes CO₂e in total reported emissions."
    render(ALMA,titles[0][1],description,'<h1>'+titles[0][1]+'</h1><p>'+esc(description)+'</p><p>'+link(base+REPORTS+'/?id=G10001','Explore gas-by-gas reports for G10001')+'</p>'+table(['Year','Total emissions (tonnes CO₂e, excluding CO₂ from biomass combustion)','NPRI ID in this year’s filing'],[(r[0],r[2] or 'Unreported',r[1] or 'Unreported') for r in alma])+'<p>Only a positive NPRI identifier in the same annual GHGRP report establishes a cross-reference. A blank year or identifier remains unknown.</p>')
    selected=[f for f in index['facilities'] if f[3].casefold()=='hamilton' and f[4]=='ON' and not f[0].startswith('G')]
    year=max(f[6] for f in selected)
    reported=[f for f in selected if f[6]==year]
    sample=[]
    for f in reported:
        for r in history(f[0]):
            if r[0]==year and Decimal(r[5])>0:
                sample.append([f[1],index['labels'][r[1]],index['labels'][r[2]],index['labels'][r[3]],r[5],index['labels'][r[4]]])
                break
    description=f'{len(reported)} Hamilton, Ontario facilities have at least one numeric NPRI disposal or transfer entry for {year}. The full archive includes {len(selected)} local facilities across all covered years.'
    render(HAMILTON,titles[1][1],description,'<h1>'+titles[1][1]+'</h1><p>'+esc(description)+'</p><p>'+link(base+REPORTS+'/?city=Hamilton&province=ON&program=npri','Explore Hamilton disposal and transfer histories')+'</p><h2>Selected positive quantities for '+str(year)+'</h2><p>One reported substance and route per facility with a positive entry, up to 25 facilities. Quantities refer to the reporting facility’s activity. The city of the reporting facility need not be the disposal destination.</p>'+table(['Facility','Substance','Management group','Route','Amount','Unit'],sample[:25]))
    n,d=index['periods']['disposals'];a,b=index['periods']['transfers'];g,h=index['periods']['ghgrp']
    intro=f"{index['npriFacilities']:,} NPRI facilities have quantified disposal or transfer routes. Disposal records span {n}–{d} and transfer records span {a}–{b}. The GHGRP series contains {index['ghFacilityYears']:,} annual reports from {index['ghFacilities']:,} facilities, {g}–{h}."
    content='<h1>Facility disposals, transfers and greenhouse gas reports</h1><p class="intro">'+esc(intro)+'</p><p>'+link(base,'Search releases to air, water and land')+'</p>'+ (Path(__file__).resolve().parents[1]/'web/report-search.html').read_text()
    saved='<ul>'+''.join('<li>'+link(base+p,t)+'</li>' for p,t in titles)+'</ul>'
    render(REPORTS+'/','Canadian industrial waste transfers and greenhouse gas emissions',intro,content+'<h2>Saved facility results</h2>'+saved)
    return saved
