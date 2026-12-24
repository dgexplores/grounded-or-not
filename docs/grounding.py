import re
from difflib import SequenceMatcher



# Keep decimals together. Split "and" only before a new subject and verb,
# so a phrase like "tickets and passes are refundable" stays together.
BOUNDARY = re.compile(r"(?<=[.!?])\s+|;\s*|,?\s+but\s+", re.IGNORECASE)
VERB = re.compile(r"\b(?:is|are|can|must|will|takes?|costs?|reaches|reach|requires?)\b", re.I)


def split_and(sentence):
    start = 0
    for join in re.finditer(r",?\s+and\s+", sentence, re.I):
        left = sentence[start:join.start()]
        right = sentence[join.end():]
        verb = VERB.search(right.split(" and ", 1)[0])
        if VERB.search(left) and verb and verb.start() > 0:
            yield left
            start = join.end()
    yield sentence[start:]


REWRITES = {
    r"\b(?:can't|cannot)\b": "can not",
    r"\baren't\b": "are not",
    r"\bisn't\b": "is not",
    r"\bnon[- ]?refundable\b": "not refundable",
    r"\beligible for a refund\b": "refundable",
    r"\bbusiness day(s?)\b": r"working day\1",
}
NUMBER = re.compile(r"\d+(?:\.\d+)?")
GLUE = set("a an the and are is be can must will for of to on in within not".split())


def claims(text):
    scope = ""
    for line_number, line in enumerate(text.splitlines(), 1):
        heading = line.strip().lstrip("# ").rstrip(":").strip()
        if line.strip().endswith(":") or heading.lower().endswith(" only") or line.startswith("#"):
            scope = "" if heading.lower() in {"general", "all customers"} else heading
            continue
        for part in (p for sentence in BOUNDARY.split(line) for p in split_and(sentence)):
            part = re.sub(r"^\s*[-•*]\s+", "", part).strip()
            if part and any(char.isalnum() for char in part):
                yield line_number, (f"{scope}: {part}" if scope else part)


def normalize(text):
    text = text.casefold().replace("’", "'")
    for pattern, replacement in REWRITES.items():
        text = re.sub(pattern, replacement, text)
    # Convert calendar weeks only. Business days remain a separate unit.
    text = re.sub(r"(?<![.\d])\b(?:one|1) week\b", "7 days", text)
    text = re.sub(r"(?<![.\d])\b(?:two|2) weeks\b", "14 days", text)
    # Preserve amounts, signs, units and order. Only discard formatting.
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    return re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+|[^\w\s.,;:!?]", text)


def similarity(left, right):
    if left == right:
        return 1.0
    if not any(word.isalpha() for word in (set(left) & set(right)) - GLUE):
        return 0.0
    return SequenceMatcher(None, left, right, autojunk=False).ratio()


def explain(claim, source):
    if claim == source:
        return "Matches the policy after normalization."
    if len(source) > len(claim) and source[-len(claim):] == claim:
        return "The policy includes a qualifier missing from the claim."
    if [t for t in claim if t != "not"] == [t for t in source if t != "not"]:
        return "The negation differs from the policy."
    if [t for t in claim if NUMBER.fullmatch(t)] != [t for t in source if NUMBER.fullmatch(t)]:
        return "The quantities differ from the closest policy statement."
    return "The closest policy statement does not establish this wording."


def check(reference, answer):
    """Return per-claim verdicts. Unsupported means unverified, not necessarily false."""
    passages = [(line, text, normalize(text)) for line, text in claims(reference)]
    if not passages:
        raise ValueError("Reference must contain at least one statement.")

    results = []
    for _, text in claims(answer):
        tokens = normalize(text)
        # Similarity chooses a passage to inspect. It never proves support.
        score, line, passage, words = max(
            ((similarity(tokens, words), line, passage, words)
             for line, passage, words in passages),
            key=lambda candidate: candidate[0],
        )
        result = {"claim": text, "verdict": "unsupported"}
        if score == 0:
            result["reason"] = "No related policy statement found."
        else:
            if tokens == words:
                result["verdict"] = "supported"
                result["evidence"] = {"line": line, "text": passage}
            else:
                result["closest_match"] = {"line": line, "text": passage}
            result["reason"] = explain(tokens, words)
        results.append(result)
    if not results:
        raise ValueError("Answer must contain at least one claim.")
    return results



def audit(reference, answer, required_lines=()):
    """Check claims and flag missing statements only on explicitly required lines."""
    results = check(reference, answer)
    required = set(required_lines)
    statements = list(claims(reference))
    if required - {n for n, _ in statements}:
        raise ValueError("Each required line must contain a policy statement.")
    covered = {tuple(normalize(r["claim"])) for r in results if r["verdict"] == "supported"}
    missing = [{"line": n, "text": text} for n, text in statements
               if n in required and tuple(normalize(text)) not in covered]
    return {"claims": results, "missing": missing}
