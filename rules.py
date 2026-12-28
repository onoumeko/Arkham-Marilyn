"""API 2 rule builders. Token locations are authoritative, with no global counter."""
import workspace
from arkham_rules import (t, push, sub, q, query, cond, let, target, match, token, exhaust, count, forced, fast, ability, field, watch)

labels={}
def label(key,zh,en):
    labels[key]=dict(zh=zh,en=en)
    return '$mod.marilyn.'+key
def option(key,zh,en,steps,**kw):return dict(label=label(key,zh,en),steps=steps,**kw)
def choose(options,done=False):
    a={'options':options}
    if done:a['done']=label('skip','跳过','Skip')
    return {'choose':a}
you=t('You')
me=t('InvestigatorWithId','$iid')
here=t('LocationWithInvestigator',me)
own=t('AssetWithId','$id')
holder=t('AssetIs','c:marilyn:002')
aid=target('asset','$id')
self_inv=target('investigator','$iid')
positive=t('GreaterThan',t('Static',0))
faces=['Skull','Cultist','Tablet','ElderThing']
icons=['skull','cultist','tablet','elder_thing']
roles=['献身者','追随者','告密者','神秘人']
titles=['献身者 · 伤害与治疗','追随者 · 盟友槽位','告密者 · 发现线索','神秘人 · 移除毁灭']
english=['Devotee · Damage and heal','Follower · Ally slot','Informant · Discover a clue','Stranger · Remove doom']
keys=['custom:'+x for x in roles]
kinds=['asset','enemy']
def mark_modifier(role):return t('MetaModifier',{'marilynRole':role})
def tagged(role):return t('AssetWithModifier',mark_modifier(role))
# A badge on Dream is the mark. Count only this host, never a same-code
# event attached to an ally/enemy or sitting elsewhere.
codes={key:f':marilyn:{i:03d}' for i,key in enumerate(keys,91)}
def attached_badge(key, host):
    return t('EventMatches',[t('EventIs','c'+codes[key]),
        t('EventWithPlacement',t('AttachedToAsset',[host,None]))])
def stock(key,n):
    return t('AssetWithModifier',t('MetaModifier',{'dreamKey':key,'stock':n}))
def has(k,key):
    if k=='enemy':return t('EnemyWithToken',key)
    return t('AssetOneOf',[tagged(key)]+[stock(key,n) for n in range(1,5)])
def marked(k):return t(k.title()+'OneOf',[has(k,x) for x in keys])
def amount(m):return dict(query=q('asset',m),mode='count')
def external_marks():
    return [amount(tagged(x)) for x in keys]+[dict(query=q('enemy',marked('enemy')),mode='count')]
def total():
    return {'add':[{'multiply':[n,amount(stock('total',n))]} for n in range(1,5)]+external_marks()}
def xstep():return let('n',total())
scandal=stock('back',1)
def turn_over(to_back,id='$id'):
    return [{'flipAsset':{'investigator':'$iid','target':target('asset',id)}}]
def chooser(k,m,steps):
    return option('pick'+k,{'asset':'选择支援','enemy':'选择敌人','location':'选择地点','treachery':'选择诡计','investigator':'选择调查员','event':'选择事件'}[k],
                  'Choose '+k,steps,query=q(k,m),bind='dest')
def doom():
    opts=[]
    for k in ['asset','enemy','location','treachery','investigator','event']:
        m=t(k.title()+'WithDoom',positive)
        dest=target(k,'$dest')
        steps=[token('Remove',dest,'Doom')]
        opts.append(chooser(k,m,steps))
    return choose(opts,True)

def available(k,who):
    loc=t('LocationWithInvestigator',who)
    m=match(k,t('AssetWithTrait','Ally'),t('AssetControlledBy',t('InvestigatorAt',loc))) if k=='asset' else match(k,t('EnemyWithTrait','Humanoid'),t('EnemyAt',loc))
    return match(k,m,t('Not'+k.title(),marked(k)))
def either(a,e):
    return t('AnyCriterion',[t('AssetExists',a),t('EnemyCriteria',t('EnemyExists',e))])
def transfer(k,i):
    dest=target(k,'$dest')
    valid=available(k,me)
    actions=[choose([option('exhaust','横置','Exhaust',[exhaust(dest)]),
                     option('ready','重整','Ready',[sub('Exhaust','Ready',dest)])],True)]
    if i==0:
        if k=='asset':actions.append(push('DealAssetDamageWithCheck',['$dest','$source',1,0,True]))
        else:actions.append(sub('Damage','DealDamage',[dest,dict(damageAssignmentSource='$source',damageAssignmentAmount=1,damageAssignmentDirect=False,damageAssignmentDelayed=False,damageAssignmentDamageEffect='NonAttackDamageEffect')]))
        actions.append(choose([option('heal'+s,'治疗1'+z,'Heal 1 '+s,[sub(s,'Heal'+s,[self_inv,'$source',1])]) for s,z in [('Damage','伤害'),('Horror','恐惧')]]))
    elif i==1:
        slot=dict(tag='Slot',source=t(k.title()+'Source','$dest'),assets=[])
        actions.append(push('AddSlot',['$iid','AllySlot',slot]))
    elif i==2:actions.append({'discover':{'amount':1}})
    elif i==3:actions.append(doom())
    eligible=match(k,t(k.title()+'WithId','$dest'),t('NonWeakness'+k.title()))
    return chooser(k,valid,[token('Remove',target('asset','$dream'),keys[i]),token('Place',dest,keys[i]),cond(q(k,eligible),actions)])

