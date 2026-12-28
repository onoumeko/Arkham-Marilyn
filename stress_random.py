"""Repeatable headless draw stress run. Run with the local lab beside the project."""
from pathlib import Path
import os,sys,random,json
r=Path(__file__).resolve().parent
sys.path.extend([str(r.parents[1]/'common/arkham-lab'),str(r/'visual-tests'),str(r/'tests')])
import lab
from test_nested import setup,groups,draw,game,play,labels,bag,dream,tokens,ids,choose
from test_redlines import ROLES

from test_marilyn import stock
lab.load(Path(os.environ.get('ARKHAM_PACKAGE',r/'Marilyn-0.1.26-badge.zip')))
rows=[]
for seed in range(48):
    rng=random.Random(seed)
    b=setup(True)
    for tok in bag(game(b))['chaosTokens']:
        tok['chaosTokenFace']=rng.choice([*ROLES,'ElderSign','Zero','PlusOne','MinusOne'])
    charges=1+seed%3
    pos=rng.randrange(charges+1)
    c=play(draw(b,charges),['SkipTriggersButton']*pos)
    c=play(c,[choose(c,'04197')])
    seen={}
    original=dict(ids(b))
    for width in (3,2,charges+1):
        assert len(groups(c))==width,(seed,labels(c))
        for row in groups(c):
            for t in row:
                key=t['chaosTokenId']
                face=t['chaosTokenFace']
                assert face==seen.setdefault(key,face),(seed,key,face)
                assert face==original[key] or (original[key] in ROLES and face=='ElderSign'),(seed,key,face)
        c=play(c,[rng.randrange(width)])
    assert len(seen)==charges+3,(seed,len(seen))
    expected=min(3,sum(original[k] in ROLES for k in seen))
    actual=sum(stock(game(c)).get('custom:'+v,0) for v in ROLES.values())
    assert actual==expected==sum(original[k]!=v for k,v in seen.items()),(seed,actual,expected,seen)
    for _ in range(20):
        if not game(c)['gameSkillTest']:break
        c=play(c,[0])
    assert not game(c)['gameSkillTest'] and ids(c)==ids(b) and not bag(game(c))['setAsideChaosTokens'],seed
    rows.append(dict(seed=seed,charges=charges,position=pos,converted=actual,draws=len(seen)))
Path(os.environ.get('ARKHAM_STRESS_REPORT',r/'visual-tests/random0125.json')).write_text(json.dumps(rows,indent=2),encoding='utf8')
print('PASS',len(rows),sum(x['draws'] for x in rows),sum(x['converted'] for x in rows))