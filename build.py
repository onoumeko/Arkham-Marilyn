"""Build from the exported PNG files, without opening the game."""
from pathlib import Path
import json, zipfile, shutil, os, subprocess, tempfile
from workspace import COMMON
from print_cards import trim_print_face
from reference_index import read_index, independent_agendas
from rules import deal_handlers, blank_deal_cleanup, investigator, dream, supports, labels, signature_init, reference_handlers

root=Path(__file__).resolve().parent
src=root.parent/'打印 -300g_87x62_R3_哑膜(已做每边1.5出血线)'
def print_face(stem,dest):
    patterns = ('*/1a_丽莲莫特森.png','*/正面_1a_丽莲莫特森.png') if stem=='1a' else ('*/*_'+stem+'_*.png',)
    matches = [path for pattern in patterns for path in src.glob(pattern)]
    if len(matches) != 1:
        raise ValueError(f"Expected one print face {stem} under {src}, got {matches}")
    source = matches[0]
    trim_print_face(source, dest, landscape=stem.startswith('1'))

output=Path(os.environ.get('ARKHAM_OUTPUT',root))
out=output/'mods'/'marilyn'
(out/'art').mkdir(parents=True,exist_ok=True)
def export(key,stem):
    dest=out/'art'/(key+'.png')
    if stem=='0a':
        source,=(root.parent/'PNG').glob('0a_*.png')
        shutil.copyfile(source,dest)
    else:
        print_face(stem,dest)
    return 'art/'+dest.name

def t(tag,value=None):
    return dict(tag=tag,**({} if value is None else dict(contents=value)))
def code(i): return f':marilyn:{i:03d}'
def bi(zh,en): return dict(zh=zh,en=en)
pack=dict(id='marilyn',api=2,version='0.1.26',name=bi('丽莲·莫特森 · 梦中情人','Marilyn · Dream Lover'),
 about=bi('组牌时选择专属，开局自动加入。','Choose a signature at deck creation.'),cards=[])
primary=code(41)
def add(i,name,en,sub,sub_en,traits,traits_en,body,english,meta,cost=None,icons=None):
    kind='investigator' if i==1 else 'asset'
    fac='mystic' if i==1 else 'neutral'
    base=dict(code=primary if i==1 else code(i),type_code=kind,faction_code=fac,pack_code='marilyn',deck_limit=1,quantity=1,is_unique=i!=2)
    if i>1: base.update(cost=cost,restrictions={'investigator':{primary:primary}})
    tr='. '.join(traits_en)+'.'
    f=dict(base,name=name,real_name=en,subname=sub,real_subname=sub_en,text=body,real_text=english,traits=traits,real_traits=tr)
    cat=dict(base,name=en,real_subname=sub_en,text=english,traits=tr,official=False)
    definition=dict(unique=i!=2,classSymbols=[fac.title()],cardTraits=traits_en)
    if cost is not None: definition['cost']=t('StaticCost',cost)
    if icons:
        definition['skills']=[t('WildIcon') if icon=='wild' else t('SkillIcon','Skill'+icon.title()) for icon in icons]
        for icon in icons:f['skill_'+icon]=icons.count(icon)
    if i>1:f['aliases']=['c'+code(i)]
    card=dict(code=base['code'],kind='json',type=kind,name=en,meta=meta,front=f,catalog=cat,art=export(str(i),str(i)+('a' if i<3 else '')))
    card['def']=definition
    pack['cards'].append(card)
    return card,f,cat,definition

inv,f,c,d=add(1,'丽莲·莫特森','Marilyn','媚惑的艳星','The Screen Siren','社会名流. 艺人.',['Socialite','Performer'],
'你以梦中情人（星途璀璨）在场开始游戏。\n[free]：将梦中情人上的1个迷恋标记移动到你所在地点一张没有迷恋标记的<b>类人</b>或<b>盟友</b>卡牌上，然后参考梦中情人冒险卡。（每阶段限一次。）\n[elder_sign]效果：+1。获得1资源。',
'You begin the game with Dream Lover in play. [free] Move 1 infatuation from it to a Humanoid or Ally here without one. Limit once per phase. [elder_sign] +1. Gain 1 resource.',investigator)
inv.update(portrait=export('portrait','0a'),artBack=export('1b','1b'))
f.update(skill_willpower=3,skill_intellect=3,skill_combat=3,skill_agility=3,
 back_text='<b>牌库卡牌张数：</b>30。\n<b>牌库构建选项：</b>潜修者和中立卡牌等级0–5，其他四职阶等级0合计最多8张。\n<b>牌库构建需求：</b>梦中情人、梦中情人 · 冒险卡、1张随机基础弱点。\n<b>额外设置：</b>组牌时选择一张专属支援，战役期间固定。开局自动加入该牌和对应的混乱标记，专属不计入牌库张数。')
