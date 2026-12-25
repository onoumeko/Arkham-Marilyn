"""Native threshold checks using prepared board states and real token messages."""
from test_signature import multiplayer, decks, iid, root, play, game, labels, t
import copy,sys
sys.path.insert(0,str(root/'tests'))
from test_marilyn import asset, dream, start, ghoul, enemy, inv, tokens

DEAL='c:marilyn:007'
def agenda(g):
    return next(iter(g['gameEntities']['agendas'].values()))

def prepare():
    b=start(card=DEAL[1:])
    g=game(b)
    inv(g)['tokens'][-1]=['Resource',9]
    inv(g)['remainingActions']=4
    b=play(b,[2])
    assert asset(game(b),DEAL)
    return b

def hearts(g,n,back=True):
    dream(g).update(flipped=back,tokens=([['custom:绯闻',1]] if back else [])+
        [['custom:'+x,1] for x in ['追随者','献身者','神秘人','告密者'][:n]])

def place(host,kind='Asset',amount=1):
    return t('TokenMessage',t('PlaceTokens_',[t(kind+'Source',host['id']),t(kind+'Target',host['id']),'Doom',amount]))

def check(b,n,expected,messages=()):
    v=copy.deepcopy(b)
    agenda(game(v))['doom']=n
    v['snapshot']['queue'][:0]=[*messages,t('AdvanceAgendaIfThresholdSatisfied')]
    v=play(v,[0])
    g=game(v)
    assert agenda(g)['flipped']==expected,(n,expected,labels(v),agenda(g)['doom'])
    assert 'DoomThresholdModifier' not in str(g['gameModifiers'])
    if not expected:
        assert agenda(g)['doom']==n and 'EndTurnButton' in labels(v),labels(v)
    return v

def install(g,source,host,code,owner=None):
    a=copy.deepcopy(host)
    card=copy.deepcopy(source['gameCards'][a['cardId']])
    for obj in (a,card['contents']):
        obj.update(cardCode=code,originalCardCode=code)
        if owner:obj['owner']=owner
    if owner:
        a.update(controller=owner,placement=t('InPlayArea',owner))
    else:
        a.update(exhausted=True,placement=t('AtLocation',next(iter(g['gameEntities']['locations']))))
    a['tokens']=[]
    g['gameCards'][a['cardId']]=card
    g['gameEntities']['assets' if owner else 'enemies'][a['id']]=a
    return a

def solo():
    base=prepare()
    src=game(ghoul('追随者'))
    for code in ('c50041','c50042'):
        b=copy.deepcopy(base)
        g=game(b)
        e=install(g,src,enemy(src),code)
        hearts(g,2)
        asset(g,DEAL)['exhausted']=True
        z=check(b,2,False,[place(e,'Enemy',2)])
        assert tokens(enemy(game(z)))['Doom']==2
        moved=copy.deepcopy(z)
        enemy(game(moved))['tokens']=[]
        check(moved,3,True)
        # Keep X=2 but distribute both markers away from Dream Lover.
        moved=copy.deepcopy(z)
        hearts(game(moved),0)
        enemy(game(moved))['tokens'].append(['custom:献身者',1])
        asset(game(moved))['tokens']=[['custom:告密者',1]]
        check(moved,2,False)
        check(z,3,True)
        hearts(game(z),1)
        check(z,2,True)
        hearts(g,2,False)
        check(b,2,True,[place(e,'Enemy')])
        print('PASS',code,'front, exhausted, distributed X, doom moved to agenda, no stacking, X decrease')
    b=copy.deepcopy(base)
    g=game(b)
    hearts(g,4)
    check(b,3,True)
    check(b,2,False,[place(asset(g),amount=4)])
    check(b,2,True,[place(asset(g),amount=5)])
    hearts(g,0)
    check(b,2,True,[place(asset(g))])
    print('PASS X=0/4, agenda alone, excess doom')
    return base,src

def team(base,src):
    for seat in [0,1]:
        b=multiplayer(decks[3],seat)
        for _ in range(10):
            p=next(iter(game(b)['gameQuestion']))
            if 'EndTurnButton' in labels(b,p):break
            b=play(b,[(p,0 if labels(b,p) else t('Answer',{'choice':0}))])
        g=game(b)
        assert g['gamePlayerCount']==2 and 'EndTurnButton' in labels(b,p)
        source=game(base)
        # Take the real campaign copy out of its zone for the prepared board.
        player=g['gameEntities']['investigators'][iid]
        for zone in ('hand','deck'):
            cards=player[zone]
            card=next((x for x in cards if x.get('contents',x)['cardCode']==DEAL),None)
            if card:
                cards.remove(card)
                deal=install(g,source,asset(source,DEAL),DEAL,iid)
                g['gameCards'].pop(deal['cardId'])
                deal['cardId']=card.get('contents',card)['id']
                break
        else:raise AssertionError('missing campaign signature')
        own=install(g,source,asset(source),'c01063',iid)
        other=install(g,source,asset(source,'c05158'),'c09082','c01001')
        cult=install(g,src,enemy(src),'c50042')
        hearts(g,2)
        z=check(b,1,False,[place(own),place(other),place(cult,'Enemy')])
        for host in (asset(game(z),'c01063'),asset(game(z),'c09082'),enemy(game(z))):
            assert tokens(host)['Doom']==1
        check(z,2,True)
        for host in (own,other):
            check(b,2,False,[place(host)])
        print('PASS seat',seat,'own, teammate, mixed shared cap')

def combined(base):
    b=copy.deepcopy(base)
    g=game(b)
    hearts(g,1)
    elle=install(g,g,asset(g,'c05158'),'c09092',inv(g)['id'])
    a=asset(g)
    a['placement']=t('AttachedToAsset',[elle['id'],None])
    a['tokens']=[['Doom',1]]
    z=check(b,2,False)
    assert 'IgnoreDoomOnThis' in str(game(z)['gameModifiers'])
    check(b,3,True)
    a['tokens']=[['Doom',2]]
    check(b,2,False)
    a['tokens']=[['Doom',3]]
    check(b,2,True)
    print('PASS native IgnoreDoomOnThis and Deal do not double count')

def mythos(base):
    for amount in (2,4):
        b=copy.deepcopy(base)
        g=game(b)
        hearts(g,2)
        asset(g)['tokens']=[['Doom',amount]]
        b=play(b,['EndTurnButton'])
        for _ in range(15):
            g=game(b)
            if g['gamePhase']=='MythosPhase':break
            choices=labels(b)
            b=play(b,[next((x for x in ('SkipTriggersButton','$mod.marilyn.pay') if x in choices),0)])
        assert g['gamePhase']=='MythosPhase'
        assert agenda(g)['flipped']==(amount==4),(amount,labels(b))
        if amount==2:
            assert agenda(g)['doom']==1 and tokens(asset(g))['Doom']==2
    print('PASS automatic mythos threshold below and exactly reached')

if __name__=='__main__':
    base,src=solo()
    combined(base)
    mythos(base)
    team(base,src)
