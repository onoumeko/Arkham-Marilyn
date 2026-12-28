'''Native-engine regression matrix for the three contamination boundaries.'''
import sys
import unittest
from pathlib import Path
from collections import Counter
sys.path.append(str(Path(__file__).resolve().parents[1]/'tests'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workspace
from board_checks import token_ids, queued, entities
from test_marilyn import (start, game, inv, asset, enemy, dream, slots, tokens, bag,
                         choices, labels, play, tag, IID, ROLES, WARD, fixture, ghoul)

BADGES={'c:marilyn:%03d'%n for n in range(91,95)}
def extra(code,face='Skull'):
 b=start(face,code);i=inv(game(b));i['tokens'][-1]=['Resource',12];i['remainingActions']=5
 return b
def choose(b,code):
 return next(j for j,x in enumerate(choices(b)) if x.get('ability',{}).get('cardCode')=='c'+code)
def many(code,face):
 b=extra(code,face)
 c=play(b,{'01071':[2],'04197':[2,0],'10097':[2,0],'04032':[]}[code])
 return b,play(c,[choose(c,'05158'),'StartSkillTestButton',0])
def ids(b):return token_ids(bag(game(b)))
def host(face):
 b=extra('01071',face)
 c=play(b,[choose(play(b,[]),'05155'),0,1])
 return play(c,[choose(c,IID[1:]),0,0,2])
def inject(b,*messages):
 return play(queued(b,*messages),[0])
def treachery(b,code):
 g=game(b);card=g['gameMode']['That']['encounterDeck'][0]
 card.update(cardCode='c'+code,originalCardCode='c'+code)
 g['gameCards'][card['id']]=tag('EncounterCard',card)
 return play(b,['EndTurnButton'],trace=False)

def events(b):
    return entities(game(b),'events',BADGES)

def repeated(b,n):
    next(iter(game(b)['gameEntities']['locations'].values()))['tokens']=[['Clue',10]]
    c=play(b,[])
    for _ in range(n):
        c=play(c,[choose(c,'05158')])
        while 'SkipTriggersButton' in labels(c):c=play(c,['SkipTriggersButton'])
        c=play(c,['StartSkillTestButton'])
        while 'SkipTriggersButton' in labels(c):c=play(c,['SkipTriggersButton'])
        yield c
        c=play(c,['SkillTestApplyResultsButton'])
        while 'SkipTriggersButton' in labels(c):c=play(c,['SkipTriggersButton'])
        yield c

def records(value):
    if isinstance(value,dict):
        if 'cardCode' in value: yield value
        for item in value.values(): yield from records(item)
    elif isinstance(value,list):
        for item in value: yield from records(item)

from test_marilyn import stock

class RedLines(unittest.TestCase):
    def clean(self,b):
        g=game(b)
        for who,i in g['gameEntities']['investigators'].items():
            for key in ('hand','deck','decks','sideDeck','discard','discarding','bondedCards','cardsUnderneath'):
                for c in records(i.get(key)):
                    self.assertFalse(BADGES.intersection((c.get('cardCode'),c.get('originalCardCode'))),(who,key,c))
        scenario=g['gameMode']['That']
        for key in ('encounterDeck','encounterDecks','discard','decks','deckDiscards'):
            for c in records(scenario.get(key)):
                self.assertNotIn(c['cardCode'],BADGES,key)
        for zone in (bag(g),scenario.get('customChaosBags',{})):
            self.assertNotIn('custom:',str(zone))
            self.assertNotIn(':marilyn:09',str(zone))
            for role in ROLES.values():self.assertNotIn(role,str(zone))

    def closed(self,b,a):
        self.clean(a)
        pool=bag(game(a))
        self.assertFalse(pool['setAsideChaosTokens'])
        self.assertFalse(pool['revealedChaosTokens'])
        self.assertFalse([req for req in pool['pendingRequests'] if req[1]])
        self.assertEqual(ids(b),ids(a))
        self.assertEqual(len(ids(a)),len(set(k for k,_ in ids(a))))
        self.assertEqual(Counter((x['chaosTokenId'],x['chaosTokenFace']) for x in bag(game(b))['tokenPool']),
                         Counter((x['chaosTokenId'],x['chaosTokenFace']) for x in pool['tokenPool']))

    def test_01_single_and_restore(self):
        for face in [*ROLES,'Zero','AutoFail','ElderSign']:
            with self.subTest(face=face):
                b=start(face)
                c=play(b,[6,'StartSkillTestButton'])
                self.clean(c)
                if face in ROLES:
                    self.assertEqual(game(c)['gameSkillTest']['resolvedChaosTokens'][0]['chaosTokenFace'],'ElderSign')
                    self.assertEqual(len(events(c)),1)
                self.closed(b,play(c,[0]))

    def test_02_multiple_selections(self):
        for code,n in [('01071',2),('04197',3),('10097',4),('04032',5)]:
            for face in ROLES:
                with self.subTest(code=code,face=face):
                    b,c=many(code,face)
                    self.assertEqual(labels(c),['ChaosTokenGroupChoice']*n)
                    self.clean(c)
                    for index in [0,n-1]:
                        a=play(c,[index])
                        if code in ('04197','10097'):
                            self.assertEqual(labels(a),['ChaosTokenGroupChoice']*(n-1))
                            a=play(a,[0])
                        self.assertEqual(labels(a),['SkillTestApplyResultsButton'])
                        self.clean(a)
                        self.closed(b,play(a,[0]))

    def test_03_seal_and_use(self):
        for face in ROLES:
            with self.subTest(face=face):
                b=start(face,'04199')
                c=play(b,[2])
                self.clean(c)
                sealed=next(x for x in game(c)['gameEntities']['events'].values() if x['cardCode']=='c04199')['sealedChaosTokens']
                self.assertEqual(len(sealed),1)
                self.assertEqual(sorted(ids(c)+[(sealed[0]['chaosTokenId'],sealed[0]['chaosTokenFace'])]),ids(b))
                a=play(c,[6,1,1,1,0])
                self.assertEqual(labels(a),['SkillTestApplyResultsButton'])
                self.closed(b,play(a,[0]))

    def test_04_non_test(self):
        for face in ROLES:
            for code,path in [(None,[5,0,1]),('07031',WARD+[0]),('60416',[2,0]),('03197',[2,0]),('60429',[2,0])]:
                with self.subTest(face=face,code=code):
                    b=start(face,code)
                    a=play(b,path)
                    self.assertTrue(events(a))
                    self.closed(b,a)

    def test_05_host_encounter_shuffle(self):
        for code in ['02100','04091']:
            b=host('Cultist')
            self.assertEqual(len(slots(game(b))),2)
            self.assertEqual(len(events(b)),1)
            c=play(treachery(b,code),[0,1])
            self.assertEqual(choices(c)[0]['target'],tag('AssetTarget',asset(game(b))['id']))
            self.assertEqual(choices(c)[0]['messages'][0]['tag'],'ShuffleIntoDeck')
            a=play(c,[0,0])
            self.assertIsNone(asset(game(a)))
            self.assertIn('c05155',[x['cardCode'] for x in inv(game(a))['deck']+inv(game(a))['discard']])
            self.assertEqual(len(slots(game(a))),1)
            self.assertFalse(events(a))
            self.closed(b,a)

    def test_06_proxy_movement(self):
        for face in ROLES:
            b=play(start(face),[5,0,1])
            e,=events(b)
            target=tag('EventTarget',e['id'])
            for op,args in [('ShuffleIntoDeck',[tag('InvestigatorDeck',IID),target]),
                            ('ReturnToHand',[IID,target]),('Discard',[IID,tag('InvestigatorSource',IID),target])]:
                with self.subTest(face=face,op=op):
                    a=inject(b,tag(op,args),tag('ShuffleDiscardBackIn',IID))
                    self.assertFalse(events(a))
                    self.assertEqual(stock(game(a)),{})
                    self.closed(b,a)
                    # Without a remaining badge the fast window closes and upkeep draws a card.
                    before,after=inv(game(b)),inv(game(a))
                    drawn=Counter(c['contents']['id'] for c in after['hand'])
                    drawn.subtract(c['contents']['id'] for c in before['hand'])
                    self.assertEqual(sum(drawn.values()),1)
                    self.assertTrue(all(n>=0 for n in drawn.values()))
                    self.assertFalse(after['discard'])
                    self.assertEqual(Counter(x['id'] for x in after['deck'])+drawn,
                                     Counter(x['id'] for x in before['deck']+before['discard']))

    def test_07_enemy_departs_and_reshuffle(self):
        for face,role in ROLES.items():
            with self.subTest(face=face):
                b=play(ghoul(role),[0,0,1,0]+([0] if face=='Skull' else []))
                self.assertEqual(len(events(b)),1)
                a=inject(b,tag('Discard',[IID,tag('InvestigatorSource',IID),tag('EnemyTarget',enemy(game(b))['id'])]))
                if labels(a)==['AbilityLabel']:a=play(a,[0])
                self.assertFalse(events(a))
                self.closed(b,a)
                self.closed(b,inject(a,tag('ShuffleDiscardBackIn',IID)))

    def test_08_card_destinations(self):
        # Force a zone transition using the UUID of an actual created badge.
        # Shuffle genuine cards alongside it to catch over-broad cleanup.
        b=list(repeated(extra('01071','Skull'),4))[-1]
        active=events(b)
        self.assertEqual(len(active),4)
        deck=tag('InvestigatorDeck',IID)
        i=inv(game(b))
        cards=[tag('PlayerCard',dict(i['deck'][0],id=e['cardId'],cardCode=e['cardCode'],
                   originalCardCode=e['cardCode'])) for e in active]
        for name in ['PutCardOnTopOfDeck','PutCardOnBottomOfDeck','AddToDiscard',
                     'ShuffleCardsIntoDeck','AddToHand']:
            with self.subTest(op=name):
                import copy
                v=copy.deepcopy(b)
                real=inv(game(v))['deck'].pop()
                batch=[cards[0],tag('PlayerCard',real),cards[1]]
                if name.startswith('Put'):
                    msgs=[tag(name,[IID,deck,x]) for x in batch]
                elif name=='AddToDiscard':
                    msgs=[tag(name,[IID,x['contents']]) for x in batch]
                else:
                    msgs=[tag(name,[IID if name=='AddToHand' else deck,batch])]
                a=inject(v,*msgs,tag('ShuffleDiscardBackIn',IID))
                self.closed(b,a)
                j=inv(game(a))
                def holdings(state):
                    return Counter(c['id'] for c in state['deck']+state['discard']+[h['contents'] for h in state['hand']])
                self.assertEqual(holdings(i),holdings(j))
                self.assertEqual(stock(game(b)),stock(game(a)))

    def test_09_repeated_draws(self):
        for face in ROLES:
            with self.subTest(face=face):
                b=extra('01071',face)
                steps=repeated(b,4)
                for n in range(1,5):
                    c=next(steps)
                    self.clean(c)
                    self.assertEqual(len(events(c)),n)
                    self.closed(b,next(steps))
