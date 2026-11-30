"""S5 claim checks (PLAN.md v2 §3a). Each check is built to fail differently from the
generator: it compares against the raw field, never against the generator's own output.

    check_count(claimed, recounted)  PASS only if equal
    check_quote(quote, field_text)   PASS only if the exact quote occurs in the field text
                                     after HTML unescape (no case folding, no whitespace
                                     normalization, no tag stripping)
    check_absent(field_texts, kind)  PASS only if no field mentions the topic at all
    check_live(status)               200 -> live, 404/410 -> gone, anything else -> FAIL
"""
import html
import re

MAX_UNESCAPE_ROUNDS = 3  # Greenhouse content is HTML-escaped once more than its markup

# Broader than the generator's patterns on purpose: an "absent" claim fails if the
# field merely mentions the topic, even where the generator found no quotable sentence.
ABSENT_PATTERNS = {
    "sponsorship": re.compile(r"sponsor|visa|immigration|h-?1b|work authori[sz]ation", re.I),
    "pay": re.compile(r"[$€£]\s*\d|\d[\d,.]*\s*(?:usd|eur|gbp)\b|salary|pay range|base pay", re.I),
}


def unescape(text) -> str:
    """html.unescape until the text stops changing (at most MAX_UNESCAPE_ROUNDS)."""
    if not isinstance(text, str):
        return ""
    for _ in range(MAX_UNESCAPE_ROUNDS):
        once = html.unescape(text)
        if once == text:
            break
        text = once
    return text


def check_count(claimed, recounted) -> dict:
    ok = (recounted is not None and not isinstance(claimed, bool)
          and isinstance(claimed, int) and claimed == recounted)
    return {"type": "count", "result": "PASS" if ok else "FAIL",
            "claimed": claimed, "recounted": recounted}


def check_quote(quote, field_text) -> dict:
    if not isinstance(quote, str) or not quote:
        return {"type": "quote", "result": "FAIL", "quote": quote, "found_at": None,
                "reason": "empty or non-string quote"}
    at = unescape(field_text).find(quote)
    return {"type": "quote", "result": "PASS" if at >= 0 else "FAIL", "quote": quote,
            "found_at": at if at >= 0 else None}


def check_absent(field_texts, kind: str) -> dict:
    pattern = ABSENT_PATTERNS[kind]
    for i, text in enumerate(field_texts):
        plain = re.sub(r"<[^>]+>", " ", unescape(text))
        match = pattern.search(plain)
        if match:
            return {"type": "absent", "kind": kind, "result": "FAIL", "field_index": i,
                    "mention": match.group(0)}
    return {"type": "absent", "kind": kind, "result": "PASS", "fields_checked": len(field_texts)}


def check_live(status) -> dict:
    if status == 200:
        result = "live"
    elif status in (404, 410):
        result = "gone"
    else:
        result = "FAIL"
    return {"type": "live", "status": status, "result": result}