def bag_token(i):
    return push('AddChaosTokenWith',dict(addChaosTokenFace=faces[i],addChaosTokenToCampaign=False))
take=[]
for i,key in enumerate(keys):
    # Native token art varies by platform. Show exact stock next to the role in the menu.
    for n in range(1,5):
        exact=stock(key,n)
        take.append(option('use'+str(i)+'x'+str(n),'['+icons[i]+'] '+roles[i]+'（持有'+str(n)+'枚，移动1枚）　'+titles[i].split(' · ')[1],
            english[i]+' (move 1 of '+str(n)+')',[choose([transfer(k,i) for k in kinds])],
            criteria=t('AssetExists',match('asset',holder,exact))))
investigator=dict(health=6,sanity=6,willpower=3,intellect=3,combat=3,agility=3,
    _elderSign=1,_elderSignSteps=[push('TakeResources',['$iid',1,t('InvestigatorSource','$iid'),False])],
    _abilities=[ability(fast(),label('transfer','迷恋 · 每阶段限一次，移动1枚','Move an infatuation once per phase'),
        [query('asset',holder,'dream'),choose(take)],criteria=t('Criteria',[t('Self'),t('AssetExists',match('asset',holder,marked('asset'))),either(available('asset',you),available('enemy',you))]),
        limit=t('PlayerLimit',[t('PerPhase'),1]))])

back={'eq':['$flipped',True]}
front={'ne':['$flipped',True]}
owner=t('InvestigatorWithId','$owner')
mods=[dict(kind='asset',matcher=own,modifiers=[t('CannotLeavePlay')])]
abilities=[]
# Listen only to the inner message. The outer ChaosBagMessage also runs during
# scheduling and would double count the reveal. $1 = revealer, $2 = original token.
reveal=[let('iid','$owner'),let('face',{'field':'chaosTokenFace','of':'$2'})]
# SetAside requests pass physical faces directly to the requesting rule.
# Collect the effective faces in reveal order and answer once per complete batch.
def remember(name,value):return push('SetGlobal',[aid,name,value])
def memo(name):return field('$metaMap',name)
def mine(steps):return cond({'eq':['$1','$owner']},steps)
begin=[let('size',field('$2','contents')),remember('batchSource','$0'),remember('expected','$size'),remember('batch',[]),
       cond({'ne':[memo('historySource'),'$0']},[remember('historySource','$0'),remember('history',[])])]
request=mine([cond({'eq':['$3','SetAside']},[
    cond({'ne':[field('$0','tag'),'SkillTestSource']},[
        cond({'eq':[field('$2','tag'),'Reveal']},begin)])])])
elder=dict(chaosTokenCancelled=False,chaosTokenFace='ElderSign',chaosTokenId='$tid',
           chaosTokenRevealedBy='$owner',chaosTokenSealed=False)
# Preserve the original token identity for the bag. Only the display copy changes.
for i,face in enumerate(faces):
    change={'chaosTokenEffect':{'token':'$2','modifier':t('ChaosTokenFaceModifier',['ElderSign'])}}
    show=cond({'eq':[field('$0','tag'),'SkillTestSource']},[
        let('tid',field('$2','chaosTokenId')),remember('testBanner',[elder])])
    add=[xstep(),change,token('Place',aid,keys[i]),cond({'gte':['$n',3]},turn_over(True)),show]
    reveal.append(cond({'eq':['$face',face]},add))
reset=sub('ChaosBag','ResetChaosTokens','$0')
send=sub('ChaosBag','RequestedChaosTokens',['$0','$owner','$result'])
def collect(value,changed):
    steps=[let('result',{'concat':[memo('batch'),[value]]}),remember('batch','$result')]
    if changed:steps.append(remember('changedSource','$0'))
    # Keep the source across chained draws until the bag is reset. The core
    # can otherwise include a previous physical symbol in a later answer.
    finish=[push('UnfocusChaosTokens'),push('FocusChaosTokens','$shown'),send,reset]
    if not changed:finish=[cond({'eq':[memo('changedSource'),'$0']},finish)]
    steps.append(cond({'eq':[{'count':'$result'},memo('expected')]},[
        let('shown',{'concat':[memo('history'),'$result']}),remember('history','$shown'),
        remember('batchSource',None),remember('batch',[])]+finish))
    return steps
normal=collect('$2',False)
converted=[let('tid',field('$2','chaosTokenId'))]+collect(elder,True)
pick=normal
for f in faces:pick=[cond({'eq':['$face',f]},converted,pick)]
route=cond({'eq':['$0',memo('batchSource')]},[cond(front,pick,normal)])
handlers=[watch('RequestChaosTokens',[request]),
          watch('RevealChaosToken',[mine(reveal[:2]+[cond(front,reveal[2:]),route])]),
          watch('ResetChaosTokens',[cond({'eq':['$0',memo('historySource')]},[
              remember('changedSource',None),remember('historySource',None),remember('history',[])])])]
# For a normal skill draw the core builds the test panel from RequestedChaosTokens,
# not from the face modifier. Intercept only a single owner draw, before finalize.
skill_request=mine([cond(front,[cond({'eq':[field('$0','tag'),'SkillTestSource']},[
    cond({'eq':['$3','SetAside']},[cond({'eq':['$2',t('Reveal',1)]},[remember('skillDraw','$0'),remember('awaitDraw',True)])])])])])
