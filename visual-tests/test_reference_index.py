import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reference_index import analyze

def scenario(front, back=None):
    return dict(type_code='scenario', code='99999', text=front,
                back_text=front if back is None else back)

class ReferenceIndex(unittest.TestCase):
    def test_new_reference(self):
        front = '[skull][cultist]: 0\n[elder_thing]: -2'
        self.assertEqual(analyze([scenario(front, front.replace('-2','-3'))]), ({2:['99999']}, []))
        self.assertEqual(analyze([scenario(front+'\n[tablet]: 0')]), ({}, []))

    def test_ambiguous(self):
        for rows in ([scenario('[skull]', '')], [scenario('no symbols')],
                     [scenario('[skull]', '[tablet]')],
                     [scenario('[skull]'), scenario('[tablet]')]):
            self.assertEqual(analyze(rows), ({}, ['99999']))

    def test_mentions_and_non_scenarios(self):
        row = scenario('[tablet]: reveal [elder_thing] again')
        self.assertEqual(analyze([row,dict(row,type_code='asset',text='')]),
                         ({0:['99999'],1:['99999']}, []))
