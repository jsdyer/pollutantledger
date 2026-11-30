import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import store_data


class RefreshTests(unittest.TestCase):
    def test_same_day_identical_capture_is_stable_and_changed_detail_is_published(self):
        with TemporaryDirectory() as folder, patch.object(store_data, 'ROOT', Path(folder)):
            web = Path(folder) / 'web'
            web.mkdir()
            (web / 'config.json').write_text(json.dumps({'columns': ['id', 'group']}))
            detail = {'days': 2}

            def collect(sources, config, stage):
                store_data.dump(stage / 'details' / 'example.json', detail)
                return [['id', 'Example']], 'published edition'

            store_data.publish(collect)
            index = web / 'data' / 'index.json'
            first = json.loads(index.read_text())
            first['checked_at'] = first['checked_at'][:10] + 'T00:00:00+00:00'
            store_data.dump(index, first)
            store_data.publish(collect)
            self.assertEqual(json.loads(index.read_text()), first)
            detail['days'] = 3
            store_data.publish(collect)
            self.assertEqual(json.loads((web / 'data/details/example.json').read_text()), detail)
