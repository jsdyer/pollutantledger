"""Aggregate only within a facility, year, substance, medium and reported unit."""
from collections import defaultdict
import csv
from decimal import Decimal
from store_data import histories,publish
from facility_reports import collect as collect_facility_reports

def collect(source,config,stage):
    locations={}
    with source.get('geos.csv',config['inputs']['locations']).open(encoding='cp1252',newline='') as stream:
        reader=csv.reader(stream);head=next(reader)
        if 'NPRI ID' not in head[1] or 'City' not in head[6]: raise ValueError('Facility columns changed')
        for r in reader:
            if not r: continue
            if r[1] not in locations or r[0]>locations[r[1]][0]:
                locations[r[1]]=(r[0],r[6],r[11],r[12])
    data=defaultdict(lambda: defaultdict(Decimal)); facilities={};years=set()
    with source.get('releases.csv',config['inputs']['releases']).open(encoding='cp1252',newline='') as stream:
        reader=csv.reader(stream);head=next(reader)
        for index,part in [(0,'Year'),(1,'NPRI'),(9,'Substance'),(11,'Group'),(15,'Quantity'),(16,'Units')]:
            if part not in head[index]: raise ValueError('Release columns changed')
        for r in reader:
            year,identifier=r[:2]
            if not r[15].strip(): continue
            data[identifier][year,r[9],r[11],r[16]]+=Decimal(r[15].replace(',',''))
            years.add(year)
            if identifier not in facilities or year>facilities[identifier][0]: facilities[identifier]=(year,r[2],r[3],r[7],r[5])
    records=[]; history={}
    for identifier,measurements in data.items():
        last,company,name,province,industry=facilities[identifier]
        _,city,lat,lon=locations.get(identifier,('','','',''))
        history[identifier]=[[year,substance,medium,format(quantity.normalize(),'f'),units] for (year,substance,medium,units),quantity in sorted(measurements.items(), key=lambda m:(-int(m[0][0]),*m[0][1:]))]
        pollutants=sorted({substance for _,substance,_,_ in measurements})
        records.append([name or company or 'Facility '+identifier,province or 'Unspecified',city or 'Unspecified',company,identifier,industry,min(k[0] for k in measurements),last,len(pollutants),', '.join(pollutants),lat,lon])
    collect_facility_reports(source,config["inputs"],stage,locations)
    histories(stage,history)
    return sorted(records,key=lambda r:(r[2],r[0])),f'Facility-reported releases, {min(years)}–{max(years)}'

if __name__=='__main__':publish(collect)
