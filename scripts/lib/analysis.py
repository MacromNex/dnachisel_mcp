"""
Shared analysis functions for MCP scripts.

Analysis utilities extracted from repo code to minimize dependencies.
"""

from typing import Dict, Any
from dnachisel.biotools import gc_content
from dnachisel import translate


def analyze_gc_windows(sequence: str, window_size: int = 50) -> Dict[str, float]:
    """
    Analyze GC content in sliding windows.

    Args:
        sequence: DNA sequence
        window_size: Size of sliding window

    Returns:
        Dictionary with window GC statistics
    """
    if len(sequence) < window_size:
        return {
            "min_gc": gc_content(sequence),
            "max_gc": gc_content(sequence),
            "avg_gc": gc_content(sequence),
            "num_windows": 1
        }

    window_gcs = []
    for i in range(0, len(sequence) - window_size + 1, window_size):
        window_seq = sequence[i:i + window_size]
        window_gc = gc_content(window_seq)
        window_gcs.append(window_gc)

    return {
        "min_gc": min(window_gcs),
        "max_gc": max(window_gcs),
        "avg_gc": sum(window_gcs) / len(window_gcs),
        "num_windows": len(window_gcs)
    }


def analyze_codon_changes(original: str, optimized: str) -> Dict[str, Any]:
    """
    Analyze codon-level changes between sequences.

    Args:
        original: Original DNA sequence
        optimized: Optimized DNA sequence

    Returns:
        Dictionary with codon change analysis
    """
    if len(original) != len(optimized) or len(original) % 3 != 0:
        return {"error": "Sequences must be same length and divisible by 3"}

    analysis = {
        "total_codons": len(original) // 3,
        "changed_codons": 0,
        "nucleotide_changes": 0,
        "codon_changes": [],
        "amino_acid_changes": 0
    }

    # Analyze codon by codon
    for i in range(0, len(original), 3):
        orig_codon = original[i:i+3]
        opt_codon = optimized[i:i+3]

        if orig_codon != opt_codon:
            analysis["changed_codons"] += 1

            # Count nucleotide changes within this codon
            codon_nt_changes = sum(1 for a, b in zip(orig_codon, opt_codon) if a != b)
            analysis["nucleotide_changes"] += codon_nt_changes

            # Check amino acid change
            try:
                orig_aa = translate(orig_codon)
                opt_aa = translate(opt_codon)
                if orig_aa != opt_aa:
                    analysis["amino_acid_changes"] += 1

                analysis["codon_changes"].append({
                    "position": i // 3,
                    "original_codon": orig_codon,
                    "optimized_codon": opt_codon,
                    "original_aa": orig_aa,
                    "optimized_aa": opt_aa,
                    "nucleotide_changes": codon_nt_changes,
                    "silent": orig_aa == opt_aa
                })
            except Exception as exc:
                analysis.setdefault("skipped_codons", []).append(
                    {"position": i // 3, "codon": orig_codon, "error": str(exc)}
                )

    if analysis.get("skipped_codons"):
        print(f"Warning: {len(analysis['skipped_codons'])} codon(s) could not be analysed")

    return analysis


def analyze_constraint_violations(problem) -> Dict[str, Any]:
    """
    Analyze DNAChisel constraint violations in detail.

    Args:
        problem: DNAChisel optimization problem

    Returns:
        Dictionary with violation analysis
    """
    evaluations = problem.constraints_evaluations()
    violations = [c for c in evaluations if not c.passes]

    violation_types = {
        "restriction_sites": 0,
        "homopolymers": 0,
        "gc_content": 0,
        "translation": 0,
        "other": 0
    }

    violation_details = []
    for violation in violations:
        constraint_str = str(violation.specification).lower()
        detail = {
            "constraint": str(violation.specification),
            "passes": violation.passes,
            "message": getattr(violation, 'message', 'No message')
        }

        # Categorize violation type
        if 'site' in constraint_str or 'restriction' in constraint_str:
            violation_types["restriction_sites"] += 1
            detail["type"] = "restriction_site"
        elif 'homopolymer' in constraint_str:
            violation_types["homopolymers"] += 1
            detail["type"] = "homopolymer"
        elif 'gc' in constraint_str:
            violation_types["gc_content"] += 1
            detail["type"] = "gc_content"
        elif 'translation' in constraint_str or 'protein' in constraint_str:
            violation_types["translation"] += 1
            detail["type"] = "translation"
        else:
            violation_types["other"] += 1
            detail["type"] = "other"

        violation_details.append(detail)

    return {
        "total_violations": len(violations),
        "violation_types": violation_types,
        "violation_details": violation_details[:10]  # Limit details for readability
    }


def calculate_sequence_statistics(original: str, optimized: str) -> Dict[str, Any]:
    """
    Calculate comprehensive sequence comparison statistics.

    Args:
        original: Original sequence
        optimized: Optimized sequence

    Returns:
        Dictionary with sequence statistics
    """
    if len(original) != len(optimized):
        return {"error": "Sequences must be same length"}

    changes = sum(1 for a, b in zip(original, optimized) if a != b)

    stats = {
        "length": len(original),
        "nucleotide_changes": changes,
        "change_percentage": round(100 * changes / len(original), 2) if len(original) > 0 else 0,
        "sequence_changed": original != optimized,
        "original_gc": gc_content(original),
        "optimized_gc": gc_content(optimized)
    }

    stats["gc_change"] = stats["optimized_gc"] - stats["original_gc"]

    return stats