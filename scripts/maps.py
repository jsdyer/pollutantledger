"""Compile one compact file per report year from the checked-in release histories."""
from collections import Counter, defaultdict
from html import escape
import json
from urllib.parse import urlencode


def coordinates(row):
    try:
        lat, lon = map(float, row[10:12])
    except (ValueError, TypeError):
        return None
    if 0 < lat <= 90 and -180 <= lon < 0:
        return [lat, lon]
    return None


def write_maps(dist, rows, config, snap):
    target = dist/'data/map'
    target.mkdir()
    def point(fid):
        return None if fid in config["withheld"] else coordinates(sites[fid])
    sites = {r[4]: r for r in rows}
    if len(sites) != len(rows):
        raise ValueError('Duplicate NPRI ID')
    annual = defaultdict(dict)
    aliases = {}
    for path in sorted((dist/'data/details').glob('*.json')):
        for fid, history in json.loads(path.read_bytes()).items():
            for year, substance, medium, amount, unit in history:
                if not year.isdigit() or len(year) != 4 or fid not in sites:
                    raise ValueError('Unexpected year or facility')
                key = (substance, medium, unit)
                i = aliases.setdefault(key, len(aliases))
                annual[year].setdefault(fid, []).append([i, amount])
    def save(name, data):
        (target/name).write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    years = sorted(annual, reverse=True)
    for year in years:
        records = []
        for fid, values in annual[year].items():
            row = sites[fid]
            if len({i for i, _ in values}) != len(values):
                raise ValueError('Duplicate annual release series')
            records.append([fid, *row[:4], point(fid), values])
        save(year+'.json', records)
    save('index.json', dict(years=years, series=list(aliases), examples=config['mapExamples'], regions=sorted({r[1] for r in rows}), withheld=config['withheld']))
    year = years[0]
    counts = Counter(sites[f][1] for f in annual[year])
    located = sum(point(f) is not None for f in annual[year])
    links = ' '.join(f'<a href="?{escape(urlencode(dict(year=year,province=p)))}">{escape(p)} ({n:,})</a>'
                     for p,n in sorted(counts.items()))
    summary = (f'In {year}, {len(annual[year]):,} facilities had a reported quantity, including reported zeros. '
               f'{located:,} have a usable location in this edition.')
    body = (dist/'annual.html').read_text()
    for token, value in dict(SUMMARY=summary, PROVINCES=links, YEAR=year, CHECKED=snap['checked_at'][:10],
                             FILE=escape(config['inputs']['releases'],quote=True)).items():
        body = body.replace('{{'+token+'}}', value)
    return body
