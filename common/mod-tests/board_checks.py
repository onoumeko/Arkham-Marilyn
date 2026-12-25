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
