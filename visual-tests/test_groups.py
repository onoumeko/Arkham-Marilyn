import sys, unittest
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'tests'))
from test_marilyn import game, bag, play, dream, enemy, choices, tokens, fixture

def draw(b,charges=2):
    cost=next(iter(game(b)['gameQuestion'].values()))['question']['paymentAmountChoices'][0]
    return play(b,[{'tag':'PaymentAmountsAnswer','contents':{'amounts':{cost['choiceId']:charges}}}])

def shown(c):
    return [x['step']['tokenGroups'][0][0]['chaosTokenFace'] for x in choices(c)]

def inventory(b):
    return sorted((x['chaosTokenId'],x['chaosTokenFace']) for x in bag(game(b))['chaosTokens'])

class GroupDraw(unittest.TestCase):
    def test_effective_faces(self):
        b=fixture('marilyn-group')
        c=draw(b)
        self.assertEqual(shown(c),['ElderSign','AutoFail','ElderSign'])
        self.assertEqual(tokens(dream(game(c)))['custom:告密者'],1)
        for index in (0,2):
            g=game(play(c,[index,0,0]))
            self.assertEqual(tokens(enemy(g))['Damage'],3)
            self.assertEqual(tokens(dream(g))['custom:告密者'],1)
        for path in [[0,0,1],[2,0,1],[1,0],[0,0,0,0],[2,0,0,0]]:
            with self.subTest(path=path):
                a=play(c,path)
                self.assertEqual(inventory(a),inventory(b))
                self.assertFalse(bag(game(a))['setAsideChaosTokens'])

    def test_threshold(self):
        for count in [1,2,3]:
            b=fixture('marilyn-group')
            for x in bag(game(b))['chaosTokens']:
                x['chaosTokenFace']='Skull'
            c=draw(b,count)
            self.assertEqual(shown(c),['ElderSign']*2+['Skull']*(count-1))
            d=dream(game(c))
            self.assertTrue(d['flipped'])
            self.assertEqual(tokens(d)['custom:绯闻'],1)
            self.assertEqual(tokens(d)['custom:献身者'],3)
            self.assertEqual(inventory(play(c,[0,0,1])),inventory(b))

    def test_back_or_no_symbols(self):
        for back in [True,False]:
            b=fixture('marilyn-group')
            if back:
                dream(game(b)).update(flipped=True,tokens=[['custom:绯闻',1]])
            else:
                for x in bag(game(b))['chaosTokens']:x['chaosTokenFace']='Zero'
            c=draw(b)
            self.assertEqual(shown(c),['ElderSign','AutoFail','Tablet'] if back else ['Zero']*3)
            self.assertEqual(tokens(dream(game(c))),tokens(dream(game(b))))
