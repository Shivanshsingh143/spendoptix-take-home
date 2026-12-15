"""Simple checks on the cleaned data. Run from the project folder: python3 tests/check_data.py"""
import csv, json
raw = list(csv.DictReader(open('data/raw.csv', encoding='utf-8')))
props = json.load(open('data/properties.json', encoding='utf-8'))['props']

# 1. Every CSV row is used exactly once, with its price and users unchanged
rows = sorted(line['row'] for p in props for line in p['lines'])
assert rows == list(range(2, 32)), 'a CSV row is missing or used twice'
for p in props:
    for line in p['lines']:
        r = raw[line['row'] - 2]
        assert (line['src'], line['type'], line['cpm'], line['users']) == (r['property_name'], r['type'], int(r['cpm_inr']), int(r['monthly_users']))
        assert 0 < line['floor'] <= line['cpm'], p['n'] + ': floor is above CPM'
    # 2. Total users is the larger row, never the sum
    assert p['users'] == max(line['users'] for line in p['lines'])
    # 3. Splits add to 100 and nothing is negative
    for key in ('gender', 'age', 'inc'):
        assert sum(p[key]) == 100 and min(p[key]) >= 0, p['n'] + ': ' + key
    # 4. Every field says if it is known or estimated, how, and with what confidence
    assert len(p['f']) == 14
    for f in p['f'].values():
        assert f['st'] in ('Known', 'Estimated') and f['cf'] in ('High', 'Medium', 'Low') and f['m']
    # 5. Reach is never zero, even for the smallest group
    small = min(p['metros'].values()) * min(p['gender']) * min(p['age']) * min(p['inc']) / 1e6
    assert p['users'] * small > 0, p['n'] + ': zero reach'
# 6. No two properties share the same audience
assert len({tuple(p['gender'] + p['age'] + p['inc']) for p in props}) == len(props)
# 7. Language checks from the brief
by = {p['id']: p for p in props}
for lang in ('Tamil', 'Telugu', 'Hindi', 'English'):
    assert lang in by['jiohotstar']['main']
print('All data checks passed:', len(raw), 'rows,', len(props), 'properties')