restore=dict(elder,chaosTokenFace='$printed',chaosTokenRevealedBy=None)
single=[remember('awaitDraw',False),let('iid','$owner'),let('src',memo('skillDraw')),
        let('printed',field('$0','chaosTokenFace')),let('tid',field('$0','chaosTokenId'))]
for i,face in enumerate(faces):
    single.append(cond({'eq':['$printed',face]},[
        xstep(),let('stored',{'unique':{'concat':[memo('originalDraw'),[restore]]}}),remember('originalDraw','$stored'),remember('testBanner',[elder]),
        token('Place',aid,keys[i]),cond({'gte':['$n',3]},turn_over(True)),
        sub('ChaosBag','ResetChaosTokens','$src'),
        sub('ChaosBag','ObtainChaosToken','$0'),
        sub('ChaosBag','RequestedChaosTokens',['$src','$owner',[elder]])]))
handlers.extend([watch('RequestChaosTokens',[skill_request]),
    {'on':'FocusChaosTokens','global':True,'steps':[cond({'eq':[memo('awaitDraw'),True]},[
        cond({'eq':[field('$0','chaosTokenRevealedBy'),'$owner']},single)])]},
    watch('AfterSkillTestEnds',[cond({'gt':[{'count':memo('originalDraw')},0]},[
        let('physical',memo('originalDraw')),remember('originalDraw',[]),
        sub('ChaosBag','ReturnChaosTokens','$physical')]),remember('awaitDraw',False)])])
# The core clears the physical reveal before asking to apply the skill result.
# Show the effective face at that boundary, without adding a player choice.
handlers.append({'on':'UnfocusChaosTokens','global':True,'steps':[cond({'gt':[{'count':memo('testBanner')},0]},[
    let('display',memo('testBanner')),push('FocusChaosTokens','$display')])]})
for boundary in ['SkillTestApplyResults','EndSkillTestWindow']:
    handlers.append(watch(boundary,[cond({'gt':[{'count':memo('testBanner')},0]},[
        remember('testBanner',[]),push('UnfocusChaosTokens')])]))
# Count before the queued removal. The last token restores Stardom.
# Intercept flat draw-and-choose requests before the engine builds the choice.
# OnlyInBag excludes drawn tokens. Diff consecutive snapshots to retain draw order.
live_bag={'query':q('chaosToken',t('OnlyInBag',t('AnyChaosToken')))}
# Compile native reveal windows into the same ordered choice tree. A window may
# be offered repeatedly. Consume it once, when the bag actually advances.
def local_signal(name,steps):
    return {'on':'SetGlobal','global':True,'steps':[cond({'eq':['$1',name]},[cond({'eq':['$0',aid]},[cond({'ne':['$2',None]},steps)])])]}
def same_draw(steps):return mine([cond({'eq':['$0',memo('groupSource')]},steps)])
def plan_fields(plan):
    return [let('amount',field(plan,'amount')),let('origin',field(plan,'source')),
            let('then',field(plan,'chooseAndThen'))]
def choice_plan(rows):
    return dict(tag='ChooseMatch',tokenMatcher='$matcher',tokenGroups=[],steps=rows,
                amount='$amount',source='$origin',chooseAndThen='$then',tokenStrategy='ResolveChoice')
pending=dict(tag='Decided',step=t('Draw'))
flat_draws={'eq':[{'count':{'filter':{'notIn':[dict(tag='Undecided',step=t('Draw'))]},
                            'of':field('$2','steps')}},0]}
until_symbol={'eq':[field('$2','steps'),[dict(tag='Undecided',step=t('DrawUntil',t('IsSymbol')))]]}
def open_plan(parent,matcher=t('AnyChaosToken')):
    return [let('parent',parent),remember('building',dict(plan='$2',matcher=matcher,done=[],parent='$parent')),
            remember('windowOpen',False),remember('slot',pending)]
begin_group=[remember('awaitDraw',False),remember('groupSource','$0'),
             let('live',live_bag),remember('previous','$live')]+open_plan(None)
stop_group=[remember('groupSource',None),remember('building',None),remember('cursor',None),
            remember('previous',[]),remember('windowOpen',False),remember('slot',None),
            remember('marilynInsert',None),remember('marilynPublish',None),remember('marilynFold',None),remember('marilynDrawTick',None),remember('marilynItem',None),remember('drawCount',0),remember('lastSign',None)]
for hook in ['ReplaceCurrentDraw','ReplaceEntireDraw']:
    enter=begin_group if hook=='ReplaceEntireDraw' else [
        cond({'eq':['$0',memo('groupSource')]},open_plan(memo('building')),begin_group)]
    accepted=cond({'eq':[field('$2','tag'),'Choose']},[
        cond({'eq':[field('$2','tokenStrategy'),'ResolveChoice']},[
            cond(flat_draws,enter,[cond(until_symbol,[same_draw(open_plan(memo('building'),t('IsSymbol')))],stop_group)])],stop_group)],stop_group)
    if hook=='ReplaceEntireDraw':accepted=cond({'ne':[field('$2','tag'),'ChooseMatch']},[accepted])
    handlers.append(watch(hook,[mine([cond(front,[cond({'eq':[field('$0','tag'),'SkillTestSource']},[accepted])])])]))
