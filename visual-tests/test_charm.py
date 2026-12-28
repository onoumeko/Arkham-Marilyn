import sys, unittest
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'tests'))
from test_marilyn import start, game, inv, asset, dream, play, labels, choices, tokens

CHARM='c:marilyn:005'

def prepare(copy=True):
    b=start(card=':marilyn:005')
    g=game(b)
    i=inv(g)
    i['tokens'][-1]=['Resource',9]
    i['remainingActions']=4
    seed(g,{'custom:追随者':2})
    for card in [i['hand'][0]['contents']]+(i['discard'][:1] if copy else []):
        card.update(cardCode='c01018',originalCardCode='c01018')
        g['gameCards'][card['id']]['contents']=card
    return play(b,[3])

from test_marilyn import stock, seed

class Charm(unittest.TestCase):
    def test_reaction_only(self):
        b=prepare()
        self.assertFalse(any(x.get('ability',{}).get('cardCode')==CHARM for x in choices(b)))
        c=play(b,[2])
        self.assertEqual(labels(c),['AbilityLabel','SkipTriggersButton'])
        self.assertEqual(choices(c)[0]['ability']['cardCode'],CHARM)
        for decision,resources,actions in [(0,5,3),(1,3,2)]:
            g=game(play(c,[decision,0]))
            self.assertEqual(tokens(inv(g))['Resource'],resources)
            self.assertEqual(inv(g)['remainingActions'],actions)
            self.assertFalse(asset(g,CHARM)['exhausted'])
            self.assertFalse(g['gameEntities']['effects'])
            self.assertIsNotNone(asset(g,'c01018'))

    def test_wrong_title(self):
        g=game(play(prepare(False),[2]))
        self.assertIsNotNone(asset(g,'c01018'))
        self.assertEqual(tokens(inv(g))['Resource'],3)
        self.assertEqual(inv(g)['remainingActions'],2)

    def test_affordability(self):
        for copy in (True,False):
            for resources,actions in [(2,3),(7,0),(2,0),(1,3)]:
                with self.subTest(copy=copy,resources=resources,actions=actions):
                    b=prepare(copy)
                    i=inv(game(b))
                    i['remainingActions']=actions
                    i['tokens'][-1]=['Resource',resources]
                    b=play(b,[])
                    allowed=copy and resources>=2
                    self.assertEqual('TargetLabel' in labels(b),allowed)
                    if allowed:
                        g=game(play(b,[labels(b).index('TargetLabel'),0]))
                        self.assertEqual(inv(g)['remainingActions'],actions)
                        self.assertEqual(tokens(inv(g)).get('Resource',0),resources-2)
                        self.assertIsNotNone(asset(g,'c01018'))
