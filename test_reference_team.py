"""Two-player native tests. Force draw order only, preserving real bag tokens."""
from test_signature import multiplayer,decks,faces,engine,game,labels,play,t,physical,Counter,uuid,copy
from engine import choices
def create(sc,index):
 players=[str(uuid.uuid4()) for _ in range(2)]
 other=dict(id=223,investigator_code='01001',investigator_name='Roland',name='Roland',slots={'01006':1,'01007':1,**{f'01{n:03d}':2 for n in range(16,31)}})
 session=engine.call('create',gameId=str(uuid.uuid4()),request=dict(seed=123,difficulty='Standard',playerCount=2,players=players,scenario='c'+sc))['session']
 v=engine.call('export',session=session)['save']
 schema=engine.call('view',session=session,player=players[0],revision=0)['settingsFormSchema']
 engine.call('release',session=session)
 if schema:v=play(v,[(players[0],t('SettingsFormAnswer',dict(schemaId=schema['schemaId'],valuesByRowId=[])))])
 for p,d in zip(players,[decks[index],other]):
  v=play(v,[(p,dict(tag='DeckListAnswer',deckList=d,playerId=p))])
 for _ in range(25):
  p=next(iter(game(v)['gameQuestion']))
  opts=labels(v,p)

  if 'PortraitLabel' in opts and 'SetTurnPlayer' in str(choices(v,p)):break
  v=play(v,[(p,0 if opts else t('Answer',{'choice':0}))])

 return v
def start(index=3,seat=0):
 b=multiplayer(decks[index],seat)
 for _ in range(10):
  p=next(iter(game(b)['gameQuestion']))
  opts=labels(b,p)
  if 'PortraitLabel' in opts:break
  b=play(b,[(p,0 if opts else t('Answer',{'choice':0}))])
 return b

def bag(b):
 return game(b)['gameMode']['That']['chaosBag']
def ids(b):
 return sorted((x['chaosTokenId'],x['chaosTokenFace']) for x in bag(b)['chaosTokens'])
def asset(b,code):
 return next(x for x in game(b)['gameEntities']['assets'].values() if x['cardCode']==code)

def test(b,index,location,draw,expected,value,back=False):
 b=copy.deepcopy(b)
 assert asset(b,'c:marilyn:003')['metaMap']['signature']==faces[index]
 if back:asset(b,'c:marilyn:002').update(flipped=True,tokens=[['custom:绯闻',1],['custom:追随者',1]])
 before=asset(b,'c:marilyn:002')['tokens']
 original=ids(b)
 b=play(b,[next(i for i,c in enumerate(choices(b)) if c['investigatorId']=='c01001')])
 p=game(b)['gameEntities']['investigators']['c01001']['playerId']
 bag(b)['forceDraw']=draw
 j=next(i for i,c in enumerate(choices(b,p)) if c.get('ability',{}).get('cardCode')==location and c['ability']['basic'])
 b=play(b,[(p,j)])
 for _ in range(8):
  opts=labels(b,p)
  if 'SkillTestApplyResultsButton' in opts:break
  b=play(b,[(p,next(s for s in ('SkipTriggersButton','StartSkillTestButton') if s in opts))])
 assert 'SkillTestApplyResultsButton' in labels(b,p)
 g=game(b)
 st=g['gameSkillTest']
 assert st['investigator']=='c01001'
 reveals=st['revealedChaosTokens']
 assert [x['chaosTokenFace'] for x in reveals]==expected,reveals
 assert all((x['chaosTokenId'],x['chaosTokenFace']) in original for x in reveals)
 assert all(x['chaosTokenRevealedBy']=='c01001' for x in reveals)
 assert g['gameSkillTestResults']['skillTestResultsChaosTokensValue']==value,g['gameSkillTestResults']
 b=play(b,[(p,'SkillTestApplyResultsButton')])
 assert ids(b)==original and not bag(b)['setAsideChaosTokens'] and not any(rows for _,rows in bag(b)['pendingRequests'])
 assert asset(b,'c:marilyn:002')['tokens']==before
 print('PASS',location,'Roland',expected,value,'back' if back else 'front','bag restored')

for seat in (0,1):
 b=start(3,seat)
 assert physical(game(b))==Counter(game(b)['gameMode']['This']['chaosBag'])+Counter(['ElderThing'])
 for second,value in [('MinusOne',-1),('Tablet',-2)]:
  pair=['ElderThing',second]
  test(b,3,'c01111',pair,pair,value,seat==1)
 test(start(2,seat),2,'c01111',['Tablet','MinusOne'],['Tablet'],-2)
for sc,index,loc in [('02041',2,'c02048'),('05065',1,'c05071')]:
 b=create(sc,index)
 assert physical(game(create(sc,0)))[faces[index]]==0
 assert physical(game(b))[faces[index]]==1
 pair=[faces[index],'MinusOne']
 test(b,index,loc,pair,pair,-1)