handlers.append({'on':'Do','global':True,'steps':[cond({'eq':[field('$0','tag'),'CheckWindows']},[
    let('w',{'first':field('$0','contents')}),let('kind',field('$w','windowType')),
    cond({'eq':[field('$kind','tag'),'WouldRevealChaosToken']},[
        cond({'eq':[field('$kind','contents'),[memo('groupSource'),'$owner']]},[remember('windowOpen',True)])])])]})
close_node=plan_fields('$plan')+[remember('slot',dict(tag='Decided',step=choice_plan('$rows'))),
                                remember('building','$parent')]
advance=[remember('windowOpen',False),let('node',memo('building')),let('plan',field('$node','plan')),
    let('matcher',field('$node','matcher')),let('parent',field('$node','parent')),let('rows',{'concat':[field('$node','done'),[memo('slot')]]}),
    cond({'eq':[{'count':'$rows'},{'count':field('$plan','steps')}]},close_node,[
        remember('building',dict(parent='$parent',plan='$plan',matcher='$matcher',done='$rows')),remember('slot',pending)])]
handlers.append(watch('NextChaosBagStep',[same_draw([cond({'eq':[memo('windowOpen'),True]},advance)])]))
handlers.append(watch('RunBag',[same_draw([let('root',field(memo('slot'),'step')),
    cond({'eq':[field('$root','tag'),'ChooseMatch']},[
        let('todo',field('$root','steps')),remember('cursor',dict(plan='$root',done=[],todo='$todo',parent=None))],stop_group)])]))
# A cursor stores the resolved prefix, remaining slots and its enclosing group.
# Walk only the next branch. On a choice boundary, rebuild its ancestors for
# display without touching sibling draws or losing ignored physical tokens.
def tail(items):
    return {'reverse':{'take':{'reverse':items},'times':{'subtract':[{'count':items},1]}}}
def cursor_vars(node):
    return [let('node',node),let('plan',field('$node','plan')),let('parent',field('$node','parent')),
            let('done',field('$node','done')),let('todo',field('$node','todo'))]
def frame(done):return dict(plan='$plan',parent='$parent',done=done,todo='$rest')
def dispatch(node,tok):return remember('marilynInsert',dict(node=node,item=tok))
def append_group(tok):return [let('cursor',memo('cursor')),dispatch('$cursor',tok)]
def child(todo):
    return [let('child',todo),dispatch(dict(plan='$step',parent=frame('$done'),done=[],todo='$child'),'$item')]
descend=[cond({'eq':[field('$step','tokenMatcher'),t('IsSymbol')]},
              child({'replicate':pending,'times':memo('drawCount')}),child(field('$step','steps')))]
def publish(node,rows):return remember('marilynPublish',dict(node=node,rows=rows))
complete=[let('rows',{'concat':['$done',[dict(tag='Resolved',tokens=['$item'])]]}),
    remember('cursor',frame('$rows')),
    cond({'eq':[{'count':'$rest'},0]},[cond({'gt':[{'count':memo('physical')},0]},[publish('$node','$rows')])])]
handlers.append(local_signal('marilynInsert',cursor_vars(field('$2','node'))+[
    let('item',field('$2','item')),let('first',{'first':'$todo'}),let('step',field('$first','step')),
    let('rest',tail('$todo')),cond({'eq':[field('$step','tag'),'ChooseMatch']},descend,complete)]))
handlers.append(local_signal('marilynPublish',cursor_vars(field('$2','node'))+plan_fields('$plan')+[
    let('matcher',field('$plan','tokenMatcher')),let('rows',field('$2','rows')),let('out',choice_plan('$rows')),
    cond({'eq':['$parent',None]},[let('src',memo('groupSource')),
        sub('ChaosBag','ReplaceEntireDraw',['$src','$owner','$out'])],[
        let('allRows',{'concat':[field('$parent','done'),[dict(tag='Decided',step='$out')],field('$parent','todo')]}),
        publish('$parent','$allRows')])]))
# Final answer of each group becomes one resolved row in its parent.
def fold(groups,chosen):return remember('marilynFold',dict(groups=groups,chosen=chosen))
handlers.append(watch('ChooseChaosTokenGroups',[same_draw([
    let('groups',field('$2','tokenGroups')),cond({'eq':[{'count':'$groups'},field('$2','amount')]},[
        let('parent',field(memo('cursor'),'parent')),cond({'eq':['$parent',None]},stop_group,[
            let('pick',{'first':{'first':'$groups'}}),let('sign',memo('lastSign')),
            cond({'eq':[field('$pick','chaosTokenId'),field('$sign','chaosTokenId')]},[
                cond({'eq':[field(field(memo('cursor'),'plan'),'tokenMatcher'),t('IsSymbol')]},[
                    fold([['$sign']],[])],[fold('$groups',[])])],[fold('$groups',[])])])])])]))
handlers.append(local_signal('marilynFold',[let('groups',field('$2','groups')),
    let('chosen',{'concat':[field('$2','chosen'),{'first':'$groups'}]}),let('rest',tail('$groups')),
    cond({'gt':[{'count':'$rest'},0]},[fold('$rest','$chosen')],cursor_vars(field(memo('cursor'),'parent'))+[
        let('rows',{'concat':['$done',[dict(tag='Resolved',tokens='$chosen')]]}),
        remember('cursor',dict(plan='$plan',parent='$parent',done='$rows',todo='$todo')),
        cond({'eq':[{'count':'$todo'},0]},[cond({'gt':[{'count':memo('physical')},0]},[publish('$node','$rows')])])])]))
