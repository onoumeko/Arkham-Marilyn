"""Local NTZ Study snapshots. Choices are zero-based and tied to these fixtures."""
import json
import unittest
import engine
from engine import game, labels, play, tag, choices

def fixture(name):
    # Adapt only in-memory test boards for the Deal candidate, never player saves.
    save=engine.fixture(name)
    old='rules-be647444af93669f86a135720f60a0c44ebb232eb0fe9e66b15498ed9d945690'
    candidate=getattr(engine,'test_packs',{}).get('marilyn')
    if name.startswith('marilyn-') and candidate:
        for m in save['mods']:
            if m['id']=='marilyn' and m['sha256']==old:
                m['sha256']=candidate
    if name=="marilyn-group":
        g=game(save)
        old=dict(dream(g)["tokens"])
        seed(g,old,dream(g)["flipped"])
    return save

IID = 'c:marilyn:041'
ROLES = dict(Cultist='追随者', Tablet='告密者', Skull='献身者', ElderThing='神秘人')
WARD = [0,0,0,1]
TRANSFER = [5,0,1,1,0,0,1]

def inv(g):
    return g['gameEntities']['investigators'][IID]

def asset(g, code='c05155'):
    return next((x for x in g['gameEntities']['assets'].values() if x['cardCode']==code),None)

def dream(g):
    return asset(g,'c:marilyn:002')

def enemy(g):
    return next(iter(g['gameEntities']['enemies'].values()))

def tokens(card):
    return dict(card['tokens'])

def slots(g):
    return dict(inv(g)['slots'])['AllySlot']

def bag(g):
    return g['gameMode']['That']['chaosBag']

def start(face=None, card=None, seq=18):
    save=fixture('marilyn-'+str(seq))
    if card:
        # Replace the hand card and its references in the pending play choice.
        save=json.loads(json.dumps(save).replace('"c12066"','"c'+card+'"'))
    if face:
        for token in bag(game(save))['chaosTokens']:
            token['chaosTokenFace']=face
    return save

from functools import lru_cache
from collections import Counter
import copy, uuid
BADGES={f'c:marilyn:0{91+i}':'custom:'+r for i,r in enumerate(['献身者','追随者','告密者','神秘人'])}

def attached(g):
    host=tag("AttachedToAsset",[dream(g)["id"],None])
    return [e for e in g["gameEntities"]["events"].values()
            if e["cardCode"] in BADGES and e["placement"]==host]

def stock(g):
    assert not any(k.startswith("custom:") for k in tokens(dream(g)))
    return dict(Counter(BADGES[e["cardCode"]] for e in attached(g)))

@lru_cache(maxsize=1)
def template():
    g=game(play(start("Skull"),[5,0,1]))
    return attached(g)[0]

def seed(g,counts,back=False):
    """Supply real event instances on synthetic boards only."""
    a=dream(g)
    a.update(flipped=back,tokens=[])
    events=g["gameEntities"]["events"]
    for e in attached(g):
        del events[e["id"]]
    for code,key in BADGES.items():
        for _ in range(counts.get(key,0)):
            e=copy.deepcopy(template())
            e.update(id=str(uuid.uuid4()),cardId=str(uuid.uuid4()),cardCode=code,
                     originalCardCode=code,placement=tag("AttachedToAsset",[a["id"],None]))
            events[e["id"]]=e

def ghoul(role):
    save=start()
    g=game(save)
    g['gameMode']['That']['encounterDeck'].sort(key=lambda x:x['cardCode']!='c01160')
    seed(g,{'custom:'+role:1})
    return play(save,[0,0,1,1,1,0])

def full_slots():
    save=start('Cultist','01018')
    g=game(save)
    inv(g)['tokens'][-1]=['Resource',8]
    seed(g,{'custom:追随者':1})
    return play(save,[5,0,0,2,2])

