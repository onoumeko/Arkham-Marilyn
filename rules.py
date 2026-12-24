"""API 2 rule builders. Token locations are authoritative, with no global counter."""
def t(tag,c=None):return {'tag':tag,**({} if c is None else {'contents':c})}
def push(tag,c=None):return {'push':t(tag,c)}
def sub(family,name,args=None):return push(family+'Message',t(name+'_',args))
def q(kind,matcher):return dict(kind=kind,matcher=matcher)
def query(kind,m,bind):return dict(query=q(kind,m),mode='first',bind=bind)
def cond(test,yes,no=None):return {'if':test,'then':yes,'else':no or []}
def let(k,v):return {'let':k,'be':v}
def target(k,id):return t(k.title()+'Target',id)
def match(k,*ms):return t('AssetMatches' if k=='asset' else 'EnemyMatchAll',list(ms))
def token(op,dest,key):return sub('Token',op+'Tokens',['$source',dest,key,1])
def exhaust(dest):return sub('Exhaust','Exhaust',dict(exhaustionSource='$source',exhaustionTarget=dest,exhaustionThen=[]))
def count(k,m,key):return {'sum':{'map':'token:'+key,'kind':k,'of':{'query':q(k,m)}}}
def forced(win):return {'tag':'ForcedAbility','window':win}
def fast(cost=None):return {'tag':"FastAbility'",'cost':cost or t('Free'),'actions':[]}
def ability(tp,tip,steps,**kw):return dict(type=tp,tooltip=tip,steps=steps,**kw)
labels={}
def label(key,zh,en):
    labels[key]=dict(zh=zh,en=en)
    return '$mod.lilian.'+key
def option(key,zh,en,steps,**kw):return dict(label=label(key,zh,en),steps=steps,**kw)
def choose(options,done=False):
    a={'options':options}
    if done:a['done']=label('skip','跳过','Skip')
    return {'choose':a}
you=t('You')
me=t('InvestigatorWithId','$iid')
here=t('LocationWithInvestigator',me)
own=t('AssetWithId','$id')
holder=t('AssetIs','c:lilian:002')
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
def has(k,key):return t('AssetWithTokens',[positive,key]) if k=='asset' else t('EnemyWithToken',key)
def marked(k):return t(k.title()+'OneOf',[has(k,x) for x in keys])
# Enemy token:<name> projections are unsupported by core 1.0.3.
# The transfer rule permits exactly one infatuation per enemy.
def total():return {'add':[count('asset',t('AnyAsset'),x) for x in keys]+
                          [dict(query=q('enemy',marked('enemy')),mode='count')]}
def xstep():return let('n',total())
scandal='custom:绯闻'
def turn_over(to_back,id='$id'):
    dest=target('asset',id)
    return [token('Place' if to_back else 'Remove',dest,scandal),
            {'flipAsset':{'investigator':'$iid','target':dest}}]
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
        exact=t('AssetWithTokens',[t('EqualTo',t('Static',n)),key])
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
def field(obj,name):return {'field':name,'of':obj}
def remember(name,value):return push('SetGlobal',[aid,name,value])
def memo(name):return field('$metaMap',name)
def watch(name,steps):return {'on':name+'_','global':True,'steps':steps}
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
    cond({'eq':['$3','SetAside']},[cond({'eq':['$2',t('Reveal',1)]},[cond({'eq':[{'count':memo('originalDraw')},0]},[
        remember('skillDraw','$0'),remember('awaitDraw',True)])])])])])])
restore=dict(elder,chaosTokenFace='$printed',chaosTokenRevealedBy=None)
single=[remember('awaitDraw',False),let('iid','$owner'),let('src',memo('skillDraw')),
        let('printed',field('$0','chaosTokenFace')),let('tid',field('$0','chaosTokenId'))]
