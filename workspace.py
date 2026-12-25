"""Resolve shared tools in the DIY workspace or in the public source tree."""
from pathlib import Path
import sys

PROJECT = Path(__file__).resolve().parent
COMMON = PROJECT / 'common'
if not (COMMON / 'mod-sdk').is_dir():
    COMMON = PROJECT.parents[1] / 'common'
for folder in ('mod-sdk', 'mod-art', 'mod-tests'):
    path = str(COMMON / folder)
    if path not in sys.path:
        sys.path.insert(0, path)
