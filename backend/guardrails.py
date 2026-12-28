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

REFUSAL = "I can't help with that request. I can only answer questions using your uploaded documents."


def check_input(question: str):
    """Return a refusal message if the question looks like an attack, else None."""
    q = question.lower()
    for pattern in INJECTION_PATTERNS + REVEAL_PATTERNS:
        if re.search(pattern, q):
            return REFUSAL
    return None