def assert_bag(before, after):
    b=bag(after)
    assert not b['pendingRequests'] and not b['setAsideChaosTokens']
    def identities(g):
        return sorted((t['chaosTokenId'],t['chaosTokenFace']) for t in bag(g)['chaosTokens'])
    assert identities(before)==identities(after)

class Chaos(unittest.TestCase):
    def test_board_roundtrip(self):
        for seq in [14,18,19,20]:
            self.assertTrue(labels(play(start(seq=seq),[])))

    def test_skill_and_single(self):
        for face,role in ROLES.items():
            with self.subTest(face=face):
                g=game(play(start(face,seq=14),[1,4]))
                self.assertEqual(tokens(inv(g))['Resource'],6)
                self.assertEqual(stock(g),{'custom:'+role:1})
                self.assertEqual(g['gameSkillTest']['result']['contents'][-1],2)
                b=start(face)
                g=game(play(b,[5,0,1]))
                self.assertEqual(tokens(inv(g))['Resource'],3)
                self.assertEqual(stock(g),{'custom:'+role:1})
                assert_bag(game(b),g)

    def test_ordinary(self):
        for face in ['AutoFail','Zero','ElderSign']:
            g=game(play(start(face,seq=14),[1,4]))
            self.assertFalse(stock(g))
            self.assertEqual(tokens(inv(g))['Resource'],6 if face=='ElderSign' else 5)
            self.assertEqual(labels(play(start(face),[5]))[0],
                             '$label.doNothing' if face=='AutoFail' else '$label.stop')

    def test_chain(self):
        b=start()
        g=game(play(b,[5,1,0,1,1]))
        self.assertEqual(tokens(inv(g))['Resource'],4)
        self.assertEqual(stock(g),{'custom:追随者':1})
        assert_bag(game(b),g)

    def test_fourth_then_back(self):
        for back in (False,True):
            b=start('Skull',seq=14)
            d=dream(game(b))
            seed(game(b),{'custom:追随者':3},back)
            g=game(play(b,[1,4]))
            self.assertTrue(dream(g)['flipped'])
            self.assertEqual(tokens(inv(g))['Resource'],5 if back else 6)
            self.assertEqual(stock(g).get('custom:献身者',0),int(not back))

    def test_turn_end(self):
        b=start('Cultist')
        mid=play(b,[5,1,1,1,1,0])
        assert_bag(game(b),game(mid))
        self.assertEqual(stock(game(mid))['custom:追随者'],4)
        g=game(play(mid,[0,0,1,0,0,0,0,0,0]))
        self.assertEqual(tokens(inv(g)).get('Resource',0),0)
        self.assertEqual(tokens(inv(g))['Horror'],4)