for i,face in enumerate(faces):
    single.append(cond({'eq':['$printed',face]},[
        xstep(),remember('originalDraw',[restore]),remember('testBanner',[elder]),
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
start_group=[
    remember('awaitDraw',False),remember('groupSource','$0'),remember('plan','$2'),
    remember('rows',[]),
    let('live',live_bag),remember('previous','$live')]
for hook in ['ReplaceCurrentDraw','ReplaceEntireDraw']:
    handlers.append(watch(hook,[mine([cond(front,[cond({'eq':[field('$0','tag'),'SkillTestSource']},[
        cond({'eq':[field('$2','tag'),'Choose']},[cond({'eq':[field('$2','tokenStrategy'),'ResolveChoice']},start_group)])])])])]))
# Defer reading the bag one message until the current draw has landed.
handlers.append(watch('RunDrawFromBag',[mine([cond({'eq':[memo('groupSource'),'$0']},[remember('lilianDrawTick','$0')])])]))
def append_group(tok):
    row=dict(tag='Resolved',tokens=[tok])
    plan=dict(tag='ChooseMatch',tokenMatcher=t('AnyChaosToken'),tokenGroups=[],steps='$rows',
              amount='$amount',source='$origin',chooseAndThen='$then',tokenStrategy='ResolveChoice')
    return [let('rows',{'concat':[memo('rows'),[row]]}),remember('rows','$rows'),
        cond({'eq':[{'count':'$rows'},{'count':field('$plan','steps')}]},[
            let('amount',field('$plan','amount')),let('origin',field('$plan','source')),
            let('then',field('$plan','chooseAndThen')),let('src',memo('groupSource')),
            remember('groupSource',None),remember('previous',[]),
            cond({'gt':[{'count':'$physical'},0]},[sub('ChaosBag','ReplaceEntireDraw',['$src','$owner',plan])])])]
copy_sign=dict(elder,chaosTokenRevealedBy=None)
as_sign=[let('tid',field('$draw','chaosTokenId')),let('physical',{'concat':[memo('physical'),['$draw']]}),
         remember('physical','$physical'),let('virtual',{'concat':[memo('virtual'),[copy_sign]]}),
         remember('virtual','$virtual')]+append_group(copy_sign)
row_steps=[let('plan',memo('plan')),let('physical',memo('physical')),let('printed',field('$draw','chaosTokenFace')),
    let('iid','$owner'),]
plain=append_group('$draw')
branch=plain
for i,f in enumerate(faces):
    branch=[cond({'eq':['$printed',f]},[xstep(),token('Place',aid,keys[i]),
        cond({'gte':['$n',3]},[token('Place',aid,scandal),push('Flip',['$owner','$source',aid])])]+as_sign,branch)]
row_steps.append(cond(q('asset',match('asset',own,t('AssetWithTokens',[positive,scandal]))),plain,branch))
tick=[let('live',live_bag),let('diff',{'filter':{'notIn':'$live'},'of':memo('previous')}),remember('previous','$live'),
      {'forEach':dict(over='$diff',bind='draw',steps=row_steps)}]
handlers.append({'on':'SetGlobal','global':True,'steps':[cond({'eq':['$1','lilianDrawTick']},[
    cond({'eq':['$0',aid]},[cond({'eq':['$2',memo('groupSource')]},tick)])])]})
restore_group=[let('physical',memo('physical')),let('virtual',memo('virtual')),
    {'forEach':dict(over='$virtual',bind='tmp',steps=[sub('ChaosBag','ObtainChaosToken','$tmp')])},
    sub('ChaosBag','ReturnChaosTokens','$physical'),remember('physical',[]),remember('virtual',[])]
handlers.append(watch('AfterSkillTestEnds',[cond({'gt':[{'count':memo('physical')},0]},restore_group),remember('groupSource',None),remember('rows',[]),remember('previous',[]),remember('plan',None)]))

def clear_one(k,key,leaving_play=False):
    steps=[token('Remove',target(k,'$dest'),key)]
    if key==keys[1] and not (leaving_play and k=='asset'):
        steps.append(push('RemoveSlotFrom',['$iid',t(k.title()+'Source','$dest'),'AllySlot']))
    steps.append(cond(back,[cond({'eq':['$n',1]},turn_over(False))]))
    return steps
def remove():
    picks=[]
    for i,key in enumerate(keys):
        picks.append(option('remove'+str(i),'移除 · '+roles[i],'Remove '+english[i],[
            choose([chooser(k,has(k,key),clear_one(k,key)) for k in kinds])],
            criteria=either(has('asset',key),has('enemy',key))))
    return [xstep(),choose(picks)]
abilities.append(ability(dict(tag='ActionAbility',actions=[],skillTypes=None,cost=t('ActionCost',1)),
    label('clear','绯闻 · 花费1个行动移除1枚迷恋','Scandal only · Remove 1 infatuation'),[cond(back,remove())],
    criteria=t('Criteria',[t('ControlsThis'),t('TokensOnThis',[scandal,positive]),either(marked('asset'),marked('enemy'))])))
# The DSL schedules all four steps at once. Each tick runs after the previous
# resource loss / horror assignment so it reads the current resource pool.
scandal_tick='lilianScandalTick'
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
    criteria=t('TokensOnThis',[scandal,positive])))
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
# A single shared cap across all non-agenda cards, not one allowance per host.
# Increasing the threshold by the eligible amount leaves every doom counter in place.
def non_agenda_doom():
    kinds={'asset':'AnyAsset','enemy':'AnyEnemy','location':'Anywhere','investigator':'Anyone',
           'treachery':'AnyTreachery','event':'AnyEvent'}
    values=[{'sum':{'map':k.title()+'Doom','kind':k,'of':{'query':q(k,t(m))}}} for k,m in kinds.items()]
    return {'add':values+[count('act',t('AnyAct'),'Doom')]}

def allowance():
    on_back=count('asset',holder,scandal)
    return {'min':[total(),non_agenda_doom(),{'multiply':[4,on_back]}]}

supports[7]=dict(
    _modifiers=[dict(kind='agenda',matcher=t('AnyAgenda'),
                     let=[dict(name='ignored',be=allowance())],
                     modifiers=[t('DoomThresholdModifier','$ignored')])],
    _abilities=[ability(fast(t('ExhaustCost',aid)),
        label('deal','横置桃色交易 · 将星途璀璨翻至绯闻','Exhaust to flip Stardom to Scandal'),
        [xstep(),query('asset',holder,'dream')]+turn_over(True,'$dream')+
        [cond({'eq':['$n',0]},turn_over(False,'$dream'))],
        criteria=t('Criteria',[t('ControlsThis'),t('AssetExists',match('asset',holder,t('NotAsset',has('asset',scandal))))]))])
