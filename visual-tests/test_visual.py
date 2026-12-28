import sys
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path.extend([str(base/'tests'),str(base/'badge-tests')])
from test_badge import Badge
from test_marilyn import Chaos, Transfer, AbilityLimits, Leave, Events
import test_marilyn as rules
from test_marilyn import game, play, start, inv, choices, asset, enemy, dream, tokens, ghoul, IID, tag

def badges(g):
    return [e for e in g['gameEntities']['events'].values() if e['cardCode'].startswith('c:marilyn:09')]

from test_marilyn import stock, seed

class Presentation(rules.Presentation):
    def test_survival_technique(self):
        # The visual build intentionally has one proxy, unlike the counter-only build.
        b=start('Skull','10123')
        inv(game(b))['tokens'][-1]=['Resource',8]
        inv(game(b))['remainingActions']=3
        b=play(b,[2])
        self.assertIsNotNone(asset(game(b),'c10123'))
        n=next(i for i,x in enumerate(choices(b)) if x.get('ability',{}).get('cardCode')=='c05155')
        b=play(b,[n,0,1])
        self.assertEqual(len(badges(game(b))),1)
        self.assertFalse(any(x.get('ability',{}).get('cardCode')=='c10123' for x in choices(b)))

    def test_all_icons_and_sweep(self):
        for num,(face,role) in enumerate([('Skull','献身者'),('Cultist','追随者'),('Tablet','告密者'),('ElderThing','神秘人')],91):
            for kind,host in [('Asset',dream),('Enemy',enemy)]:
                with self.subTest(face=face,kind=kind):
                    b=play(start(face),[5,0,1]) if kind=='Asset' else play(ghoul(role),[0,0,1,0]+([0] if num==91 else []))
                    g=game(b)
                    self.assertEqual([e['cardCode'] for e in badges(g)],['c:marilyn:%03d'%num])
                    self.assertEqual(badges(g)[0]['placement']['tag'],'AttachedTo'+kind)
                    msg=tag('RemoveAllAttachments',[tag('InvestigatorSource',IID),tag(kind+'Target',host(g)['id'])])
                    b['snapshot']['queue'].insert(0,msg)
                    end=game(play(b,[0]))
                    self.assertFalse(badges(end))
                    if kind=='Asset':self.assertEqual(rules.stock(end),{})
                    else:self.assertEqual(tokens(host(end))['custom:'+role],1)
                    self.assertFalse(any(c['cardCode'].startswith('c:marilyn:09') for c in inv(end)['discard']))


    def test_new_game_reference(self):
        b=play(rules.fixture('marilyn-setup-1'),[tag('Answer',{'choice':0})])
        g=game(b)
        self.assertEqual(asset(g,'c:marilyn:003')['placement'],tag('InPlayArea',IID))
        self.assertEqual(len(inv(g)['hand']),5)
        self.assertFalse(any(c['cardCode']=='c:marilyn:003' for c in inv(g)['deck']))

    def test_replay_real_draws(self):
        for seq,face in [(52,'Cultist'),(54,'Tablet'),(68,'Skull')]:
            b=rules.fixture('marilyn-draw-'+str(seq))
            self.check_display(b,[1],face)

    def test_sixth_sense(self):
        self.check_display(start('Skull'),[6,'StartSkillTestButton'],'Skull')

    def check_display(self,b,path,face):
        mid=play(b,path)
        g=game(mid)
        self.assertEqual(rules.labels(mid),['SkillTestApplyResultsButton'])
        self.assertEqual(dream(g)['metaMap']['originalDraw'][0]['chaosTokenFace'],face)
        for key in ['revealedChaosTokens','resolvedChaosTokens']:
            self.assertEqual([t['chaosTokenFace'] for t in g['gameSkillTest'][key]],['ElderSign'])
        self.assertEqual(self.faces(mid),['ElderSign'])
        self.assertTrue(any(t==tag('AssetTarget',dream(g)['id']) and
                            any(x['type']['tag']=='CannotLeavePlay' for x in mods)
                            for t,mods in g['gameModifiers']))
        end=game(play(mid,[0]))
        identities=lambda state:sorted((x['chaosTokenId'],x['chaosTokenFace'],x['chaosTokenRevealedBy'])
                                       for x in rules.bag(state)['chaosTokens'])
        self.assertEqual(identities(game(b)),identities(end))
