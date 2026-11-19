"""Local lexical analysis — pure stdlib, no AI, no external calls.

Extracts salient terms from research text for the journal recommendation
engine. The result is an honest, deterministic term-frequency ranking:
it is NOT topic modelling, NOT AI, and the UI must label it as
"local lexical analysis".
"""
import re

STOPWORDS = frozenset("""
a about above after again against all also am an and any are as at be because
been before being below between both but by can cannot could did do does doing
down during each few for from further had has have having he her here hers
herself him himself his how however i if in into is it its itself just like
me more most my myself no nor not now of off on once only or other our ours
ourselves out over own same she should so some such than that the their theirs
them themselves then there these they this those through to too under until
up very was we were what when where which while who whom why will with within
would you your yours yourself yourselves using used use based paper study
research article results show shows shown approach proposed propose novel
""".split())

_TOKEN = re.compile(r"[a-z][a-z\-']{2,}")


def salient_terms(text: str, limit: int = 12) -> list:
    """Rank lowercase tokens by frequency (deterministic: count, then
    length, then alphabetical). Returns at most `limit` terms."""
    tokens = _TOKEN.findall((text or "").lower())
    counts = {}
    for t in tokens:
        if t in STOPWORDS:
            continue
        counts[t] = counts.get(t, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    return [t for t, _ in ranked[:limit]]


def bigrams(text: str, limit: int = 3) -> list:
    """Rank adjacent non-stopword word pairs ("deep learning") by frequency.

    Provider searches use AND semantics, so a long term list matches
    nothing; precise two-word phrases give focused, relevant candidate
    journals instead.
    """
    tokens = [t for t in _TOKEN.findall((text or "").lower())
              if t not in STOPWORDS]
    counts = {}
    for a, b in zip(tokens, tokens[1:]):
        phrase = f"{a} {b}"
        counts[phrase] = counts.get(phrase, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    return [p for p, _ in ranked[:limit]]
