"""Prompt templates for self-defense and challenge generation."""
from .self_defense_prompt import (
    SELF_DEFENSE_SYSTEM_PROMPT,
    build_self_defense_prompt,
    build_simple_self_defense_prompt,
    extract_defense_narrative,
)
from .challenge_prompt import (
    CHALLENGE_SYSTEM_PROMPT,
    build_challenge_prompt,
    build_single_rule_challenge_prompt,
    build_rebuttal_challenge_prompt,
    extract_challenges_from_response,
)

__all__ = [
    "SELF_DEFENSE_SYSTEM_PROMPT",
    "build_self_defense_prompt",
    "build_simple_self_defense_prompt",
    "extract_defense_narrative",
    "CHALLENGE_SYSTEM_PROMPT",
    "build_challenge_prompt",
    "build_single_rule_challenge_prompt",
    "build_rebuttal_challenge_prompt",
    "extract_challenges_from_response",
]