f['real_back_text']='Deck size: 30. Mystic and Neutral 0–5, up to 8 level 0 cards from other classes. Dream Lover, Infatuation Reference, 1 random basic weakness and one campaign signature.'
c.update(parallel=False,back_text=f['real_back_text'])
for side in (f,c):
    side.update(health=6,sanity=6,deck_options=[dict(faction=['mystic','neutral'],level=dict(min=0,max=5)),dict(faction=['guardian','seeker','rogue','survivor'],level=dict(min=0,max=0),limit=8)],
       deck_requirements=dict(size=30,random=[dict(target='subtype',value='basicweakness')]))
prefix='丽莲·莫特森牌库专用。\n'
ref='在迷恋标记被丽莲·莫特森的[free]能力移动到一张非弱点卡牌上时：可以横置或重整该卡牌，根据标记的类型执行以下效果。\n[skull] 献身者 · 该卡牌受到1点伤害，然后治愈你1点伤害/恐惧。\n[cultist] 追随者 · 你获得额外的1个盟友槽位，直到此迷恋标记离场。\n[tablet] 告密者 · 在该卡牌的所在地发现1个线索。\n[elder_thing] 神秘人 · 你可以移除场上密谋卡以外卡牌上的1个毁灭标记。\n（卡牌离场时移除其上的迷恋标记）'
a,f,c,d=add(2,'梦中情人','Dream Lover','星途璀璨','Stardom','魅惑. 才能.',['Charm','Talent'],
prefix+'永久。梦中情人不能离场。\n<b>强制</b> – 当你揭示了[skull]、[cultist]、[tablet]或[elder_thing]时，取消该标记。从场外收藏中拿取1个相同的标记放在此卡上作为迷恋标记。然后将揭示的标记视为[elder_sign]。\n<b>强制</b> – 场上至少有4个迷恋标记时，将此卡翻面。',
'Cannot leave play. Treat revealed skull, cultist, tablet or elder thing as an elder sign and place a matching infatuation here. Flip at 4 or more in play.',dream,None)
a.update(artBack=export('2b','2b'),fx={'enter':dict(effect='motes',color='violet'),'ability':dict(effect='pulse',color='#c49bc9')})
d.update(permanent=True,subType='Weakness')
for side in (c,f):side.update(permanent=True,subtype_code='weakness',double_sided=True)
f.update(back_name='梦中情人',back_subname='绯闻',back_text=prefix+'永久。梦中情人不能离场。\n[action]：移除场上1个迷恋标记。\n<b>强制</b> – 你的回合结束时，场上每有1个迷恋标记，选择受到1点直接恐惧或失去2资源。\n<b>强制</b> – 场上没有迷恋标记时，将此卡翻面。')
f.update(real_back_text='Permanent. Cannot leave play. [action]: Remove 1 infatuation. Forced: At the end of your turn, for each infatuation in play, take 1 direct horror or lose 2 resources. Flip back when none remain.',back_traits='魅惑. 堕落.',real_back_traits='Charm. Corruption.')
f['real_text']='Permanent. '+f['real_text']
data=[
('盛装出席','Dressed to Impress','华贵的礼服','Fine Gown','道具. 服装.',['Item','Clothing'],2,['agility']*2,'[reaction]在“谈判”行动期间你进行技能检定时：本次技能检定的难度降低X。其中X为场上迷恋标记的个数。如果谈判的对象有迷恋标记，改为本次技能检定自动成功。','When testing during a parley, lower the difficulty by X. Automatically succeed instead if the subject is infatuated.'),
('妖异魅力','Uncanny Charm','风情万种的女星','The Star','魅惑. 天赋.',['Charm','Talent'],2,['willpower']*2,'[reaction]在你将要打出一张盟友支援时，如果你的弃牌堆中有同名盟友支援：本次打出该支援的费用降低X，且该支援获得快速。X为场上迷恋标记的个数。','[reaction] When you would play an Ally asset, if an Ally asset with the same title is in your discard pile: Reduce its cost by X and give it fast for this play.'),
('私密信件','Private Letters','让我们来聊聊吧','Let Us Talk','人脉. 恩惠.',['Connection','Favor'],2,['intellect']*2,'[reaction]你在隐藏值小于X的地点的调查检定失败时，横置私密信件：丢弃1张包含[intellect]图标的手牌，发现你所在地点的2个线索。其中X为场上迷恋标记的个数。','When you fail an investigation at a location with shroud below X, exhaust and discard a card with an intellect icon to discover 2 clues at your location.'),
('桃色交易','A Scandalous Deal','我知道你想要什么','I Know What You Want','魅惑. 堕落.',['Charm','Corruption'],2,['wild']*2,'场上有迷恋标记且梦中情人（绯闻）面朝上时，场上除密谋卡以外的卡牌上共计至多X个毁灭标记不计入密谋的毁灭阈值。其中X为场上迷恋标记的个数。\n[free]场上有迷恋标记且梦中情人（星途璀璨）面朝上时，横置桃色交易：将梦中情人翻至（绯闻）面。','While Scandal is faceup and X is positive, up to X doom in total on non-agenda cards does not count toward the doom threshold. [free] While Stardom is faceup and X is positive, exhaust this to flip it to Scandal.')]
supports[7]['_handlers']=deal_handlers(independent_agendas())
dream['_handlers'].extend(blank_deal_cleanup())
for i,(name,en,sub,sub_en,traits,tr,cost,icons,body,english) in enumerate(data,4):
    a,f,c,d=add(i,name,en,sub,sub_en,traits,tr,prefix+body,english+' X is the number of infatuations in play.',supports[i],cost,icons)
    if i==4:
        d['slots']=['BodySlot']
        f.update(slot='身体',real_slot='Body')
        c.update(slot='Body')
