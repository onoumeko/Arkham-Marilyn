import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from test_lilian import start, ghoul, game, play, WARD, inv, asset, dream, enemy, tag, IID

def hosts(b):
    result=[]
    for e in game(b)['gameEntities']['events'].values():
        if e['cardCode']=='c:lilian:091':
            p=e['placement']
            result.append(p['contents'][0] if p['tag']=='AttachedToAsset' else p['contents'])
    return result

class Badge(unittest.TestCase):
    def test_stack_and_ally(self):
        b=play(start('Skull','07031'),WARD+[0])
        holder=dream(game(b))['id']
        self.assertEqual(hosts(b),[holder]*4)
        b=play(b,[0,0,0])
        self.assertCountEqual(hosts(b),[holder]*3+[asset(game(b))['id']])
        b=play(b,[1,0,0])
        self.assertEqual(hosts(b),[holder]*3)
        self.assertNotIn('c:lilian:091',[x['cardCode'] for x in inv(game(b))['discard']])

    def test_enemy(self):
        b=play(ghoul('献身者'),[0,0,1,0,0])
        eid=enemy(game(b))['id']
        self.assertEqual(hosts(b),[eid])
        b['snapshot']['queue'].insert(0,tag('Discard',[IID,tag('InvestigatorSource',IID),tag('EnemyTarget',eid)]))
        b=play(b,[0,0])
        self.assertFalse(hosts(b))
        self.assertNotIn('c:lilian:091',[x['cardCode'] for x in inv(game(b))['discard']])
