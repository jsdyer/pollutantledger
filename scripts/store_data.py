"""Collect into a staging directory and publish only a complete, validated snapshot."""
import csv
import filecmp
import io
import json
import os
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import shutil
import tempfile
from urllib.request import Request, urlopen
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n', encoding='utf-8')


class Sources:
    def __init__(self, folder):
        self.folder = Path(folder)

    def get(self, name, url):
        if os.environ.get('COOLCODE_SOURCE_CACHE'):
            return (Path(os.environ['COOLCODE_SOURCE_CACHE']) / name).resolve(strict=True)
        dest = self.folder / name
        with urlopen(Request(url, headers={'User-Agent': 'CoolCode public-data tools (+https://coolcode.ca/)'}), timeout=240) as response, dest.open('wb') as output:
            shutil.copyfileobj(response, output)
        return dest


@contextmanager
def table(path, encoding='utf-8-sig'):
    if path.suffix == '.zip':
        with zipfile.ZipFile(path) as archive:
            name = next(n for n in archive.namelist() if n.endswith('.csv') and 'MetaData' not in n and 'metadata' not in n.lower())
            with archive.open(name) as raw, io.TextIOWrapper(raw, encoding=encoding, newline='') as stream:
                yield csv.DictReader(stream)
    else:
        with path.open(encoding=encoding, newline='') as stream:
            yield csv.DictReader(stream)


def publish(collect):
    config = json.loads((ROOT / 'web/config.json').read_text())
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        temp = Path(temp)
        stage = temp / 'published'
        stage.mkdir()
        records, period = collect(Sources(temp), config, stage)
        fields = config['columns']
        groups = defaultdict(list)
        for row in records:
            if len(row) != len(fields) or not row[0] or not row[1]:
                raise ValueError(f'Incomplete {fields[0]} record')
            groups[row[1]].append(row)
        if not groups or not period:
            raise ValueError('Empty capture')
        index = []
        for number, (label, rows) in enumerate(sorted(groups.items()), 1):
            filename = f'group-{number}.json'
            dump(stage / filename, rows)
            index.append({'label': label, 'file': filename, 'count': len(rows)})
        target = ROOT / 'web/data'
        checked = datetime.now(timezone.utc).isoformat(timespec='seconds')
        summary = {'groups': index, 'period': period, 'count': sum(g['count'] for g in index)}
        old_index = target / 'index.json'
        if old_index.is_file():
            previous_summary = json.loads(old_index.read_text())
            previous_check = previous_summary.pop('checked_at', '')
            if previous_check[:10] == checked[:10] and previous_summary == summary:
                files = {path.relative_to(stage) for path in stage.rglob('*.json')}
                old_files = {path.relative_to(target) for path in target.rglob('*.json') if path != old_index}
                if files == old_files and all(filecmp.cmp(stage / f, target / f, shallow=False) for f in files):
                    return
        dump(stage / 'index.json', {**summary, 'checked_at': checked})
        previous = temp / 'previous'
        if target.exists():
            target.rename(previous)
        try:
            stage.rename(target)
        except OSError:
            if previous.exists():
                previous.rename(target)
            raise


def histories(stage, groups):
    """Bucket related detail records so one selection needs a single small download."""
    buckets = defaultdict(dict)
    for key, entries in groups.items():
        buckets[sum(map(ord, key)) % 257][key] = entries
    for number, contents in buckets.items():
        dump(stage / 'details' / f'{number}.json', contents)
