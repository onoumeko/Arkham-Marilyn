"""Shared Arkham API 2 message, query and ability constructors."""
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
def field(obj,name):return {'field':name,'of':obj}
def watch(name,steps):return {'on':name+'_','global':True,'steps':steps}
