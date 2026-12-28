from pathlib import Path
import os,sys,json,uuid,subprocess,tempfile,copy
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root.parents[1]/'common/arkham-lab')]
import lab,engine
from rules import t,faces
from engine import game,labels,play
iid='c:marilyn:041'
import zipfile
package=Path(os.environ.get('ARKHAM_PACKAGE',root/'Marilyn-0.1.26-badge.zip'))
with zipfile.ZipFile(package) as zip_file:
 manifest=json.loads(zip_file.read('manifest.json'))
 assert 'compatSha256' not in manifest
 assert [x['code'] for x in manifest['cards'] if x['type']=='investigator']==[iid[1:]]
 assert all(x['front'].get('restrictions',{}).get('investigator',{iid[1:]:iid[1:]})=={iid[1:]:iid[1:]} for x in manifest['cards'])
with tempfile.TemporaryDirectory() as td:
 data=lab.load(package)
 w=Path(td)/'input.json'
 w.write_text(json.dumps(data),'utf8')
 dest=Path(td)/'decks.json'
 subprocess.run(['node',str(root/'test-decks.cjs'),str(Path(os.environ.get('ARKHAM_DB',root.parents[1]/'common/arkham-db/1.0.5'))/'assets'),str(w),str(dest)],check=True)
 decks=json.loads(dest.read_bytes())
from collections import Counter

def begin(deck,scenario=False,code='c01104'):
 pid=str(uuid.uuid4())
 mode={'scenario':code} if scenario else {'campaign':'01'}
 session=engine.call('create',gameId=str(uuid.uuid4()),request=dict(seed=123,difficulty='Standard',playerCount=1,players=[pid],**mode))['session']
 try:
  v=engine.call('export',session=session)['save']
  if scenario:
   schema=engine.call('view',session=session,player=pid,revision=0)['settingsFormSchema']
   v=play(v,[t('SettingsFormAnswer',dict(schemaId=schema['schemaId'],valuesByRowId=[]))])
 finally:engine.call('release',session=session)
 return play(v,[dict(tag='DeckListAnswer',deckList=deck,playerId=pid)])

def advance(v):
 for _ in range(14):
  g=game(v)
  question=next(iter(g['gameQuestion'].values()))
  if question['tag']=='ContinueCampaign':
   v=play(v,[t('CampaignStepAnswer',g['gameMode']['This']['step']['contents']['nextStep'])])
  elif 'flavorText' in question or len(labels(v))==1:
   v=play(v,[t('Answer',{'choice':0})])
  elif any(x.startswith('$label.doNotAddCardToDeck') for x in labels(v)):
   v=play(v,[next(x for x in labels(v) if x.startswith('$label.doNotAddCardToDeck'))])
  else:break
 assert '$label.doneWithMulligan' in labels(v),labels(v)
 return v

def physical(g):
 return Counter(x['chaosTokenFace'] for x in g['gameMode']['That']['chaosBag']['chaosTokens'])

def check(v,idx,baseline=None):
 g=game(v)
 inv=g['gameEntities']['investigators'][iid]
 cards=inv['deck']+[x['contents'] for x in inv['hand']]
 sigs=[x for x in cards if x['cardCode'].startswith('c:marilyn:')]
 expected='c:marilyn:00'+str(idx+4)
 assert [x['cardCode'] for x in sigs]==[expected],sigs
 if baseline is None:
  campaign=g['gameMode']['This']
  baseline=Counter(campaign['chaosBag'])
  assert [x['contents']['cardCode'] for x in campaign['storyCards'][iid] if 'marilyn' in x['contents']['cardCode']]==[expected]
 assert physical(g)==baseline+Counter([faces[idx]]),(physical(g),baseline)
 refs=[x for x in g['gameEntities']['assets'].values() if x['cardCode']=='c:marilyn:003']
 assert len(refs)==1 and refs[0]['metaMap']['signature']==faces[idx] and refs[0]['owner']==iid
 restored=game(play(v,[]))
 assert restored['gameMode']==g['gameMode']
 assert restored['gameEntities']['investigators'][iid]['deck']==inv['deck']
 return sigs[0]['id']

def multiplayer(deck,order=0):
 players=[str(uuid.uuid4()) for _ in range(2)]
 other=dict(id=223,investigator_code='01001',investigator_name='Roland',name='Roland',slots={'01006':1,'01007':1,**{f'01{n:03d}':2 for n in range(16,31)}})
 session=engine.call('create',gameId=str(uuid.uuid4()),request=dict(seed=123,difficulty='Standard',playerCount=2,players=players,campaign='01'))['session']
 v=engine.call('export',session=session)['save']
 engine.call('release',session=session)
 for p,d in zip(players,([deck,other] if order==0 else [other,deck])):
  v=play(v,[(p,dict(tag='DeckListAnswer',deckList=d,playerId=p))])
 for _ in range(16):
  g=game(v)

  p,q=next(iter(g['gameQuestion'].items()))
  if q['tag']=='ContinueCampaign':ans=t('CampaignStepAnswer',g['gameMode']['This']['step']['contents']['nextStep'])
  elif 'flavorText' in q:ans=t('Answer',{'choice':0})
  elif '$label.doneWithMulligan' in labels(v,p):break
  elif labels(v,p):ans=0
  else:break
  v=play(v,[(p,ans)])
 return v

def upgrade(v,deck,choice,iid=iid):
    v['snapshot']['queue'].insert(0,t('ScenarioResolution',t('Resolution',1)))
    v=play(v,[0,t('Answer',{'choice':0}),1,t('BeginUpgradeAnswer')])
    assert next(iter(game(v)['gameQuestion'].values()))['tag']=='ChooseUpgradeDeck'
    new=copy.deepcopy(deck)
    new['slots']['09082']-=1
    new['slots']['04031']=1
    new['slots'].pop('01000')
    if choice is not None:new['meta']=json.dumps({'option_selected':choice})
    request=dict(investigatorId=iid,deck=new,experience=dict(cost=1,shrewdAdjustment=0,legacyCarryXp=0))
    w=advance(play(v,[t('UpgradeDeckAnswer',request)]))
    g=game(w)
    assert g['gameEntities']['investigators'][iid]['spentXp']==1
    assert sum(c['cardCode']=='c04031' for c in g['gameMode']['This']['decks'][iid])==1
    assert g['gameMode']['This']['step']['contents']=='c01120'
    return w

if __name__=='__main__':
    control=dict(decks[0],meta=json.dumps({'notes':'option_selected','other':{'option_selected':':marilyn:005'}}))
    base=game(advance(begin(control,True)))
    assert not any('marilyn:00'+str(n) in str(base['gameEntities']['investigators'][iid][zone]) for n in range(4,8) for zone in ('hand','deck'))
    for idx,deck in enumerate(decks):
     v=advance(begin(deck))
     first=check(v,idx)
     for choice in [idx,(idx+1)%4]:
      second=upgrade(copy.deepcopy(v),deck,f':marilyn:00{4+choice}')
      assert check(second,idx)==first
     check(advance(begin(deck,True)),idx,physical(base))
     for seat in [0,1]:
      table=multiplayer(deck,seat)
      check(table,idx)
      g=game(table)
      assert not any('marilyn' in str(x) for x in g['gameMode']['This']['storyCards'].get('c01001',[]))
      assert next(x for x in g['gameEntities']['assets'].values() if x['cardCode']=='c:marilyn:003')['owner']==iid
     print('PASS',faces[idx],'upgrade, changed selection, standalone, both seats, reload')