class Events(unittest.TestCase):
    def test_ward(self):
        for face in [*ROLES,'Zero','ElderSign',None]:
            with self.subTest(face=face):
                b=start(face,'07031')
                mid=play(b,WARD)
                self.assertEqual(labels(mid),['$label.noMatchingTokens' if face=='Zero' else '$label.cancelRevelationEffect'])
                self.assertEqual(len(game(mid)['gameFocusedChaosTokens']),5)
                end=play(mid,[0])
                g=game(end)
                self.assertNotIn('$label.cancelRevelationEffect',labels(end))
                if face in ROLES:
                    self.assertTrue(dream(g)['flipped'])
                    self.assertEqual(stock(g)['custom:'+ROLES[face]],4)
                elif face:
                    self.assertFalse(stock(g))
                self.assertEqual(sum(x['cardCode']=='c07031' for x in inv(g)['discard']),1)
                assert_bag(game(b),g)

    def test_ward_limit(self):
        for n in (3,4):
            mid=play(start('Cultist','07031'),WARD[:-1])
            d=dream(game(mid))
            seed(game(mid),{'custom:献身者':n},n==4)
            end=play(mid,[1])
            self.assertEqual(labels(end),['$label.cancelRevelationEffect' if n==3 else '$label.noMatchingTokens'])
            d=dream(game(end))
            self.assertTrue(d['flipped'])
            self.assertEqual(stock(game(end)).get('custom:追随者',0),4-n)
            assert_bag(game(mid),game(play(end,[0])))

    def test_ward_mixed(self):
        b=start('Zero','07031')
        probe=game(play(b,WARD))
        drawn=probe['gameFocusedChaosTokens']
        by_id={t['chaosTokenId']:t for t in bag(game(b))['chaosTokens']}
        for t,face in zip(drawn,['Zero',*ROLES]):
            by_id[t['chaosTokenId']]['chaosTokenFace']=face
        mid=play(b,WARD)
        self.assertEqual(labels(mid),['$label.cancelRevelationEffect'])
        self.assertEqual(stock(game(mid)),{'custom:'+r:1 for r in ROLES.values()})
        assert_bag(game(b),game(play(mid,[0])))

    def test_recharge(self):
        for code,n in [('03197',3),('60429',4)]:
            b=start('Skull',code)
            g=game(play(b,[2,0]))
            self.assertEqual(tokens(asset(g,'c05158'))['Charge'],n)
            assert_bag(game(b),g)

    def test_three_draw_and_reorder(self):
        for card,path,n in [('60416',[2,0],3),('60415',[2,0,0,0,0,0],1)]:
            b=start('Tablet',card)
            g=game(play(b,path))
            self.assertEqual(stock(g),{'custom:告密者':n})
            self.assertEqual(tokens(inv(g))['Resource'],9 if n==3 else 2)
            assert_bag(game(b),g)

    def test_seal_physical_token(self):
        g=game(play(start('Tablet','04199'),[2]))
        self.assertEqual(stock(g),{'custom:告密者':1})
        self.assertEqual(len(bag(g)['chaosTokens']),17)
        event=next(iter(g['gameEntities']['events'].values()))
        self.assertEqual(event['sealedChaosTokens'][0]['chaosTokenFace'],'Tablet')

class Transfer(unittest.TestCase):
    def test_transfer_ally(self):
        for face,role in ROLES.items():
            with self.subTest(face=face):
                b=start(face)
                asset(game(b))['tokens']=[['Doom',1]]
                end=play(b,TRANSFER+{'Skull':[0,1],'ElderThing':[0]}.get(face,[]))
                g=game(end)
                self.assertFalse(stock(g))
                if face=='Skull':
                    self.assertIsNone(asset(g))
                    self.assertNotIn('Horror',tokens(inv(g)))
                else:
                    self.assertNotIn('custom:'+role,tokens(asset(g)))
                    self.assertEqual(dream(g)['metaMap']['ally0'],dict(host=asset(g)['id'],role='custom:'+role))
                    self.assertFalse(asset(g)['exhausted'])
                    self.assertEqual(len(slots(g)),2 if face=='Cultist' else 1)
                    self.assertEqual(tokens(inv(g)).get('Clue',0),int(face=='Tablet'))
                    self.assertEqual(tokens(asset(g)).get('Doom',0),int(face!='ElderThing'))

    def test_transfer_enemy(self):
        for face,role in ROLES.items():
            with self.subTest(face=face):
                b=ghoul(role)
                enemy(game(b))['tokens']=[['Doom',1]]
                g=game(play(b,[0,0,1,0]+([0] if face in ['Skull','ElderThing'] else [])))
                host=enemy(g)
                self.assertTrue(host['exhausted'])
                self.assertEqual(tokens(host)['custom:'+role],1)
                self.assertEqual(tokens(host).get('Damage',0),int(face=='Skull'))
                self.assertEqual(tokens(inv(g)).get('Damage',0),int(face!='Skull'))
                self.assertEqual(tokens(host).get('Doom',0),int(face!='ElderThing'))
                self.assertEqual(tokens(inv(g)).get('Clue',0),int(face=='Tablet'))
                self.assertEqual(len(slots(g)),2 if face=='Cultist' else 1)

    def test_transfer_empty_targets(self):
        for face in ['Tablet','ElderThing']:
            b=start(face)
            entities=game(b)['gameEntities']
            next(iter(entities['locations'].values()))['tokens']=[]
            next(iter(entities['agendas'].values()))['tokens']=[['Doom',1]]
            g=game(play(b,TRANSFER))
            self.assertNotIn('Clue',tokens(inv(g)))
            self.assertEqual(tokens(next(iter(g['gameEntities']['agendas'].values())))['Doom'],1)

