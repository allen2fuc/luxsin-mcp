import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'static' / 'schemas'


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Duplicate JSON key')
    return dict(pairs)


def load(name):
    return json.loads((ROOT / f'{name}.json').read_text(), object_pairs_hook=unique)


def fields(schema, prefix=''):
    for key, field in schema['properties'].items():
        path = prefix + key
        yield path, field
        if field['type'] == 'array':
            yield from fields(field['items'], path + '[].')


class ProductContract(unittest.TestCase):
    def test_all_products(self):
        enums = load('Enums')
        peq = load('SyncPeq')['syncPeq']
        self.assertEqual(set(enums['models']), {p.stem for p in ROOT.glob('Luxsin-*.json')})
        for model, sections in enums['models'].items():
            schema = load(model)
            self.assertEqual(schema['syncPeq'], peq)
            self.assertIn(model, schema['syncData']['properties']['device']['description'])
            for section in ('syncPeq', 'syncData'):
                labels = {**enums['shared'][section], **sections.get(section, {})}
                props = dict(fields(schema[section]))
                for key, field in props.items():
                    with self.subTest(model=model, section=section, key=key):
                        self.assertTrue(field['description'].strip())
                        self.assertFalse(field.get('readOnly') and field.get('writeOnly'))
                        lo, hi = field.get('minimum', float('-inf')), field.get('maximum', float('inf'))
                        self.assertLessEqual(lo, hi)
                        if 'default' in field:
                            value = field['default']
                            if isinstance(value, (float, int)):
                                self.assertTrue(lo <= value <= hi)
                            self.assertIn(value, field.get('enum', [value]))
                        if 'enum' in field:
                            codes = field['enum'] + field.get('x-readOnlyEnum', [])
                            self.assertEqual(len(codes), len(set(codes)))
                            self.assertCountEqual(codes, [v['value'] for v in labels[key]])
                            for option in labels[key]:
                                self.assertTrue(option['label'].strip())
                                self.assertEqual(option.get('readOnly', False), option['value'] in field.get('x-readOnlyEnum', []))
                        if 'x-display' in field:
                            self.assertGreater(field['x-display']['scale'], 0)
                        for conditions in (field.get('x-effectiveWhen', {}), field.get('x-conflictsWith', {}), *field.get('x-requires', {}).values()):
                            for ref, expected in conditions.items():
                                other = props[key[:-len(key.split('.')[-1])] + ref]
                                for value in expected if isinstance(expected, list) else [expected]:
                                    self.assertIn(value, other['enum'])

    def test_peq_write_and_read_codes(self):
        field = dict(fields(load('SyncPeq')['syncPeq']))['peq[].filters[].type']
        self.assertEqual(field['enum'], list(range(8)))
        self.assertEqual(field['x-readOnlyEnum'], [10])
