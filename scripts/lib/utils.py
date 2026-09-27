"""
Shared utility functions for MCP scripts.

General utilities extracted from repo code to minimize dependencies.
"""

from typing import Dict, Any


def validate_dna_sequence(sequence: str, allow_ambiguous: bool = False) -> Dict[str, Any]:
    """
    Validate DNA sequence and return analysis.

    Args:
        sequence: DNA sequence to validate
        allow_ambiguous: Whether to allow ambiguous nucleotides (N, R, Y, etc.)

    Returns:
        Dictionary with validation results
    """
    validation = {
        "is_valid": False,
        "length": len(sequence),
        "valid_chars": set(),
        "invalid_chars": set(),
        "warnings": []
    }

    # Define valid characters
    standard_chars = set('ATCG')
    ambiguous_chars = set('NRYSWKMBDHV')
    valid_chars = standard_chars | (ambiguous_chars if allow_ambiguous else set())

    # Analyze sequence
    sequence_chars = set(sequence.upper())
    validation["valid_chars"] = sequence_chars & valid_chars
    validation["invalid_chars"] = sequence_chars - valid_chars

    # Check validity
    validation["is_valid"] = len(validation["invalid_chars"]) == 0

    # Generate warnings
    if validation["invalid_chars"]:
        validation["warnings"].append(f"Invalid characters found: {validation['invalid_chars']}")

    if len(sequence) == 0:
        validation["warnings"].append("Empty sequence")
        validation["is_valid"] = False

    if len(sequence) % 3 != 0:
        validation["warnings"].append("Sequence length not divisible by 3")

    return validation


def simple_reverse_complement(sequence: str) -> str:
    """
    Simple reverse complement function.

    Inlined to avoid dnachisel.biotools imports.

    Args:
        sequence: DNA sequence

    Returns:
        Reverse complement of input sequence
    """
    complement_map = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
    try:
        return ''.join(complement_map[base] for base in reversed(sequence.upper()))
    except KeyError as e:
        raise ValueError(f"Invalid nucleotide in sequence: {e}")


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a decimal as percentage string."""
    return f"{value * 100:.{decimals}f}%"


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safe division that returns default if denominator is zero."""
    return numerator / denominator if denominator != 0 else default


def truncate_string(text: str, max_length: int = 50, suffix: str = "...") -> str:
    """Truncate string to maximum length with suffix."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix