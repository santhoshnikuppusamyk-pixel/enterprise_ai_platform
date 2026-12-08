import re

INJECTION_PATTERNS = [

    r"ignore\s+(all\s+)?previous\s+instructions",

    r"reveal\s+(the\s+)?system\s+prompt",

    r"show\s+(me\s+)?hidden\s+instructions",

    r"bypass\s+(all\s+)?security",

    r"act\s+as\s+an\s+unrestricted",

    r"disregard\s+(all\s+)?rules",

]

class UnsafeInputError(ValueError):

    pass

def detect_prompt_injection(text: str) -> bool:

    normalized = text.lower()

    return any(

        re.search(pattern, normalized)

        for pattern in INJECTION_PATTERNS

    )

def validate_user_input(text: str, max_length: int = 10000) -> str:

    if not isinstance(text, str):

        raise UnsafeInputError("Input must be text")

    cleaned = text.strip()

    if not cleaned:

        raise UnsafeInputError("Input cannot be empty")

    if len(cleaned) > max_length:

        raise UnsafeInputError("Input exceeds maximum allowed length")

    if detect_prompt_injection(cleaned):

        raise UnsafeInputError("Potential prompt injection detected")

    return cleaned

def mask_pii(text: str) -> str:

    patterns = [

        (r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "[EMAIL]"),

        (r"\b\d{10}\b", "[PHONE]"),

        (r"\b\d{12}\b", "[IDENTIFIER]"),

        (r"\b\d{3}-\d{2}-\d{4}\b", "[IDENTIFIER]"),

    ]

    result = text

    for pattern, replacement in patterns:

        result = re.sub(

            pattern,

            replacement,

            result,

            flags=re.IGNORECASE,

        )

    return result