"""Headless common draw stress suite. play() reimports snapshots at every boundary."""
import json
import unittest
from test_nested import setup, groups
from test_groups import draw
from test_redlines import (start, bag, asset, choose, dream, inv, game, tokens,
                           play, labels, ids, events)

def layered():
    b = json.loads(json.dumps(setup(True)).replace('c08125','c01071'))
    asset(game(b),'c01071')['tokens']=[['Charge',4]]
    return b

class Stress(unittest.TestCase):
    def finish(self,b,c):
        for _ in range(12):
            if not game(c)['gameSkillTest']:break
            c=play(c,[0])
        self.assertIsNone(game(c)['gameSkillTest'])
        self.assertEqual(ids(b),ids(c))
        self.assertFalse(bag(game(c))['setAsideChaosTokens'])
        # The native runtime retains empty SkillTestSource keys and writes
        # later selections into existing keys. See the independent control probe.
        inherited=[s for s,_ in bag(game(b))['pendingRequests']]
        for source,payload in bag(game(c))['pendingRequests']:
            if source not in inherited:
                self.assertEqual(source['tag'],'SkillTestSource')
                self.assertEqual(payload,[])
        m=dream(game(c))['metaMap']
        for k in ('originalDraw','cursor','building','groupSource','physical','virtual',
                  'marilynItem','marilynPublish','marilynInsert','marilynFold','previous'):
            self.assertFalse(m.get(k),k)

    def test_multiple_reactions(self):
        for acts in [(0,1),(1,3),(0,3),(0,4),(0,1,2),(0,1,2,3,4)]:
            for end in (0,-1):
                with self.subTest(acts=acts,end=end):
                    b=layered()
                    c=draw(b,2)
                    for i in range(14):
                        if 'SkipTriggersButton' not in labels(c):break
                        c=play(c,[0 if i in acts else 'SkipTriggersButton'])
                    # Repeat from the exact same serialized choice, like undo/replay.
                    again=play(json.loads(json.dumps(c)),[0])
                    self.assertEqual(groups(again),groups(play(c,[0])))
                    widths=[]
                    for j in range(12):
                        if 'ChaosTokenGroupChoice' not in labels(c):break
                        rows=groups(c)
                        self.assertTrue(all(t['chaosTokenFace']=='ElderSign' for row in rows for t in row))
                        widths.append([len(row) for row in rows])
                        c=play(c,[end % len(rows)])
                    self.assertEqual(len(widths),len(acts)+2)
                    self.assertEqual(widths[-1],[1]*acts[0]+[2]+[1]*(2-acts[0]))
                    self.assertIn('SkillTestApplyResultsButton',labels(c))
                    drawn=set(dict(ids(b)))-set(dict(ids(c)))
                    self.assertEqual(len(drawn),4+len(acts))
                    self.assertEqual(tokens(dream(game(c))).get('custom:献身者',0),
                                     sum(dict(ids(b))[i]=='Skull' for i in drawn))
                    self.finish(b,c)

    def test_draw_until_nested(self):
        for pos in range(3):
            for numeric in (0,13):
                with self.subTest(pos=pos,numeric=numeric):
                    b=json.loads(json.dumps(setup(True)).replace('c04197','c11069'))
                    for i,t in enumerate(bag(game(b))['chaosTokens']):
                        t['chaosTokenFace']='Zero' if i<numeric else 'Tablet'
                    c=play(draw(b,2),['SkipTriggersButton']*pos+[0])
                    selected=groups(c)[0][0]['chaosTokenId']
                    c=play(c,[0])
                    rows=groups(c)
                    self.assertEqual(len(rows),3)
                    self.assertEqual(rows[pos][0]['chaosTokenId'],selected)
                    self.assertEqual(rows[pos][0]['chaosTokenFace'],'ElderSign')
                    self.assertEqual(tokens(dream(game(c)))['custom:告密者'],
                                     sum(row[0]['chaosTokenFace']=='ElderSign' for row in rows))
                    self.finish(b,play(c,[pos]))

    def test_cancel_redraw(self):
        b=start('Tablet','09049')
        inv(game(b))['tokens'].append(['Clue',1])
        c=play(b,[])
        c=play(c,[choose(c,'05158'),1,'StartSkillTestButton'])
        for path,count in [(['SkipTriggersButton'],1),([choose(c,'09049')],2)]:
            a=play(c,path)
            self.assertIn('SkillTestApplyResultsButton',labels(a))
            self.assertEqual(tokens(dream(game(a)))['custom:告密者'],count)
            self.assertEqual([x['chaosTokenFace'] for x in game(a)['gameSkillTest']['resolvedChaosTokens']],['ElderSign'])
            self.finish(b,a)

    def test_chain(self):
        for face in ('BlessToken','CurseToken','FrostToken'):
            with self.subTest(face=face):
                b=start('Tablet')
                pool=bag(game(b))
                pool['chaosTokens'][0]['chaosTokenFace']=face
                pool['forceDraw']=[face,'Tablet']
                a=play(b,[6,'StartSkillTestButton'])
                self.assertEqual(tokens(dream(game(a)))['custom:告密者'],1)
                self.assertEqual([x['chaosTokenFace'] for x in game(a)['gameSkillTest']['resolvedChaosTokens']],[face,'ElderSign'])
                end=play(a,[0])
                self.assertEqual(ids(end),[(i,f) for i,f in ids(b) if face=='FrostToken' or f!=face])
                self.assertFalse(bag(game(end))['setAsideChaosTokens'])

    def test_threshold_across_groups(self):
        # The enemy already holds one infatuation in this snapshot.
        for prior in (0,1,2):
            with self.subTest(prior=prior):
                b=layered()
                if prior:
                    dream(game(b))['tokens']=[['custom:献身者',prior]]
                for t in bag(game(b))['chaosTokens']:
                    t['chaosTokenFace']='Tablet'
                c=draw(b,2)
                for code in ['04197','01071']:
                    c=play(c,[choose(c,code)])
                while 'SkipTriggersButton' in labels(c):
                    c=play(c,['SkipTriggersButton'])
                seen={}
                while 'ChaosTokenGroupChoice' in labels(c):
                    for row in groups(c):
                        for t in row:
                            key=t['chaosTokenId']
                            self.assertEqual(seen.setdefault(key,t['chaosTokenFace']),t['chaosTokenFace'])
                    c=play(c,[0])
                self.assertEqual(len(seen),6)
                self.assertEqual(list(seen.values()).count('ElderSign'),3-prior)
                self.assertTrue(dream(game(c))['flipped'])
                self.assertEqual(tokens(dream(game(c)))['custom:告密者'],3-prior)
                self.assertEqual(tokens(dream(game(c)))['custom:绯闻'],1)
                self.finish(b,c)
