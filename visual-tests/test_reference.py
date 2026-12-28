import sys,json,unittest
from pathlib import Path
from collections import Counter
sys.path.append(str(Path(__file__).resolve().parents[1]/'tests'))
from test_marilyn import (start,game,inv,enemy,asset,dream,ghoul,slots,play,fixture,choices,labels,tag,bag,tokens)
from test_redlines import host,events,ids

def menu(b):
    b=play(b,[])
    j=next(j for j,x in enumerate(choices(b)) if x.get('ability',{}).get('cardCode')=='c:marilyn:002')
    return play(b,[j])

from test_marilyn import stock, seed

class Reference(unittest.TestCase):
    def test_campaign_setup(self):
        for i,face in enumerate(['Skull','Cultist','Tablet','ElderThing']):
            with self.subTest(face=face):
                b=fixture('marilyn-setup-'+str(i))
                a=play(b,[tag('Answer',{'choice':0})])
                g=game(a)
                self.assertEqual(Counter(ids(b)) & Counter(ids(a)),Counter(ids(b)))
                self.assertEqual([f for uid,f in ids(a) if (uid,f) not in ids(b)],[face])
                iid='c:marilyn:041'
                ref=asset(g,'c:marilyn:003')
                self.assertEqual(ref['owner'],iid)
                self.assertEqual(ref['metaMap']['signature'],face)
                self.assertEqual(asset(game(play(a,[])),'c:marilyn:003')['metaMap']['signature'],face)
                self.assertEqual(ref['placement'],tag('InPlayArea',iid))
                self.assertIsNone(asset(g,'c:marilyn:003b'))
                player=g['gameEntities']['investigators'][iid]
                cards=[x['cardCode'] for x in player['deck']]+[x['contents']['cardCode'] for x in player['hand']]
                self.assertEqual(cards.count(f'c:marilyn:{4+i:03d}'),1)
                self.assertNotIn('c:marilyn:003',cards)
                self.assertEqual(ids(play(a,[])),ids(a))

    def test_omitted_symbol(self):
        for i in range(4):
            b=start('ElderThing')
            g=game(b)
            ref=asset(g,'c:marilyn:003')
            ref['metaMap']={'signature':['Skull','Cultist','Tablet','ElderThing'][i]}
            seed(g,{'custom:追随者':1},True)
            for x in bag(g)['chaosTokens'][1:]:x['chaosTokenFace']='Zero'
            bag(g)['forceDraw']=['ElderThing','Zero']
            b=play(b,[])
            j=next(j for j,x in enumerate(choices(b)) if x.get('ability',{}).get('cardCode')=='c05158')
            a=play(b,[j])
            for _ in range(6):
                next_step=next((s for s in ['SkipTriggersButton','StartSkillTestButton','$label.doNotChooseOtherLocation'] if s in labels(a)),None)
                if not next_step:break
                a=play(a,[next_step])
            self.assertEqual(labels(a),['SkillTestApplyResultsButton'])
            revealed=[x['chaosTokenFace'] for x in game(a)['gameSkillTest']['revealedChaosTokens']]
            self.assertEqual(revealed,['ElderThing','Zero'] if i==3 else ['ElderThing'])
            self.assertEqual(ids(b),ids(play(a,[0])))

    def test_same_role_three_places(self):
        b=play(ghoul('追随者'),[1,1])
        g=game(b)
        enemy(g).update(tokens=[['custom:追随者',1]],exhausted=True)
        dream(g)['metaMap']['ally0']=dict(host=asset(g)['id'],role='custom:追随者')
        seed(g,{'custom:追随者':1},True)
        inv(g)['remainingActions']=5
        b=play(b,[0])
        g=game(b)
        c=menu(b)
        self.assertEqual(len(labels(c)),3)
        for zone,fn in [('dream',dream),('ally',asset),('enemy',enemy)]:
            a=game(play(c,['$mod.marilyn.remove'+zone+'1']))
            self.assertEqual(inv(a)['remainingActions'],inv(g)['remainingActions']-1)
            self.assertTrue(dream(a)['flipped'])
            self.assertEqual(bool(dream(a)['metaMap'].get('ally0')),fn!=asset)
            for dest in [dream,enemy]:
                self.assertEqual((stock(a) if dest==dream else tokens(dest(a))).get('custom:追随者',0),int(fn!=dest))

    def test_last_token_off_dream(self):
        b=host('Cultist')
        dream(game(b))['flipped']=True
        self.assertEqual(len(slots(game(b))),2)
        a=play(menu(b),['$mod.marilyn.removeally1'])
        self.assertFalse(events(a))
        self.assertEqual(len(slots(game(a))),1)
        self.assertFalse(dream(game(a))['flipped'])
        self.assertNotIn('custom:追随者',tokens(asset(game(a))))

    def test_other_roles_on_enemy(self):
        for index,role in enumerate(['献身者','追随者','告密者','神秘人']):
            b=play(ghoul(role),[1,1])
            g=game(b)
            enemy(g).update(tokens=[['custom:'+role,1]],exhausted=True)
            seed(g,{},True)
            a=game(play(menu(b),['$mod.marilyn.removeenemy'+str(index)]))
            self.assertNotIn('custom:'+role,tokens(enemy(a)))
            self.assertFalse(dream(a)['flipped'])

    def test_two_allies(self):
        b=start()
        g=game(b)
        dream(g)['flipped']=True
        first,second=asset(g),asset(g,'c05158')
        second.update(cardCode='c04197',originalCardCode='c04197')
        for i,host_card in enumerate([first,second]):
            dream(g)['metaMap'][f'ally{i}']=dict(host=host_card['id'],role='custom:告密者')
        inv(g)['remainingActions']=5
        b=play(b,[0])
        c=play(menu(b),['$mod.marilyn.removeally2'])
        self.assertEqual({x['target']['contents'] for x in choices(c)},{first['id'],second['id']})
        for j,x in enumerate(choices(c)):
            a=game(play(c,[j]))
            for i,h in enumerate([first,second]):
                self.assertEqual(bool(dream(a)['metaMap'].get(f'ally{i}')),x['target']['contents']!=h['id'])
