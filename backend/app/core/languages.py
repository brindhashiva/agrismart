"""Language registry mirrored from documentation/LANGUAGE_SUPPORT.md.

Only validated languages may be persisted as a user preference; the remaining
registered languages stay planned and are rejected here (not silently stored), so the
backend never records an unvalidated capability.
"""

from __future__ import annotations

VALIDATED_LANGUAGE_CODES: frozenset[str] = frozenset({"en"})

REGISTERED_LANGUAGE_CODES: frozenset[str] = VALIDATED_LANGUAGE_CODES | frozenset(
    {
        "hi", "bn", "mr", "te", "ta", "gu", "ur", "kn", "or", "ml", "pa", "as",
        "mai", "sa", "sat", "sd", "kok", "ne", "mni", "brx", "doi", "ks",
    }
)


def is_valid_preference(code: str) -> bool:
    return code in VALIDATED_LANGUAGE_CODES