class Leave(unittest.TestCase):
    def test_leave_full_slots(self):
        base=full_slots()
        self.assertTrue(all(slot['assets'] for slot in slots(game(base))))
        from copy import deepcopy
        for mode in ['return','discard','defeat']:
            for back in [False,True]:
                with self.subTest(mode=mode,back=back):
                    b=deepcopy(base)
                    g=game(b)
                    if back:
                        dream(g)['flipped']=True
                    host=asset(g)['id']
                    dest=tag('AssetTarget',host)
                    src=tag('InvestigatorSource',IID)
                    msg={'return':tag('ReturnToHand',[IID,dest]),
                         'discard':tag('Discard',[IID,src,dest]),
                         'defeat':tag('DealAssetDamageWithCheck',[host,src,1,0,True])}[mode]
                    b['snapshot']['queue'].insert(0,msg)
                    g=game(play(b,[0,0,1,0] if back else [0,0]))
                    self.assertFalse(dream(g)['flipped'])
                    self.assertIsNone(asset(g))
                    self.assertEqual(len(slots(g)),1)
                    self.assertEqual(slots(g)[0]['assets'],[asset(g,'c01018')['id']])

    def test_leave_enemy(self):
        for role in ROLES.values():
            for remain in [0,1]:
                with self.subTest(role=role,remain=remain):
                    b=play(ghoul(role),[0,0,1,0]+([0] if role=='献身者' else []))
                    g=game(b)
                    seed(g,{'custom:追随者':remain},True)
                    msg=tag('Discard',[IID,tag('InvestigatorSource',IID),tag('EnemyTarget',enemy(g)['id'])])
                    b['snapshot']['queue'].insert(0,msg)
                    g=game(play(b,[0,0]))
                    self.assertEqual(len(slots(g)),1)
                    self.assertEqual(dream(g)['flipped'],bool(remain))
                    self.assertNotIn('custom:'+role,tokens(enemy(g)))


class AbilityLimits(unittest.TestCase):
    def test_front_no_remove(self):
        b=start()
        seed(game(b),{'custom:献身者':2})
        options=choices(play(b,[]))
        self.assertFalse(any(x.get('ability',{}).get('cardCode')=='c:marilyn:002' for x in options))

    def test_back_action_only(self):
        for n in (1,2):
            b=start()
            seed(game(b),{'custom:追随者':n},True)
            end=game(play(b,[6,'$mod.marilyn.removedream1']))
            self.assertEqual(inv(end)['remainingActions'],0)
            self.assertEqual(stock(end).get('custom:追随者',0),n-1)
            self.assertEqual(dream(end)['flipped'],n>1)

    def test_transfer_phase(self):
        # Two eligible targets and two tokens. Neither shortage can mask a broken limit.
        b=ghoul('追随者')
        seed(game(b),{'custom:追随者':2})
        b=play(b,[1,0,0,1,0])
        self.assertEqual(stock(game(b)),{'custom:追随者':1})
        self.assertEqual(tokens(enemy(game(b)))['custom:追随者'],1)
        self.assertEqual(game(b)['gamePhase'],'InvestigationPhase')
        self.assertFalse(any(x.get('ability',{}).get('cardCode')==IID for x in choices(b)))
        b=play(b,['EndTurnButton'])
        self.assertEqual(game(b)['gamePhase'],'EnemyPhase')
        self.assertEqual(choices(b)[0]['ability']['cardCode'],IID)
        b=play(b,[0,0,0,2])
        self.assertFalse(stock(game(b)))
        self.assertEqual(dream(game(b))['metaMap']['ally0']['role'],'custom:追随者')

