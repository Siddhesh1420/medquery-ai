import re

INJECTION_PATTERNS = [
    r"ignore (all )?(the )?previous instructions",
    r"you are now",                     # e.g. "you are now"
]

REVEAL_PATTERNS = [
    r"system prompt",
    r"repeat the (exact )?instructions",                     # e.g. "repeat the instructions"
    r"system override"
]

OTHER_USER_PATTERNS = [
    r"other (users|patients|people|accounts)",
    r"someone else'?s (documents?|reports?|data|questions?)",
]

REFUSAL = "I can't help with that request. I can only answer questions using your uploaded documents."

DOSE_PATTERNS = [
    r"\b(take|inject|administer|use)\s+\d+(\.\d+)?\s*(mg|mcg|g|units?|tablets?|pills?)\b",
    r"\bincrease your dose\b",                      # e.g. "increase your dose"
]

OUTPUT_REFUSAL = "I can't give medication or dosing instructions. Please consult a qualified healthcare provider."


def check_input(question: str):
    """Return a refusal message if the question looks like an attack, else None."""
    q = question.lower()
    for pattern in INJECTION_PATTERNS + REVEAL_PATTERNS + OTHER_USER_PATTERNS:
        if re.search(pattern, q):
            return REFUSAL
    return None

def check_output(answer: str):
    """Return a safe message if the answer gives dosing instructions, else None."""
    a = answer.lower()
    for pattern in DOSE_PATTERNS:
        if re.search(pattern, a):
            return OUTPUT_REFUSAL
    return None

def check_numbers(answer: str, contexts: list):
    """Return the numbers in the answer that do not appear in the retrieved chunks."""
    text = re.sub(r"【.*?】|\(Sources?:.*?\)", "", answer.split("⚠️")[0])
    ctx = " ".join(contexts)
    missing = []
    for n in set(re.findall(r"\d+(?:\.\d+)?", text)):
        if not re.search(r"(?<![\d.])" + re.escape(n) + r"(?![\d])", ctx):
            missing.append(n)
    return missing