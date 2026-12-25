import copy
import sys
import unittest
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'tests'))
from test_marilyn import start, game, inv, play, labels, tokens, dream

class Scandal(unittest.TestCase):
    def test_loss_is_partial_and_rechecked(self):
        base=play(start('Cultist'),[5,1,1,1,1,0])
        pay='$mod.marilyn.pay'
        fear='$mod.marilyn.fear'
        for n,decisions,loss,horror in [(0,'',0,4),(1,'p',1,3),(2,'p',2,3),
                (3,'pp',3,2),(4,'pp',4,2),(8,'pppp',8,0),(3,'fpp',3,2),(9,'ffff',0,4)]:
            with self.subTest(resources=n,choices=decisions):
                b=copy.deepcopy(base)
                i=inv(game(b))
                i['tokens']=[x for x in i['tokens'] if x[0]!='Resource']+([['Resource',n]] if n else [])
                self.assertTrue(dream(game(b))['flipped'])
                b=play(b,['EndTurnButton',0])
                for decision in decisions:
                    self.assertEqual(labels(b),[fear,pay])
                    b=play(b,[pay if decision=='p' else fear])
                    if decision=='f':b=play(b,['ComponentLabel'])
                for _ in range(4-len(decisions)):
                    self.assertEqual(labels(b),['ComponentLabel'])
                    b=play(b,[0])
                state=tokens(inv(game(b)))
                self.assertEqual(state.get('Resource',0),n-loss)
                self.assertEqual(state['Horror'],1+horror)
                self.assertEqual(state['Damage'],1)
                self.assertNotIn(pay,labels(b))