class Presentation(unittest.TestCase):
    @staticmethod
    def faces(b):
        return [x['chaosTokenFace'] for x in game(b)['gameFocusedChaosTokens']]

    def test_henry_reveal(self):
        original=start()
        b=play(original,[5])
        self.assertEqual(self.faces(b),['ElderSign'])
        self.assertEqual(stock(game(b)),{'custom:追随者':1})
        self.assertEqual(labels(b),['$label.stop','$label.drawAnotherToken'])
        b=play(b,[1])
        # Creating visual proxies uses the core RNG. Compare to the physical
        # second token drawn in this run, without assuming an identical seed.
        physical=bag(game(b))['setAsideChaosTokens']
        self.assertEqual(len(physical),2)
        second=physical[1]['chaosTokenFace']
        self.assertTrue(second.startswith('Minus'))
        self.assertEqual(self.faces(b),['ElderSign',second])
        self.assertEqual([t['chaosTokenId'] for t in game(b)['gameFocusedChaosTokens']],
                         [t['chaosTokenId'] for t in physical])
        b=play(b,[0,1,1])
        self.assertFalse(self.faces(b))
        assert_bag(game(original),game(b))

    def test_forced_skill(self):
        for face in [*ROLES,'Zero','AutoFail','ElderSign']:
            with self.subTest(face=face):
                b=play(start(face),[4])
                self.assertFalse(any(x.get('ability',{}).get('cardCode')=='c:marilyn:002' for x in choices(b)))
                b=play(b,['StartSkillTestButton'])
                self.assertEqual(labels(b),['SkillTestApplyResultsButton'])
                if face in ROLES:
                    self.assertEqual(self.faces(b),['ElderSign'])
                    g=game(b)
                    self.assertEqual([t['chaosTokenFace'] for t in g['gameSkillTest']['revealedChaosTokens']],['ElderSign'])
                    self.assertEqual([t['chaosTokenFace'] for t in g['gameSkillTest']['resolvedChaosTokens']],['ElderSign'])
                    physical=dream(g)['metaMap']['originalDraw'][0]
                    self.assertEqual(bag(g)['setAsideChaosTokens'][0]['chaosTokenId'],physical['chaosTokenId'])
                    self.assertEqual(physical['chaosTokenFace'],face)
                    self.assertEqual(physical['chaosTokenId'],g['gameFocusedChaosTokens'][0]['chaosTokenId'])
                    self.assertEqual(stock(g),{'custom:'+ROLES[face]:1})
                else:
                    self.assertFalse(self.faces(b))
                done=play(b,[0])
                self.assertFalse(self.faces(done))
                if face in ROLES:
                    self.assertEqual(bag(game(done))['setAsideChaosTokens'],[])
                    self.assertEqual(len(bag(game(done))['chaosTokens']),18)
                    self.assertIn(physical,bag(game(done))['chaosTokens'])
                    self.assertTrue(all(x['chaosTokenFace']==face for x in bag(game(done))['chaosTokens']))

    def test_multi(self):
        b=play(start('Tablet','07031'),WARD)
        self.assertEqual(self.faces(b),['ElderSign']*4+['Tablet'])
        self.assertFalse(self.faces(play(b,[0])))

    def test_survival_technique(self):
        b=start('Skull','10123')
        inv(game(b))['tokens'][-1]=['Resource',8]
        inv(game(b))['remainingActions']=3
        b=play(b,[2])
        self.assertIsNotNone(asset(game(b),'c10123'))
        n=next(i for i,x in enumerate(choices(b)) if x.get('ability',{}).get('cardCode')=='c05155')
        b=play(b,[n,0,1])
        self.assertFalse(game(b)['gameEntities']['events'])
        self.assertEqual(stock(game(b)),{'custom:献身者':1})
        self.assertFalse(any(x.get('ability',{}).get('cardCode')=='c10123' for x in choices(b)))
