import unittest
from test_redlines import extra, choose, ids, bag, game, play, tokens, dream, inv, labels, choices, ROLES

class DrawUntil(unittest.TestCase):
    def check_draw(self, face, mixed=False, prior=0):
        b = extra('11069', face)
        if mixed:
            for tok in bag(game(b))['chaosTokens'][:-1]:
                tok['chaosTokenFace'] = 'Zero'
        if prior:
            dream(game(b))['tokens'] = [['custom:献身者', prior]]
        c = play(b, [2, 0])
        c = play(c, [choose(c, '05158')])
        if 'SkipTriggersButton' in labels(c):
            c = play(c, ['SkipTriggersButton'])
        c = play(c, ['StartSkillTestButton'])
        if not any(x.get('ability', {}).get('cardCode') == 'c11069' for x in choices(c)):
            c = play(c, ['SkipTriggersButton'])
        c = play(c, [choose(c, '11069')])
        self.assertIn('ChaosTokenGroupChoice', labels(c))
        if mixed:
            self.assertGreater(len(bag(game(c))['setAsideChaosTokens']), 1)
        self.assertEqual(tokens(dream(game(c))), tokens(dream(game(b))))
        before = tokens(inv(game(c)))['Resource']
        c = play(c, [0])
        g = game(c)
        self.assertIn('SkillTestApplyResultsButton', labels(c))
        self.assertEqual([x['chaosTokenFace'] for x in g['gameSkillTest']['resolvedChaosTokens']], ['ElderSign'])
        self.assertEqual(tokens(inv(g))['Resource'], before+1)
        expected = tokens(dream(game(b)))
        if face in ROLES:
            expected['custom:'+ROLES[face]] = 1
        if prior == 3:
            expected['custom:绯闻'] = 1
            self.assertTrue(dream(g)['flipped'])
        self.assertEqual(tokens(dream(g)), expected)
        end = play(c, [0])
        self.assertEqual(ids(b), ids(end))
        self.assertFalse(bag(game(end))['setAsideChaosTokens'])

    def test_symbols(self):
        for face in [*ROLES, 'ElderSign']:
            with self.subTest(face=face):
                self.check_draw(face)

    def test_numeric_prefix(self):
        self.check_draw('Tablet', mixed=True)

    def test_fourth(self):
        self.check_draw('Tablet', prior=3)
