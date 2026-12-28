"""Headless board helpers for player and encounter tests."""
from copy import deepcopy

def token_ids(bag):
    return sorted((t['chaosTokenId'], t['chaosTokenFace']) for t in bag['chaosTokens'])

def queued(save, *messages):
    snapshot = deepcopy(save)
    snapshot['snapshot']['queue'][:0] = messages
    return snapshot

def entities(game, kind, codes):
    return [item for item in game['gameEntities'][kind].values() if item['cardCode'] in codes]


def read_view(engine, save, player, *, answer=None):
    """Return (player game view, optional next save) without mutating the caller's fixture.

    With an answer, read the very first view before exporting or reimporting.
    Pass an explicit player ID even when only one seat has a pending question.
    """
    state = engine.call("import", save=save)
    try:
        if answer is not None:
            old = state["session"]
            state = engine.call("answer", session=old, revision=state["revision"],
                                player=player, answer=answer)
            if old != state["session"]:
                engine.call("release", session=old)
        view = engine.call("view", session=state["session"], revision=state["revision"],
                           player=player)["game"]
        result = engine.call("export", session=state["session"])["save"] if answer is not None else None
        return view, result
    finally:
        engine.call("release", session=state["session"])