signatures=pack['cards'][2:]
choices=[]
for index,asset in enumerate(signatures):
    choices.append(dict(id=asset['code'],name=asset['front']['name'],type=['asset'],trait=['marilyn'+str(index+4)]))
    asset['build']=dict(quantity=0,hidden=True)
inv['meta']['_handlers']=[signature_init()]
for side in ('front','catalog'):
    inv[side]['deck_requirements']['card']={code(i):{code(i):code(i)} for i in (2,3)}
    inv[side]['deck_options'].append(dict(name='专属支援',option_select=choices))
weakness=pack['cards'][1]
pack['wasm']='option.wasm'
with tempfile.TemporaryDirectory() as temp:
    subprocess.run([os.environ.get('ZIG','zig'),'cc','-target','wasm32-freestanding','-Oz','-nostdlib','-fno-builtin',
        '-I',str(Path(os.environ.get('ARKHAM_SDK',COMMON/'arkham-lab/sdk'))/'sdk/hybrid'),'-Wl,--no-entry','-Wl,--export=__heap_base',
        '-Wl,-z,stack-size=16384','-Wl,--initial-memory=262144','-Wl,--max-memory=262144',
        str(root/'option.c'),'-o',str(out/pack['wasm'])],check=True,cwd=temp)
# Keep the printed permanent rule in core and deck building. Use a normal
# table tile like Sophie, including on the reverse side.
weakness.setdefault('build', {})['permanent']=True
weakness['front'].update(permanent=False, real_text='Marilyn deck only. '+weakness['front']['real_text'])
# Explicit UI record: ShownFace looks up code + "b" with CardExact.
f,d=weakness["front"],weakness["def"]
backface=dict(f,code=code(2)+'b',subname='绯闻',real_subname='Scandal',
              text=f['back_text'],real_text='Marilyn deck only. '+f['real_back_text'],aliases=['c'+code(2)+'b'],
              other_side_of=code(2),double_sided=False,deck_limit=0)
for k in ['back_text','back_name','back_subname','real_back_text']:backface.pop(k,None)
pack['cards'].append(dict(code=backface['code'],kind='json',type='asset',name='Dream Lover Scandal',
    meta={},art='art/2b.png',front=backface,**{'def':dict(d)}))
# Only the front is a workshop card. It is a required permanent outside the 30-card limit.
reference=code(3)
missing_faces,coverage_report=read_index()
(output/'reference-coverage.json').write_text(json.dumps(coverage_report,indent=2),encoding='utf8')
pack['cards'].append(dict(code=reference,kind='json',type='asset',name='Infatuation Reference',
    meta=dict(_handlers=reference_handlers(missing_faces),_modifiers=[dict(kind='asset',matcher=t('AssetWithId','$id'),modifiers=[t('CannotLeavePlay')])]),
    art='art/3a.png',artBack='art/3b.png',front=dict(code=reference,name='梦中情人 · 冒险卡',
    subname='迷恋标记',real_name='Infatuation Reference',type_code='asset',faction_code='neutral',
    permanent=True,real_text='Permanent. Infatuation reference.',deck_limit=0,pack_code='marilyn',text=ref),
    **{'def':dict(permanent=True,unique=False,classSymbols=['Neutral'],cardTraits=[])}))
