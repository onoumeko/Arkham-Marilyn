"""Build the release with visual markers and zone-change protection."""
from pathlib import Path
import json, shutil, zipfile
from badge_guard import apply as protect_badges
from rules import t, push, cond, q, query, icons, roles, keys, english
root=Path(__file__).resolve().parent
if json.loads((root/'mods/lilian/manifest.json').read_bytes())['version']!='0.1.23':
    raise SystemExit('0.1.23 experiment requires base version 0.1.23')
out=root/'visual-mods'/'lilian'
shutil.copytree(root/'mods'/'lilian',out,dirs_exist_ok=True)

shutil.copyfile(root/'portrait-framed.png',out/'art/portrait.png')
pack=json.loads((out/'manifest.json').read_bytes())
codes={key:f':lilian:{i:03d}' for i,key in enumerate(keys,91)}
def badge(op,host,code):
    key=host['contents']
    at=t('AttachedToAsset',[key,None]) if host['tag']=='AssetTarget' else t('AttachedToEnemy',key)
    if op=='PlaceTokens_':
        card=t('PlayerCard',dict(cardCode='c'+code,originalCardCode='c'+code,id='$badgeId',
            owner=None,customizations=[],chained=None,errata=None,facedown=None,meta=None,mutated=None,tabooList=None))
        return [{'random':{'bind':'badgeId'}},push('CreateEventAt',['$iid',card,at])]
    m=t('EventMatches',[t('EventIs','c'+code),t('EventWithPlacement',at)])
    return [cond(q('event',m),[query('event',m,'badge'),push('RemoveFromPlay',t('EventSource','$badge'))])]
def decorate(value):
    if isinstance(value,dict):
        for v in value.values():decorate(v)
    if isinstance(value,list):
        steps=[]
        for step in value:
            decorate(step)
            steps.append(step)
            if not isinstance(step,dict):continue
            msg=step.get('push',{})
            if msg.get('tag')!='TokenMessage':continue
            inner=msg['contents']
            if inner['tag'] in ('PlaceTokens_','RemoveTokens_') and inner['contents'][2] in codes:
                steps.extend(badge(inner['tag'],inner['contents'][1],codes[inner['contents'][2]]))
        value[:]=steps
decorate(pack['cards'])
pack['version']='0.1.23'
repo='https://github.com/onoumeko/Arkham-Lilian-Mortensen'
pack['about']=dict(zh='丽莲·莫特森｜组牌时选择专属支援，开局自动加入，战役中固定。规则与问题反馈 '+repo+'/issues',
                   en='Lilian Mortensen | Choose a campaign signature at deck creation. Report issues at '+repo+'/issues')
protect_badges(pack)

effects=['该卡牌受到1点伤害，然后治愈你1点伤害或1点恐惧。','你获得额外的1个盟友槽位，直到此迷恋标记离场。','在该卡牌的所在地发现1个线索。','你可以从场上密谋卡以外的卡牌上移除1个毁灭标记。']
for key,icon,role,title in zip(keys,icons,roles,english):
    code=codes[key]
    name=title.split(' · ')[0]+' Marker'
    art='art/'+icon+'.png'
    shutil.copyfile(root/('eclipse-'+icon+'.png'),out/art)
    # Prevent an attachment sweep from putting the visual proxy in the player discard.
    meta=dict(_modifiers=[dict(kind='event',matcher=t('EventWithId','$id'),
                               modifiers=[t('RemoveFromGameInsteadOfDiscard')])])
    pack['cards'].append(dict(code=code,kind='json',type='event',name=name,meta=meta,
        art=art,front=dict(code=code,name=role,real_name=name,type_code='event',
        type_name='迷恋标记',encounter_code='lilian-badge',deck_limit=0,pack_code='lilian',
        text='移动到非弱点卡牌上时，可以横置或重整该卡牌。\n'+effects[roles.index(role)]),
        **{'def':dict(unique=False,classSymbols=['Neutral'],cardTraits=[])}))
(out/'manifest.json').write_text(json.dumps(pack,ensure_ascii=False,separators=(',',':')),encoding='utf8')
with zipfile.ZipFile(root/'Lilian-0.1.23-badge.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in sorted({'manifest.json','text.json',pack['wasm']}|{c[k] for c in pack['cards'] for k in ['art','artBack','portrait'] if k in c}):
        z.write(out/name,name)