# Defer reading the bag one message until the current draw has landed.
handlers.append(watch('RunDrawFromBag',[mine([cond({'eq':[memo('groupSource'),'$0']},[remember('marilynDrawTick','$0')])])]))
copy_sign=dict(elder,chaosTokenRevealedBy=None)
as_sign=[let('tid',field('$draw','chaosTokenId')),let('physical',{'concat':[memo('physical'),['$draw']]}),
         remember('lastSign',copy_sign),remember('physical','$physical'),let('virtual',{'concat':[memo('virtual'),[copy_sign]]}),
         remember('virtual','$virtual')]+append_group(copy_sign)
row_steps=[let('plan',memo('plan')),let('physical',memo('physical')),let('printed',field('$draw','chaosTokenFace')),
    let('iid','$owner'),]
plain=append_group('$draw')
branch=plain
for i,f in enumerate(faces):
    branch=[cond({'eq':['$printed',f]},[xstep(),token('Place',aid,keys[i]),
        cond({'gte':['$n',3]},[push('Flip',['$owner','$source',aid])])]+as_sign,branch)]
row_steps.append(cond(q('asset',match('asset',own,scandal)),plain,branch))
tick=[let('live',live_bag),let('diff',{'filter':{'notIn':'$live'},'of':memo('previous')}),remember('previous','$live'),
      let('size',{'count':'$diff'}),remember('drawCount','$size'),
      {'forEach':dict(over='$diff',bind='draw',steps=[remember('marilynItem','$draw')])}]
handlers.append(local_signal('marilynItem',[let('draw','$2')]+row_steps))
handlers.append(local_signal('marilynDrawTick',[cond({'eq':['$2',memo('groupSource')]},tick)]))
restore_group=[let('physical',memo('physical')),let('virtual',memo('virtual')),
    {'forEach':dict(over='$virtual',bind='tmp',steps=[sub('ChaosBag','ObtainChaosToken','$tmp')])},
    sub('ChaosBag','ReturnChaosTokens','$physical'),remember('physical',[]),remember('virtual',[])]
handlers.append(watch('AfterSkillTestEnds',[cond({'gt':[{'count':memo('physical')},0]},restore_group)]+stop_group))

def clear_one(k,key,leaving_play=False):
    steps=[token('Remove',target(k,'$dest'),key)]
    if key==keys[1] and not (leaving_play and k=='asset'):
        steps.append(push('RemoveSlotFrom',['$iid',t(k.title()+'Source','$dest'),'AllySlot']))
    steps.append(cond(back,[cond({'eq':['$n',1]},turn_over(False))]))
    return steps
def remove():
    # Give each host class a distinct label. The last remaining target does
    # not need a second click, especially when the card is in a collapsed pile.
    picks=[]
    for i,key in enumerate(keys):
        for zone,zh,en,k,m in [
            ('dream','梦中情人','Dream Lover','asset',match('asset',own,has('asset',key))),
            ('ally','盟友','Ally','asset',match('asset',t('NotAsset',own),has('asset',key))),
            ('enemy','敌人','Enemy','enemy',has('enemy',key))]:
            exists=t('AssetExists',m) if k=='asset' else t('EnemyCriteria',t('EnemyExists',m))
            steps=clear_one(k,key)
            single=[query(k,m,'dest')]+steps
            many=[choose([chooser(k,m,steps)])]
            picks.append(option('remove'+zone+str(i),zh+' · 移除'+roles[i]+' 1枚',
                en+' · Remove one '+english[i].split(' · ')[0],
                [cond({'eq':[dict(query=q(k,m),mode='count'),1]},single,many)],criteria=exists))
    return [xstep(),choose(picks)]
abilities.append(ability(dict(tag='ActionAbility',actions=[],skillTypes=None,cost=t('ActionCost',1)),
    label('clear','绯闻 · 花费1个行动移除1枚迷恋','Scandal only · Remove 1 infatuation'),[cond(back,remove())],
    criteria=t('Criteria',[t('ControlsThis'),t('AssetExists',scandal),either(marked('asset'),marked('enemy'))])))
# The DSL schedules all four steps at once. Each tick runs after the previous
# resource loss / horror assignment so it reads the current resource pool.
scandal_tick='marilynScandalTick'
fear=[sub('Investigator','InvestigatorDirectDamage',['$iid','$source',0,1])]
pain=choose([option('fear','受到1点直接恐惧','Take 1 direct horror',fear),
             option('pay','失去2资源','Lose 2 resources',[push('LoseResources',['$iid','$source',2])])])
resources={'get':'InvestigatorResources','kind':'investigator','of':'$iid'}
handlers.append({'on':'SetGlobal','global':True,'steps':[
    cond({'eq':['$1',scandal_tick]},[cond({'eq':['$0',aid]},[
        let('iid','$owner'),cond({'gt':[resources,0]},[pain],fear)])])]})
abilities.append(ability(forced(t('TurnEnds',['When',owner])),label('end','绯闻 · 每枚迷恋分别结算','Scandal · Resolve each infatuation'),
    [cond(back,[xstep(),cond({'eq':['$n',0]},turn_over(False))]+[
        cond({'gte':['$n',n]},[remember(scandal_tick,'$iid')]) for n in range(1,5)])],
    criteria=t('AssetExists',scandal)))