setup_zh=('剧本开始时，丽莲·莫特森可以选择1个额外的[skull]、[cultist]、[tablet]或[elder_thing]标记加入混乱袋中直到剧本结束。然后根据所选择的标记将以下卡牌加入牌库（不计入卡牌张数）。\n'
          '[skull] “钻石和晚礼服。” 加入1张盛装出席。\n[cultist] “没人不喜欢我。” 加入1张妖异魅力。\n'
          '[tablet] “认识一些朋友。” 加入1张私密信件。\n[elder_thing] “有谁能拒绝呢？” 加入1张桃色交易。\n'
          '（如果加入的标记在当前冒险参考卡牌上无对应的效果时，其对应“0。再揭示1个混乱标记”。）')
setup_en=('At setup, add one extra token for this scenario only. Add the corresponding signature outside deck size. '
          '[skull] Dressed to Impress, [cultist] Uncanny Charm, [tablet] Private Letters, [elder_thing] A Scandalous Deal. '
          'If the scenario reference has no effect for the added symbol, treat it as 0 and reveal another chaos token.')
reference_card=pack['cards'][-1]
reference_card['front'].update(double_sided=True,back_name='梦中情人 · 冒险卡',back_subname='剧本设置',
                               back_text=setup_zh,real_back_text=setup_en)
# Like 89005/89005b, register both faces for exact lookup. Only 003 enters play.
setup_face=dict(reference_card['front'],code=reference+'b',subname='剧本设置',real_subname='Setup',
                text=setup_zh,real_text=setup_en,aliases=['c'+reference+'b'],other_side_of=reference,double_sided=False)
for key in ('back_name','back_subname','back_text','real_back_text'):setup_face.pop(key)
pack['cards'].append(dict(code=reference+'b',kind='json',type='asset',name='Infatuation Setup',
                          meta={},art='art/3b.png',front=setup_face,**{'def':dict(reference_card['def'])}))
face=reference_card['front']
face.update(quantity=1,deck_limit=1,restrictions=dict(investigator={primary:primary}),
            real_subname='Infatuation',aliases=['c'+reference],is_unique=False)
reference_card['catalog']=dict(face,name=face['real_name'],text=face['real_text'],back_text=setup_en,
                               back_name=face['real_name'],back_subname='Setup',official=False)
# DeckPreview uses the face type verbatim for nonstandard groups.
# The rules and workshop catalog keep the permanent asset definition.
face['type_code']=setup_face['type_code']='冒险卡'
face['text']='组牌时选择 1 张专属支援，战役期间固定。每个冒险开始时加入对应符号。创建牌组后，右键此卡选择「看背面」查看设置。\n\n'+ref
# CardReader shares subname and traits across flips, but reads each face's name and text.
# Apply only to display records after catalog and exact back records have been copied.
f.update(subname='', traits='',
         text='<b>星途璀璨　·　魅惑，才能</b>\n'+f['text'],
         back_text='<b>绯闻　·　魅惑，堕落</b>\n'+f['back_text'])
backface.update(traits=f['back_traits'], real_traits=f['real_back_traits'])
face.update(subname='', back_subname='', back_name='梦中情人 · 剧情卡')
setup_face.update(subname='', name=face['back_name'])
for stem in ('3a','3b'):
    dest=output/'参考卡'
    dest.mkdir(exist_ok=True)
    print_face(stem,dest/('3a_梦中情人-冒险卡.png' if stem=='3a' else '3b_梦中情人-剧情卡.png'))
    shutil.copyfile(next(dest.glob(stem+'_*.png')),out/'art'/(stem+'.png'))

for name,obj in [('manifest',pack),('text',labels)]:
    (out/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=1 if name=='text' else None,separators=(',',':'))+'\n',encoding='utf8')
with zipfile.ZipFile(output/'Marilyn-0.1.26-base.zip','w',zipfile.ZIP_DEFLATED) as z:
    members={'manifest.json','text.json',pack['wasm']}|{c[k] for c in pack['cards'] for k in ['art','artBack','portrait'] if k in c}
    for filename in sorted(members):
        info=zipfile.ZipInfo(filename)
        info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,(out/filename).read_bytes())
