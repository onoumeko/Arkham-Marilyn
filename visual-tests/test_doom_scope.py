"""Verify that changing the threshold never changes physical doom reads."""
import copy
from pathlib import Path
import subprocess
import sys
import unittest


class DoomScope(unittest.TestCase):
    def test_physical_doom(self):
        # test_signature initializes its own engine, separate from the suite.
        subprocess.run([sys.executable, "-B", str(Path(__file__).resolve())], check=True)


def boards(board, n, x):
    """Same physical board, with and without an active Deal."""
    branches=[]
    for active in (False,True):
        b=copy.deepcopy(board)
        g=d.game(b)
        d.hearts(g,x)
        if not active:
            b["snapshot"]["queue"].insert(0,t("QuietlyRemoveFromGame",t("AssetTarget",d.asset(g,d.DEAL)["id"])))
        d.agenda(g)["doom"]=n-x
        next(iter(g["gameEntities"]["locations"].values()))["tokens"].append(["Doom",x])
        v=d.play(b,[0,0])
        assert d.game(v)["gameRunWindows"] and ":marilyn:098" not in str(v)
        assert bool(d.asset(d.game(v),d.DEAL))==active
        branches.append(v)
    return branches


def results(v):
    for _ in range(10):
        opts = d.labels(v)
        if "SkillTestApplyResultsButton" in opts:
            return d.game(v)["gameSkillTestResults"]
        v = d.play(v, [next(s for s in ("SkipTriggersButton", "StartSkillTestButton") if s in opts)])
    raise AssertionError(d.labels(v))


def skull(v):
    v = copy.deepcopy(v)
    d.game(v)["gameMode"]["That"]["chaosBag"]["forceDraw"] = ["Skull"]
    j = next(i for i,c in enumerate(d.choices(v)) if c.get("ability", {}).get("index")==103)
    v = d.play(v, [j])
    j = next(i for i,c in enumerate(d.choices(v)) if "c05034" in str(c))
    r = results(d.play(v, [j]))
    return tuple(r["skillTestResults"+k] for k in ("ChaosTokensValue","IconValue","Success"))


def beast(v, source):
    z = copy.deepcopy(v)
    e = d.install(d.game(z), source, d.enemy(source), "c05220")
    u = d.game(d.play(z, [0]))
    mods = {m["type"]["tag"]:m["type"].get("contents") for k,ms in u["gameModifiers"]
            if k == t("EnemyTarget", e["id"]) for m in ms}
    return tuple(mods[k] for k in ("EnemyFight","EnemyEvade","DamageDealt","HorrorDealt"))


def invasion(v):
    v = copy.deepcopy(v)
    g = d.game(v)
    c = g["gameMode"]["That"]["encounterDeck"][0]
    c.update(cardCode="c10650", originalCardCode="c10650")
    g["gameCards"][c["id"]] = t("EncounterCard", c)
    v = d.play(v, ["EndTurnButton"])
    for _ in range(12):
        g = d.game(v)
        if g["gameSkillTest"]:
            source = g["gameSkillTest"]["source"]
            assert g["gameEntities"]["treacheries"][source["contents"]]["cardCode"] == "c10650"
            g["gameMode"]["That"]["chaosBag"]["forceDraw"] = ["Zero"]
            return results(v)["skillTestResultsDifficulty"]
        opts = d.labels(v)
        v = d.play(v, [next((s for s in ("$mod.marilyn.pay","SkipTriggersButton") if s in opts),0)])
    raise AssertionError("10650 did not start")


def verify():
    study = d.prepare()
    source = d.game(d.ghoul("追随者"))
    b = ts.begin(d.decks[3], True, "c03200")
    for _ in range(42):
        opts = d.labels(b)
        if "EndTurnButton" in opts:
            break
        b = d.play(b, ["$label.doneWithMulligan" if "$label.doneWithMulligan" in opts
                       else 0 if opts else t("Answer", {"choice":0})])
    g = d.game(b)
    d.seat_deal(g, study)
    card = d.inv(g)["hand"][0]
    card["contents"].update(cardCode="c05034", originalCardCode="c05034")
    g["gameCards"][card["contents"]["id"]] = card
    for n,x in [(1,1),(2,2),(3,1),(3,2),(4,3),(5,4),(6,1),(6,2),(7,1),(8,4)]:
        pair = boards(b,n,x)
        tests = [skull(v) for v in pair]
        buffs = [beast(v,source) for v in pair]
        for i,k in enumerate((n,n)):
            assert tests[i][:2] == (-min(k,5),1+int(k>=3)+int(k>=6)), (n,x,tests)
            assert buffs[i] == (k//2,)*4, (n,x,buffs)
        assert tests[0] == tests[1]
        if (n,x)==(2,2):
            assert [r[2] for r in tests] == [False,False]
        if (n,x)==(3,1):
            triggers = []
            for v in pair:
                u = d.play(v, ["EndTurnButton",0,"$mod.marilyn.pay"])
                triggers.append(any(c.get("ability",{}).get("cardCode")=="c03205" for c in d.choices(u)))
            assert triggers == [True,True], triggers
            print("03205 round-end trigger",triggers)
        print(n,x,tests,[m[0] for m in buffs],flush=True)
    # Allow both branches to reach the encounter draw with identical physical doom.
    d.agenda(d.game(study))["doomThreshold"]=t("Static",6)
    difficulties = [invasion(v) for v in boards(study,2,2)]
    assert difficulties == [2,2], difficulties
    print("10650 difficulty", difficulties)
    # Normal counting, live threshold bonus on a threshold check, then a fresh test.
    g["gameMode"]["That"]["standaloneCampaignLog"]["recordedCounts"] = []
    v = boards(b,6,2)[1]
    assert "OtherDoomSubtracts" not in str(d.game(v)["gameModifiers"])
    d.inv(d.game(v))["remainingActions"] = 3
    z = d.check(v,4,False)
    assert ":marilyn:098" not in str(z) and d.game(z)["gameRunWindows"]
    assert skull(z)==skull(v)
    print("PASS physical doom unchanged during live threshold bonus")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import test_deal as d
    import test_signature as ts
    from rules import t
    verify()