# The After window may still see the departing host. Remove its mark in
# When, while the target is addressable, and use the pre-removal total.
for k in kinds:
    leaving=[let('dest',field('$w0','contents')),xstep()]
    for key in keys:
        clear=clear_one(k,key,leaving_play=True)
        # The core automatically releases asset slots, including occupied ones.
        leaving.append(cond(q(k,match(k,t(k.title()+'WithId','$dest'),has(k,key))),clear))
    abilities.append(ability(forced(t(k.title()+'LeavesPlay',['When',marked(k)])),
        label('release','移除离场卡牌上的迷恋','Remove infatuation from departing card'),leaving))
# Each ally carries at most one mark. Keep the authoritative state on Dream,
# independently of the removable event used as artwork.
ally_slots = [f"ally{i}" for i in range(4)]
def ally_change(op, role):
    if op == "PlaceTokens_":
        return push("SetGlobal", [target("asset","$dream"),"bindAlly",dict(host="$dest",role=role)])
    return cond({"ne":["$dest","$id"]},[
        cond({"eq":[field(memo(s),"host"),"$dest"]},[remember(s,None)]) for s in ally_slots])

bindings=[]
for s in reversed(ally_slots):
    bindings=[cond({"eq":[memo(s),None]},[remember(s,"$2")],bindings)]
    mods.append(dict(kind="asset", matcher=t("AssetWithId","$host"),
        let=[dict(name="host",be=field(memo(s),"host")),dict(name="role",be=field(memo(s),"role"))],
        **{"if":{"ne":["$host",None]}}, modifiers=[mark_modifier("$role")]))
handlers.append(local_signal("bindAlly", bindings+[remember("bindAlly",None)]))
# Sophie-style in-play asset. Do not relocate it to the threat area.
# Expose computed amounts to other cards without storing a second counter.
stock_expr=[dict(query=q('event',attached_badge(k,'$id')),mode='count') for k in keys]
mods.append(dict(kind='asset',matcher=own,
    let=[dict(name=f'held{i}',be=expr) for i,expr in enumerate(stock_expr)]+[
        dict(name='heldTotal',be={'add':[f'$held{i}' for i in range(4)]})],
    modifiers=[t('MetaModifier',dict(dreamKey=k,stock=f'$held{i}')) for i,k in enumerate(keys)]
        +[t('MetaModifier',dict(dreamKey='total',stock='$heldTotal'))]))
mods.append(dict(kind='asset',matcher=own,**{'if':back},
    modifiers=[t('MetaModifier',dict(dreamKey='back',stock=1))]))
# Quiet removal bypasses the standard LeavesPlay window and slot release.
quiet=[let("iid","$owner"),let("dest",field("$0","contents"))]
for s in ally_slots:
    clear = [xstep()]
    for role in keys:
        clear.append(cond({"eq":[field(memo(s),"role"),role]},clear_one("asset",role)))
    quiet.append(cond({"eq":[field(memo(s),"host"),"$dest"]},clear))
handlers.append({"on":"QuietlyRemoveFromGame","global":True,"steps":[
    cond({"eq":[field("$0","tag"),"AssetTarget"]},quiet)]})
# Bulk removal skips the manual ability. Check the target and surviving hosts.
handlers.append({'on':'RemoveAllAttachments','global':True,'steps':[
    cond({'eq':['$1',aid]},[cond(back,[
        cond({'eq':[{'add':external_marks()},0]},[let('iid','$owner')]+turn_over(False))])])]})
dream=dict(_modifiers=mods,_abilities=abilities,_handlers=handlers)
supports={}
def control(tp,tip,steps):return ability(tp,tip,steps,criteria=t('ControlsThis'))
parley=t('InitiatedSkillTest',['When',you,t('AnySkillType'),t('AnySkillTestValue'),t('WhileParleying')])
def pass_test():return sub('SkillTest','PassSkillTest')
supports[4]=dict(_abilities=[control(dict(tag='ReactionAbility',window=parley,cost=t('Free'),actions=[]),
    label('gown','盛装出席 · 谈判难度降低，迷恋目标改为自动成功','Parley · Reduce difficulty or succeed'),
    [xstep(),let('subject',{'skillTest':'target'}),let('subjectId',{'field':'contents','of':'$subject'}),
     cond(q('enemy',match('enemy',t('EnemyWithId','$subjectId'),marked('enemy'))),[pass_test()],
     [cond(q('asset',match('asset',t('AssetWithId','$subjectId'),marked('asset'))),[pass_test()],
     [{'withSkillTest':{'steps':[{'modify':{'target':self_inv,'modifiers':[t('Difficulty',{'subtract':[0,'$n']})],'window':t('EffectSkillTestWindow','$skillTestId')}}]}}])])])])
ally=t('CardMatches',[t('CardWithTrait','Ally'),t('CardWithType','AssetType')])
def matching_ally(who):
    # Match titles across levels, but only against the controller's own discarded Allies.
    discarded=t('ExtendedCardMatches',[t('InDiscardOf',who),t('BasicCardMatch',ally)])
    return t('ExtendedCardMatches',[t('BasicCardMatch',ally),t('CardSharesTitleWith',discarded)])
