"""Show five calendar years for a reviewed release line at a named facility."""
from decimal import Decimal
from html import escape as h
import json
from urllib.parse import urlencode


def history(rows, last, substance, medium, unit):
    points = {}
    for year, chemical, route, value, measure in rows:
        if (chemical, route, measure) != (substance, medium, unit):
            continue
        year = int(year)
        if year in points:
            raise ValueError('Duplicate release line')
        points[year] = Decimal(value) if value is not None else None
    if not points:
        return []
    return [(y, points.get(y)) for y in range(last-4, last+1)]


def chart(values):
    high = max([abs(n) for _,n in values if n is not None] or [0])
    items = []
    for year, amount in values:
        if amount is None:
            items.append(f'<li><span>{year}</span><span class="missing">No value</span></li>')
            continue
        width = abs(amount)*100/high if high else 0
        items.append(f'<li><span>{year}</span><i aria-hidden="true" style="width:{width:.3f}%"></i><b>{amount:,f}</b></li>')
    return '<ol class="annual-lines">'+''.join(items)+'</ol>'


def gallery(web, rows, source):
    by_id = {r[4]:r for r in rows}
    last = max(int(r[7]) for r in rows if r[7])
    picks = json.loads((web/'familiar.json').read_text())
    if len({p[0] for p in picks}) != len(picks):
        raise ValueError('Duplicate gallery anchor')
    cards, jumps, preview = [], [], []
    for slug, key, name, story, substance, medium, unit in picks:
        row = by_id.get(key)
        if not row:
            continue
        bucket = sum(map(ord,key)) % 257
        records = json.loads((web/f'data/details/{bucket}.json').read_bytes())[key]
        values = history(records,last,substance,medium,unit)
        if not values or all(v is None for _,v in values):
            continue
        target = '../?'+urlencode(dict(group=row[1],npri=key))+'#matching'
        comparison = '../map/?'+urlencode(dict(year=max(y for y,v in values if v is not None),
                                                 substance=substance,medium=medium,unit=unit))
        jumps.append(f'<a href="#{h(slug)}">{h(name)}</a>')
        if len(preview)<3:
            preview.append(f'<a href="./familiar/#{h(slug)}">{h(name)}</a>')
        cards.append(f"""<article id="{h(slug)}"><small>{h(row[2].strip())} · {h(row[1])} · NPRI {h(key)}</small>
        <h2>{h(name)}</h2><p>{h(story)}</p>
        <strong>{h(substance)}</strong><span>{h(medium)} · {h(unit)}</span>
        {chart(values)}
        <small>Each chart uses its own scale. The longest bar is the largest reported amount here.</small>
        <p>{h(row[0])} · {h(row[3])}</p>
        <a class="open-history" href="{h(target)}">See the full facility history →</a>
        <p><a href="{h(comparison)}">Map the same release across Canada</a> · <a href="{h(source)}">NPRI source files ↗</a></p></article>""")
    title = 'What do familiar Canadian facilities report releasing?'
    intro = 'Explore airports, food and drink plants, factories, utilities and refineries through five years of reported releases.'
    menu = ' · '.join(jumps)
    body = f"""<h1>{title}</h1><p class="intro">{intro}</p>
    <p>Each example follows one substance or category at one reporting site from {last-4} through {last}.
    The amounts describe releases during the year. They tell you neither how much reached a person nor whether the site broke a rule.
    A facility report also cannot tell you what is in a product. A blank year means the selected line has no value in this edition.</p>
    <p>For the original figures, use the National Pollutant Release Inventory files below. Match the NPRI number, year,
    substance, release category and unit. The map opens the latest year with a value for that line. Names and locations use the latest facility record.</p>
    <p>{menu}</p><div class="familiar-grid">{''.join(cards)}</div>"""
    home = ('<div class="familiar-start"><strong><a href="./familiar/">Explore '+str(len(cards))+
            ' familiar facilities →</a></strong> '+''.join(preview)+'</div>') if cards else ''
    return title, intro, body, home
