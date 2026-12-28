"""Derive symbol coverage from a local catalog. No live game access required."""
import os
import json
import re
from collections import defaultdict
from pathlib import Path

from workspace import COMMON
DEFAULT_DB = Path(os.environ.get('ARKHAM_DB',COMMON/'arkham-db/1.0.5'))/'assets/build-data/cards-zh-cn.json'
SYMBOLS = ('skull', 'cultist', 'tablet', 'elder_thing')
ICON = re.compile(r'\[(skull|cultist|tablet|elder_thing)\]', re.I)
ROW = re.compile(r'^\s*(?:<b>)?\[(?:skull|cultist|tablet|elder_thing)\]', re.I|re.M)

def coverage(row):
    # References can group icons or mention another symbol in an effect.
    # A mention vetoes automatic fallback. Never assume absent text means zero.
    sides = [(row.get(name) or '').strip() for name in ('text','back_text')]
    if not all(ROW.search(side) for side in sides):
        return None
    front, back = [frozenset(x.lower() for x in ICON.findall(side)) for side in sides]
    return front if front == back else None

def analyze(rows):
    found = defaultdict(set)
    for row in rows:
        if row.get('type_code')=='scenario' and row.get('code'):
            found[row['code']].add(coverage(row))
    usable = {code:next(iter(options)) for code,options in found.items()
              if len(options)==1 and None not in options}
    missing = {}
    for i,icon in enumerate(SYMBOLS):
        codes = sorted(code for code,faces in usable.items() if icon not in faces)
        if codes:
            missing[i] = codes
    return missing, sorted(found.keys()-usable.keys())

def independent_agendas(path=DEFAULT_DB):
    """Per-group global thresholds exclude contributions from other cards."""
    rows=json.loads(Path(path).read_bytes())['data']['all_card']
    return sorted({'c'+row['code'] for row in rows if row.get('type_code')=='agenda'
                   and '全局毁灭阈值' in (row.get('text') or '')})

def read_index(path=DEFAULT_DB):
    rows = json.loads(Path(path).read_bytes())['data']['all_card']
    missing, skipped = analyze(rows)
    count = len({x['code'] for x in rows if x.get('type_code')=='scenario'})
    if count == len(skipped):
        raise ValueError('No readable double-sided scenario references in catalog')
    return missing, {'catalog':count,'usable':count-len(skipped),'skipped':skipped,
                     'missing':{SYMBOLS[i]:codes for i,codes in missing.items()}}

if __name__=='__main__':
    import sys
    print(json.dumps(read_index(*sys.argv[1:])[1],ensure_ascii=False,indent=2))