controller=t('InvestigatorWithId','$controller')
# Advertise affordability only on the matching hand card. No discount until accepted.
charm_hint=dict(kind='card',matcher=t('ExtendedCardMatches',[
    t('InHandOf',['NotForPlay',controller]),matching_ally(controller)]),
    let=[dict(name='discount',be=total())],
    modifiers=[t('CanReduceCostOf',[ally,'$discount']),t('CanBecomeFast',ally)])
charm_window=t('PlayCard',['When',you,matching_ally(you)])
supports[5]=dict(_modifiers=[charm_hint],_abilities=[control(
    dict(tag='ReactionAbility',window=charm_window,cost=t('Free'),actions=[]),
    label('star','妖异魅力 · 本次打出减费并获得快速','Uncanny Charm · Reduce cost and gain fast'),
    [let('played',field('$w1','cardPlayedCard')),let('pc',field('$played','contents')),
     let('cid',field('$pc','id')),xstep(),
     {'modify':{'target':t('CardIdTarget','$cid'),'modifiers':[t('BecomesFast',t('DuringTurn',you))],
                'window':t('EffectCardCostWindow','$cid')}},
     {'reduceCost':{'card':'$played','amount':'$n'}}])])
int_icon=t('CardWithSkillIcon',t('SkillIcon','SkillIntellect'))
letter_window=t('SkillTestResult',['When',you,t('WhileInvestigating',t('Anywhere')),t('FailureResult',t('AnyValue'))])
payment=t('ExtendedCardMatches',[t('InHandOf',['NotForPlay',me]),t('BasicCardMatch',int_icon)])
supports[6]=dict(_abilities=[control(dict(tag='ReactionAbility',window=letter_window,cost=t('Free'),actions=[]),
    label('letter','调查失败 · 横置并弃掉含知识图标的手牌，发现2个线索','Failed investigation · Exhaust and discard an intellect card to discover 2 clues'),
    [xstep(),query('location',here,'loc'),let('shroud',{'get':'LocationShroud','kind':'location','of':'$loc'}),
     cond({'lt':['$shroud','$n']},[cond(q('card',payment),[exhaust(aid),push('DiscardFromHand',dict(discardAmount=1,discardFilter=int_icon,discardInvestigator='$iid',discardSource='$source',discardStrategy='DiscardChoose',discardThen=None,discardTarget=None)),{'discover':{'amount':2}}])])])])
supports[6]['_abilities'][0]['criteria']=t('Criteria',[t('ControlsThis'),t('AssetExists',match('asset',own,t('AssetReady')))])
DEAL_BADGE='custom:忽略毁灭'

def deal_amount():
    scopes={'asset':t('AnyAsset'),'enemy':t('AnyEnemy'),'location':t('Anywhere'),
            'investigator':t('Anyone'),'treachery':t('AnyTreachery'),'event':t('AnyEvent')}
    raw={'add':[{'sum':dict(map=k.title()+'Doom',kind=k,of={'query':q(k,m)})}
                for k,m in scopes.items()]}
    ignored=match('asset',t('AssetWithDoom',positive),
                  t('AssetWithModifier',t('IgnoreDoomOnThis',1)))
    return {'min':[total(),{'max':[0,{'subtract':[raw,amount(ignored)]}]}]}


def deal_handlers(independent):
    # Only one effect per Deal. Its value and the badge share the same calculation.
    badge=DEAL_BADGE
    effect=t('EffectModifiers',[dict(source='$source',type=t('DoomThresholdModifier','$n'),
                                     activeDuringSetup=False)])
    clear=[cond({'ne':[memo('fx'),None]},[
        let('prev',memo('fx')),push('DisableEffect','$prev'),
        remember('fx',None),remember('host',None),remember('size',None)])]
    create=[remember('host','$key'),remember('size','$n'),
            push('CreateWindowModifierEffect',[t('EffectUntilCardDiscarded','$cardId'),
                                                effect,'$source',t('AgendaTarget','$key')])]
    resize=[let('prev',memo('fx')),push('UpdateEffectMeta',['$prev',effect]),remember('size','$n')]
    apply=[cond({'ne':[memo('host'),'$key']},clear+create,
                [cond({'ne':[memo('size'),'$n']},resize)])]
    def change(op,a,b):
        return [remember('updating',True),let('delta',{'subtract':[a,b]}),
                sub('Token',op,['$source',aid,badge,'$delta']),remember('updating',None)]
    hide=clear+[cond({'gt':['$old',0]},change('RemoveTokens','$old',0))]
    ordinary=[let('n',deal_amount()),cond({'gt':['$n',0]},apply,clear),
              cond({'gt':['$n','$old']},change('PlaceTokens','$n','$old')),
              cond({'gt':['$old','$n']},change('RemoveTokens','$old','$n'))]
    # Global per-group agendas can remain alone. Their codes come from the catalog.
    if independent:
        ids={'unique':{'concat':[independent,['$key']]}}
        ordinary=[cond({'gt':[{'count':ids},len(independent)]},ordinary,hide)]
    eligible=[query('agenda',t('AnyAgenda'),'key'),
              cond(q('agenda',t('AgendaWithModifier',t('OtherDoomSubtracts'))),hide,ordinary)]
    active=[cond({'eq':[dict(query=q('agenda',t('AnyAgenda')),mode='count'),1]},eligible,hide)]
    update=[let('old',count('asset',own,badge)),cond(q('asset',scandal),[cond(q('asset',match('asset',own,t('AssetWithModifier',t('Blank')))),hide,active)],hide)]
    refresh=[cond({'eq':[memo('departing'),None]},[
             cond({'eq':[memo('updating'),None]},update)])]
    def hook(event,steps):
        return dict(on=event,steps=steps,**{'global':True})
    hooks=[
        hook('CreatedEffect',[cond({'eq':['$2','$source']},[
            cond({'eq':[field('$3','contents'),memo('host')]},[
                cond({'eq':[memo('fx'),None]},[remember('fx','$0')])])])]),
        hook('Do',[cond({'eq':[field('$0','tag'),'CheckWindows']},refresh)]),
        hook('ForTarget',[cond({'eq':['$0',aid]},[
            cond({'eq':[field('$1','tag'),'Noop']},refresh)])])]
    # Silent mutations can be followed by a prompt without another CheckWindows.
    for event in ('RemoveTokens_','MoveTokens_','MoveTokensNoDefeated_','ClearTokens_',
                  'RemoveAllDoom_','QuietlyRemoveFromGame'):
        hooks.append(hook(event,[cond({'eq':[memo('updating'),None]},
                                     [push('ForTarget',[aid,t('Noop')])])]))
    for event,source,dest in [('QuietlyRemoveFromGame','$0',aid),('ReturnToHand','$1',aid),
                              ('ShuffleIntoDeck','$1',aid),('RemoveFromPlay','$0','$source')]:
        hooks.append(hook(event,[cond({'eq':[source,dest]},[remember('departing',True)]+clear)]))
    return hooks


