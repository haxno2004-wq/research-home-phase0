"""Deterministic writing-quality report (Phase 4b).

This is NOT an AI detector and NOT an automatic rewriter. It computes simple,
reproducible indicators from the text the author provides: sentence length,
an estimated readability score, heuristic passive-voice indicators, citation
marker counts and overused words. The UI presents them as suggestions only.
"""
import re

from research_hub.textproc import STOPWORDS

DISCLAIMER = ("Deterministic writing-quality indicators only. This is not an AI "
              "detector, not a plagiarism check and not a judgement of your "
              "research. The app does not rewrite your text.")

_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")
_VOWELS = re.compile(r"[aeiouy]+")
_PASSIVE = re.compile(
    r"\b(?:am|is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?"
    r"(\w+(?:ed|en)|done|made|shown|found|given|taken|written|known|used|"
    r"seen|held|built|sent|left|kept)\b", re.IGNORECASE)
_CITE_NUM = re.compile(r"\[\d+(?:\s*[-,–]\s*\d+)*\]")
_CITE_AUTHOR = re.compile(
    r"\([A-Z][A-Za-z'\-]+(?:\s+(?:et\s+al\.?|and\s+[A-Z][A-Za-z'\-]+))?,?"
    r"\s+(?:19|20)\d{2}[a-z]?\)")
_CITE_TEX = re.compile(r"\\cite[a-zA-Z]*\{[^}]*\}")


def _sentences(text: str) -> list:
    parts = [s.strip() for s in _SENTENCE.split(text or "") if s.strip()]
    return parts


def _syllables(word: str) -> int:
    w = word.lower().strip("'-")
    if not w:
        return 0
    count = len(_VOWELS.findall(w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and count > 1:
        count -= 1
    return max(1, count)


def _examples(sentences: list, pattern, limit: int = 5) -> list:
    out = []
    for s in sentences:
        if pattern.search(s):
            out.append(s if len(s) <= 220 else s[:217].rstrip() + "…")
            if len(out) >= limit:
                break
    return out


def analyze(text: str) -> dict:
    text = text or ""
    if len(_WORD.findall(text)) < 30:
        raise ValueError(
            "At least 30 words of text are needed for a writing-quality report")
    sentences = _sentences(text)
    words = _WORD.findall(text)
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    sent_lengths = [len(_WORD.findall(s)) for s in sentences]
    avg_sentence = sum(sent_lengths) / len(sent_lengths) if sent_lengths else 0
    syllables = sum(_syllables(w) for w in words)
    wps = len(words) / len(sentences) if sentences else 0
    spw = syllables / len(words) if words else 0
    flesch = 206.835 - 1.015 * wps - 84.6 * spw
    flesch = max(0.0, min(100.0, flesch))
    if flesch >= 80:
        level = "easy to read"
    elif flesch >= 60:
        level = "plain English"
    elif flesch >= 30:
        level = "difficult"
    else:
        level = "very difficult"

    passive_sentences = sum(1 for s in sentences if _PASSIVE.search(s))
    passive_pct = (100 * passive_sentences / len(sentences)) if sentences else 0
    cite_num = len(_CITE_NUM.findall(text))
    cite_author = len(_CITE_AUTHOR.findall(text))
    cite_tex = len(_CITE_TEX.findall(text))
    cites = cite_num + cite_author + cite_tex

    counts = {}
    for w in words:
        lw = w.lower()
        if lw in STOPWORDS or len(lw) < 5:
            continue
        counts[lw] = counts.get(lw, 0) + 1
    overused = sorted(
        [(w, c) for w, c in counts.items() if c >= 5 and c >= max(5, len(words) // 300)],
        key=lambda wc: (-wc[1], wc[0]))[:5]

    over_40 = sum(1 for n in sent_lengths if n > 40)
    over_60 = sum(1 for n in sent_lengths if n > 60)

    suggestions = []
    if avg_sentence > 25:
        suggestions.append(
            f"Average sentence length is {avg_sentence:.1f} words. Consider "
            "splitting long sentences to improve readability.")
    if over_40:
        suggestions.append(
            f"{over_40} sentence(s) exceed 40 words"
            + (f" ({over_60} exceed 60)" if over_60 else "")
            + " — check that each still reads clearly.")
    if passive_pct > 25:
        suggestions.append(
            f"Passive-voice indicators appear in {passive_pct:.0f}% of sentences. "
            "Active voice is often clearer, but passive voice is normal in methods "
            "sections — review, do not blanket-change.")
    if cites == 0:
        suggestions.append(
            "No in-text citation markers were detected ([1], (Author, 2020) or "
            "\\cite{...}). If this section cites sources, add them; if it is a "
            "non-citing section, this is expected.")
    if flesch < 30:
        suggestions.append(
            "The estimated readability score is low. Technical terms are often "
            "unavoidable; check sentence structure rather than simplifying terms.")
    for w, c in overused:
        suggestions.append(
            f"\"{w}\" appears {c} times — confirm the repetition is intentional.")
    if not suggestions:
        suggestions.append(
            "No deterministic issues were flagged. This is not a guarantee of "
            "quality and does not replace peer or editorial review.")

    return {
        "words": len(words),
        "sentences": len(sentences),
        "paragraphs": len(paragraphs),
        "avg_sentence_words": round(avg_sentence, 1),
        "longest_sentence_words": max(sent_lengths) if sent_lengths else 0,
        "sentences_over_40": over_40,
        "sentences_over_60": over_60,
        "avg_word_length": round(sum(len(w) for w in words) / len(words), 2)
        if words else 0,
        "flesch_reading_ease": round(flesch, 1),
        "readability_level": level,
        "readability_note": "Estimated with the Flesch Reading Ease formula "
                            "(syllables approximated heuristically).",
        "passive_indicators": passive_sentences,
        "passive_pct": round(passive_pct, 1),
        "passive_examples": _examples(sentences, _PASSIVE),
        "citation_markers": cites,
        "citation_breakdown": {"numeric": cite_num, "author_year": cite_author,
                               "latex": cite_tex},
        "overused_words": [{"word": w, "count": c} for w, c in overused],
        "suggestions": suggestions,
        "disclaimer": DISCLAIMER,
    }
