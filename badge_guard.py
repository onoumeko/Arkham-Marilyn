"""Apply to the generated pack after registering the four badge codes."""
from rules import field,cond,push,t,let

def apply(pack):
    codes={i:":marilyn:%03d"%i for i in range(91,95)}
    # Visual proxies must not survive zone changes as player cards.
    # Match the concrete instance, never the host or the rest of a mixed batch.
    def scrub(card,raw=False):
        data=card if raw else field(card,'contents')
        return [let('badgeCode',field(data,'cardCode'))]+[
            cond({'eq':['$badgeCode','c'+code]},[push('RemovePlayerCardFromGame',[False,t('PlayerCard',card) if raw else card])])
            for code in codes.values()]
    dm=next(c['meta'] for c in pack['cards'] if c['code']==':marilyn:002')
    for name,index in [('AddToHand',1),('ShuffleCardsIntoDeck',1),('ShuffleCardsIntoTopOfDeck',2),('ShuffleCardsIntoBottomOfDeck',2)]:
        dm['_handlers'].append({'on':name,'global':True,'steps':[
            {'forEach':dict(over='$'+str(index),bind='movingCard',steps=scrub('$movingCard'))}]})
    for name in ['PutCardOnTopOfDeck','PutCardOnBottomOfDeck','AddToDiscard']:
        dm['_handlers'].append({'on':name,'global':True,'steps':
            scrub('$1',True) if name=='AddToDiscard' else scrub('$2')})
