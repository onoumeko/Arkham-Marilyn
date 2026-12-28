"""10-66 / 10-67 with 3-197. Use real core choices, including nested answers."""
import json
import unittest
from test_redlines import (fixture, start, game, play, choose, tokens, asset, dream,
                           choices, labels, inv, enemy, ids, bag)
from test_groups import draw

def setup(attack):
    if attack:
        b = json.loads(json.dumps(fixture('marilyn-group')).replace('c05158','c04197'))
        seed(game(b),{})
    else:
        b = json.loads(json.dumps(start()).replace('c05155','c04197').replace('c05158','c11067'))
        asset(game(b),'c11067')['tokens'] = [['Charge',9]]
    for i, tok in enumerate(bag(game(b))['chaosTokens']):
        tok['chaosTokenFace'] = 'Skull' if i < (5 if attack else 6) else 'ElderSign'
    if attack:
        return b
    c = play(b, [])
    return play(c, [choose(c,'11067'), 'StartSkillTestButton', 0])

def groups(c):
    return [x['step']['tokenGroups'][0] for x in choices(c)]

from test_marilyn import stock, seed

class Nested(unittest.TestCase):
    def check_card(self, attack):
        b = setup(attack)
        original = dict(ids(b))
        for charges in (1,2,3):
            paid = draw(b,charges)
            for pos in range(charges+1):
                with self.subTest(charges=charges,position=pos):
                    c = play(paid,['SkipTriggersButton']*pos)
                    c = play(c,[choose(c,'04197')])
                    self.assertEqual(len(groups(c)),3)
                    self.assertEqual([x[0]['chaosTokenFace'] for x in groups(c)],['ElderSign']*3)
                    selected = {x[0]['chaosTokenId'] for x in groups(c)[:2]}
                    c = play(c,[0,0])
                    g = game(c)
                    outer = groups(c)
                    self.assertEqual([len(x) for x in outer],[1]*pos+[2]+[1]*(charges-pos))
                    self.assertEqual({x['chaosTokenId'] for x in outer[pos]},selected)
                    self.assertTrue(all(x['chaosTokenFace']=='ElderSign' for row in outer for x in row))
                    drawn = set(original)-set(dict(ids(c)))
                    self.assertEqual(len(drawn),charges+3)
                    self.assertEqual(stock(g).get('custom:献身者',0),
                                     sum(original[i]=='Skull' for i in drawn))
                    self.assertEqual(tokens(asset(g,'c11066' if attack else 'c11067'))['Charge'],9-charges)
                    for pick in (pos,(pos+1)%len(outer)):
                        end = play(c,[pick,0,0] if attack else [pick,0])
                        if attack:
                            self.assertEqual(tokens(enemy(game(end)))['Damage'],3)
                            end = play(end,[0])
                        else:
                            self.assertEqual(tokens(inv(game(end)))['Clue'],2)
                        self.assertEqual(ids(b),ids(end))
                        self.assertFalse(bag(game(end))['setAsideChaosTokens'])

    def test_attack(self):
        self.check_card(True)

    def test_investigation(self):
        self.check_card(False)

    def test_unmatched_sign(self):
        for attack in (True, False):
            with self.subTest(attack=attack):
                b = setup(attack)
                pool = bag(game(b))['chaosTokens']
                for tok in pool:
                    tok['chaosTokenFace'] = 'Zero'
                # Locate the last outer token in the seeded draw, then replay.
                c = play(draw(b,2),[0,0,0])
                last = groups(c)[-1][0]['chaosTokenId']
                next(x for x in pool if x['chaosTokenId']==last)['chaosTokenFace'] = 'Tablet'
                c = play(draw(b,2),[0,0,0])
                self.assertEqual([[t['chaosTokenFace'] for t in row] for row in groups(c)],
                                 [['Zero','Zero'],['Zero'],['ElderSign']])
                end = play(c,[2,0,0] if attack else [2,0])
                if attack:
                    self.assertEqual(tokens(enemy(game(end)))['Damage'],1)
                else:
                    self.assertEqual(tokens(inv(game(end)))['Clue'],1)
                self.assertEqual(ids(end),ids(b))