# A blank Deal cannot run its own handlers. Dream clears only the visible badge.
def blank_deal_cleanup():
    blank=match('asset',t('AssetIs','c:marilyn:007'),t('AssetWithModifier',t('Blank')))
    remove=[query('asset',blank,'deal'),remember('blankDeal',['$0','$deal']),let('shown',count('asset',blank,DEAL_BADGE)),
            cond({'gt':['$shown',0]},[sub('Token','RemoveTokens',
                ['$source',target('asset','$deal'),DEAL_BADGE,'$shown'])])]
    saved=memo('blankDeal')
    wake=[let('deal',{'first':{'reverse':saved}}),remember('blankDeal',None),
          push('ForTarget',[target('asset','$deal'),t('Noop')])]
    return [{'on':'CreatedEffect','global':True,'steps':[cond({'eq':[field('$3','tag'),'AssetTarget']},[cond(q('asset',blank),remove)])]},
            {'on':'DisableEffect','global':True,'steps':[cond({'eq':['$0',{'first':saved}]},wake)]}]

deal_ready=t('Criteria',[t('ControlsThis'),
    t('AssetExists',match('asset',holder,t('NotAsset',scandal))),
    either(marked('asset'),marked('enemy'))])
supports[7]=dict(
    _abilities=[ability(fast(t('ExhaustCost',aid)),
        label('deal','横置桃色交易 · 将星途璀璨翻至绯闻','Exhaust to flip Stardom to Scandal'),
        [query('asset',holder,'dream')]+turn_over(True,'$dream'),criteria=deal_ready)])

def signature_init():
    # InitDeck carries the player's original serialized ArkhamDB metadata.
    # Give the parser only the text. All card identities are fixed here.
    steps=[let('info',field('$0','initDeckDecklist')),let('raw',field('$info','meta')),{'random':{'bind':'newId'}}]
    for n in range(4,8):
        code=f'c:marilyn:{n:03d}'
        card=t('PlayerCard',dict(cardCode=code,originalCardCode=code,id='$newId',owner='$id',
            customizations=[],chained=None,errata=None,facedown=None,meta=None,mutated=None,tabooList=None))
        steps.append(let('sig'+str(n),card))
    steps.append({'wasmCall':dict(slot=1,args={'raw':'$raw'})})
    return {'on':'InitDeck','global':True,'steps':[cond({'eq':[field('$0','initDeckInvestigator'),'$id']},steps)]}

def signature_setup():
    # Run once on entry for the required reference permanent.
    steps=[]
    for i in reversed(range(4)):
        match_card=t('BasicCardMatch',t('CardWithCardCode',f'c:marilyn:{4+i:03d}'))
        apply=[bag_token(i),push('SetGlobal',[target('asset','$refId'),'signature',faces[i]])]
        for zone in [t('InHandOf',['NotForPlay',me]),t('InDeckOf',me)]:
            steps=[cond(q('card',t('ExtendedCardMatches',[zone,match_card])),apply,steps)]
    return steps

def reference_handlers(missing_faces):
    cases=[]
    for i,ids in missing_faces.items():
        scenarios=t('AnyCriterion',[t('ScenarioExists',t('ScenarioWithId','c'+s)) for s in ids])
        # The scenario's normal unlisted value is zero. Draw only when resolved,
        # not on reveal, so ignored or replaced faces never trigger this.
        draw=[cond({'criteria':scenarios},[push('DrawAnotherChaosToken','$2')])]
        cases.append(cond({'eq':['$1',faces[i]]},[
            cond({'eq':[memo('signature'),faces[i]]},draw)]))
    setup=watch('InvestigatorPlayAsset',[cond({'eq':['$1','$id']},[
        cond({'eq':[memo('signature'),None]},[let('iid','$owner'),let('refId','$id')]+signature_setup())])])
    return [setup,watch('ResolveChaosToken',cases)]
