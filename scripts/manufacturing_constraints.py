#!/usr/bin/env python3
"""
Script: manufacturing_constraints.py
Description: Optimize DNA sequences to meet DNA synthesis provider constraints

Original Use Case: examples/use_case_4_manufacturing_constraints.py
Dependencies Removed: None (minimal dependencies already)
Dependencies Minimized: Only essential dnachisel imports

Usage:
    python scripts/manufacturing_constraints.py --input <input_file> --output <output_file> --provider <provider>

Example:
    python scripts/manufacturing_constraints.py --input examples/data/sample_gene.fasta --output results/gen9_compliant.fasta --provider gen9
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
from pathlib import Path
from typing import Union, Optional, Dict, Any, List
import json
import sys

# Essential DNAChisel imports
from dnachisel import (
    DnaOptimizationProblem,
    AvoidPattern,
    EnforceGCContent,
    HomopolymerPattern,
    random_dna_sequence
)

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "default_provider": "gen9",
    "available_providers": ["gen9", "idtdna", "twist", "genscript"],
    "default_sequence_length": 2000,
    "output_format": "fasta"
}

# Provider-specific constraints
PROVIDER_CONSTRAINTS = {
    "gen9": {
        "description": "Gen9 synthesis constraints",
        "restrictions": ["BsaI_site", "AarI_site"],
        "homopolymers": {"A": 9, "T": 9, "G": 6, "C": 6},
        "gc_global": (0.40, 0.65),
        "gc_window": (0.25, 0.80, 100)
    },
    "idtdna": {
        "description": "IDT DNA synthesis constraints",
        "restrictions": ["BsaI_site", "BsmBI_site", "BbsI_site"],
        "homopolymers": {"A": 6, "T": 6, "G": 6, "C": 6},
        "gc_global": (0.25, 0.75),
        "gc_window": (0.15, 0.85, 50)
    },
    "twist": {
        "description": "Twist Bioscience synthesis constraints",
        "restrictions": ["BsaI_site", "BsmBI_site", "BbsI_site", "BtgZI_site"],
        "homopolymers": {"A": 8, "T": 8, "G": 5, "C": 5},
        "gc_global": (0.30, 0.70),
        "gc_window": (0.20, 0.80, 75)
    },
    "genscript": {
        "description": "GenScript synthesis constraints",
        "restrictions": ["BsaI_site", "BsmBI_site", "BbsI_site"],
        "homopolymers": {"A": 6, "T": 6, "G": 6, "C": 6},
        "gc_global": (0.30, 0.70),
        "gc_window": (0.20, 0.80, 50)
    }
}

# ==============================================================================
# Inlined Utility Functions (simplified from repo)
# ==============================================================================
def load_fasta(file_path: Path) -> str:
    """Load DNA sequence from FASTA file."""
    try:
        with open(file_path, 'r') as f:
            content = f.read().strip()
            if content.startswith('>'):
                lines = content.split('\n')
                sequence = ''.join(lines[1:]).replace(' ', '').replace('\n', '')
            else:
                sequence = content.replace('\n', '').replace(' ', '')

            # Validate DNA sequence
            valid_chars = set('ATCG')
            if not all(c.upper() in valid_chars for c in sequence):
                raise ValueError("Invalid DNA sequence - contains non-ATCG characters")

            return sequence.upper()
    except Exception as e:
        raise FileNotFoundError(f"Could not load sequence from {file_path}: {e}")

def save_fasta(sequence: str, file_path: Path, header: str = "manufacturing_compliant_sequence") -> None:
    """Save DNA sequence to FASTA file."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        f.write(f">{header}\n")
        # Write sequence in 80 character lines
        for i in range(0, len(sequence), 80):
            f.write(sequence[i:i+80] + '\n')

def create_provider_constraints(provider: str) -> List:
    """Create DNAChisel constraints for specific provider."""
    if provider not in PROVIDER_CONSTRAINTS:
        raise ValueError(f"Unknown provider '{provider}'. Available: {list(PROVIDER_CONSTRAINTS.keys())}")

    provider_config = PROVIDER_CONSTRAINTS[provider]
    constraints = []

    # Restriction sites
    for restriction_site in provider_config["restrictions"]:
        try:
            constraints.append(AvoidPattern(restriction_site))
        except Exception as e:
            print(f"Warning: Could not create constraint for {restriction_site}: {e}")

    # Homopolymers
    for nucleotide, max_length in provider_config["homopolymers"].items():
        try:
            constraints.append(AvoidPattern(HomopolymerPattern(nucleotide, max_length)))
        except Exception as e:
            print(f"Warning: Could not create homopolymer constraint for {nucleotide}: {e}")

    # Global GC content
    gc_min, gc_max = provider_config["gc_global"]
    try:
        constraints.append(EnforceGCContent(gc_min, gc_max))
    except Exception as e:
        print(f"Warning: Could not create global GC constraint: {e}")

    # Local GC content (sliding window)
    gc_win_min, gc_win_max, window_size = provider_config["gc_window"]
    try:
        constraints.append(EnforceGCContent(gc_win_min, gc_win_max, window=window_size))
    except Exception as e:
        print(f"Warning: Could not create window GC constraint: {e}")

    return constraints

def analyze_constraint_violations(problem) -> Dict[str, Any]:
    """Analyze constraint violations in detail."""
    evaluations = problem.constraints_evaluations()
    violations = [c for c in evaluations if not c.passes]

    violation_types = {
        "restriction_sites": 0,
        "homopolymers": 0,
        "gc_content": 0,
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

        if 'site' in constraint_str or 'restriction' in constraint_str:
            violation_types["restriction_sites"] += 1
            detail["type"] = "restriction_site"
        elif 'homopolymer' in constraint_str or 'aaaa' in constraint_str or 'tttt' in constraint_str or 'gggg' in constraint_str or 'cccc' in constraint_str:
            violation_types["homopolymers"] += 1
            detail["type"] = "homopolymer"
        elif 'gc' in constraint_str:
            violation_types["gc_content"] += 1
            detail["type"] = "gc_content"
        else:
            violation_types["other"] += 1
            detail["type"] = "other"

        violation_details.append(detail)

    return {
        "total_violations": len(violations),
        "violation_types": violation_types,
        "violation_details": violation_details[:10]  # Limit details for readability
    }

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def _looks_like_dna(text: str) -> bool:
    """Return True if the string is a raw nucleotide sequence (any length).

    Used so short sequences (<= 10 nt) are not mistaken for file paths.
    """
    cleaned = "".join(str(text).split()).upper()
    if not cleaned:
        return False
    if "/" in str(text) or "\\" in str(text):
        return False
    return set(cleaned) <= set("ATCGUNRYSWKMBDHV")


def _path_exists(path) -> bool:
    """True only if ``path`` exists, without raising on an over-long name.

    A DNA sequence string is not a filesystem path: on Linux a single name
    longer than 255 bytes makes ``Path.exists()`` raise ``OSError``
    (ENAMETOOLONG) instead of returning False, which must fall through to the
    sequence branch instead of crashing the tool.
    """
    try:
        return path.exists()
    except (OSError, ValueError):
        return False


def run_manufacturing_constraints(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    provider: Optional[str] = None,
    sequence_length: Optional[int] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Optimize DNA sequences to meet DNA synthesis provider constraints.

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        provider: DNA synthesis provider ("gen9", "idtdna", "twist", "genscript")
        sequence_length: Length for random sequence generation (if no input)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Manufacturing-compliant DNA sequence
            - output_file: Path to output file (if saved)
            - metadata: Optimization metadata
            - statistics: Manufacturing constraint statistics

    Example:
        >>> result = run_manufacturing_constraints("input.fasta", provider="gen9")
        >>> print(f"Fixed {result['statistics']['initial_violations']} violations")
    """
    # Setup
    input_path = Path(input_file) if isinstance(input_file, (str, Path)) else None
    if isinstance(input_file, str) and not input_file.strip():
        raise ValueError(
            "Input is empty: provide a FASTA file path or a DNA sequence string"
        )

    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}
    # Validate merged config values (CLI and --config go through here)
    _fmt = config.get("output_format")
    if _fmt is not None and str(_fmt).lower() != "fasta":
        raise ValueError(
            f"Config key 'output_format' must be 'fasta' (only FASTA output is "
            f"implemented; got {_fmt!r})"
        )
    for _key in ['default_sequence_length']:
        _val = config.get(_key)
        if _val is not None and (isinstance(_val, bool) or not isinstance(_val, (int, float))):
            raise ValueError(f"Config key '{_key}' must be a number (got {type(_val).__name__})")
    if config.get("available_providers") is not None and not isinstance(config["available_providers"], list):
        raise ValueError(f"Config key 'available_providers' must be a list (got {type(config['available_providers']).__name__})")
    if config.get("default_provider") is not None and not isinstance(config["default_provider"], str):
        raise ValueError(f"Config key 'default_provider' must be a string (got {type(config['default_provider']).__name__})")
    if config.get("default_sequence_length") is not None and config["default_sequence_length"] < 1:
        raise ValueError(f"Random sequence length must be >= 1 (got {config['default_sequence_length']})")


    # Override config with direct parameters
    if provider is not None:
        config["default_provider"] = provider
    if sequence_length is not None:
        config["default_sequence_length"] = sequence_length

    # Validate provider
    if config["default_provider"] not in config["available_providers"]:
        raise ValueError(f"Provider '{config['default_provider']}' not available. Choose from: {config['available_providers']}")

    # Load input sequence
    if input_path and _path_exists(input_path):
        sequence = load_fasta(input_path)
        input_source = str(input_path)
    elif isinstance(input_file, str) and _looks_like_dna(input_file):
        sequence = input_file.upper().replace(' ', '').replace('\n', '')
        ambiguous = sorted(set(sequence) - set("ATCG"))
        if ambiguous:
            raise ValueError(
                f"Input sequence contains unsupported characters {ambiguous}; "
                "only A, T, G, C are supported (ambiguous IUPAC codes such as N "
                "are not)."
            )
        input_source = "direct_sequence"
    elif input_file:
        # A path/sequence WAS given but cannot be resolved - do not silently
        # substitute a random sequence for it.
        text = str(input_file)
        if any(sep in text for sep in ("/", "\\")) or Path(text).suffix:
            raise FileNotFoundError(f"Input file not found: {input_file}")
        raise ValueError(
            "Input is neither an existing file nor a DNA sequence "
            f"(only A, T, G, C are supported): {input_file!r}"
        )
    else:
        # No input given -> generate a random sequence
        sequence = random_dna_sequence(config["default_sequence_length"], seed=42)
        input_source = f"generated_{config['default_sequence_length']}bp"

    if not sequence:
        raise ValueError("Input DNA sequence is empty")

    # Create provider-specific constraints
    constraints = create_provider_constraints(config["default_provider"])

    if not constraints:
        raise ValueError(f"No valid constraints could be created for provider {config['default_provider']}")

    # Create optimization problem
    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        logger=None
    )

    # Analyze initial constraints
    initial_analysis = analyze_constraint_violations(problem)

    # Resolve constraints
    problem.resolve_constraints()

    # Analyze final constraints
    final_analysis = analyze_constraint_violations(problem)

    # Get results
    final_sequence = problem.sequence

    # Calculate statistics
    changes = sum(1 for a, b in zip(sequence, final_sequence) if a != b)
    provider_config = PROVIDER_CONSTRAINTS[config["default_provider"]]

    statistics = {
        "sequence_length": len(sequence),
        "provider": config["default_provider"],
        "provider_description": provider_config["description"],
        "constraints_applied": len(constraints),
        "initial_violations": initial_analysis["total_violations"],
        "final_violations": final_analysis["total_violations"],
        "violation_types_initial": initial_analysis["violation_types"],
        "violation_types_final": final_analysis["violation_types"],
        "nucleotide_changes": changes,
        "change_percentage": round(100 * changes / len(sequence), 2),
        "optimization_successful": final_analysis["total_violations"] == 0,
        "sequence_changed": sequence != final_sequence,
        "constraints_satisfied": final_analysis["total_violations"] == 0
    }

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        header = f"{config['default_provider']}_compliant_fixed_{initial_analysis['total_violations']}_violations"
        save_fasta(final_sequence, output_path, header)

    return {
        "result": final_sequence,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_source": input_source,
            "provider": config["default_provider"],
            "provider_config": provider_config,
            "config": config,
            "tool": "manufacturing_constraints"
        },
        "statistics": statistics,
        "violation_analysis": {
            "initial": initial_analysis,
            "final": final_analysis
        }
    }

# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--input', '-i',
                       help='Input FASTA file or DNA sequence (if not provided, generates random)')
    parser.add_argument('--output', '-o',
                       help='Output FASTA file path')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--provider', '-p',
                       choices=DEFAULT_CONFIG["available_providers"],
                       default=None,
                       help='DNA synthesis provider constraints to apply (default: gen9)')
    parser.add_argument('--length', '-l', type=int,
                       default=None,
                       help='Length of random sequence to generate (if no input file)')
    parser.add_argument('--list-providers', action='store_true',
                       help='List available providers and their constraints')

    args = parser.parse_args()


    # Validate numeric options up front so that meaningless values give a clear

    # message instead of an internal numpy/range error.

    for _name in ("length", "window_size", "max_enzymes"):

        _value = getattr(args, _name, None)

        if _value is not None and _value < 1:

            print(f"Error: --{_name.replace('_', '-')} must be >= 1 (got {_value})")

            sys.exit(1)

    # List providers option
    if args.list_providers:
        print("Available DNA synthesis providers and their constraints:\n")
        for provider, config in PROVIDER_CONSTRAINTS.items():
            print(f"{provider.upper()}:")
            print(f"  Description: {config['description']}")
            print(f"  Restricted sites: {', '.join(config['restrictions'])}")
            print(f"  Homopolymer limits: {config['homopolymers']}")
            print(f"  Global GC: {config['gc_global'][0]:.0%}-{config['gc_global'][1]:.0%}")
            print(f"  Window GC: {config['gc_window'][0]:.0%}-{config['gc_window'][1]:.0%} (size: {config['gc_window'][2]})")
            print()
        return

    # Load config if provided
    config = None
    if args.config:
        try:
            with open(args.config) as f:
                config = json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: Config file not found: {args.config}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"❌ Error: Invalid JSON in config file: {e}")
            sys.exit(1)
        if not isinstance(config, dict):
            print(f"❌ Error: Config file must contain a JSON object: {args.config}")
            sys.exit(1)

    # Run optimization
    try:
        result = run_manufacturing_constraints(
            input_file=args.input,
            output_file=args.output,
            config=config,
            provider=args.provider,
            sequence_length=args.length
        )

        # Print results
        stats = result['statistics']
        print("\n" + "="*60)
        print("MANUFACTURING CONSTRAINTS OPTIMIZATION RESULTS")
        print("="*60)
        print(f"Provider: {stats['provider'].upper()}")
        print(f"Description: {stats['provider_description']}")
        print(f"Sequence length: {stats['sequence_length']} bp")
        print(f"Constraints applied: {stats['constraints_applied']}")

        print("\nViolations:")
        print(f"  Initial violations: {stats['initial_violations']}")
        print(f"  Final violations: {stats['final_violations']}")
        print(f"  Violations fixed: {stats['initial_violations'] - stats['final_violations']}")

        print("\nViolation types (initial -> final):")
        initial_types = stats['violation_types_initial']
        final_types = stats['violation_types_final']
        for vtype in ['restriction_sites', 'homopolymers', 'gc_content', 'other']:
            print(f"  {vtype.replace('_', ' ').title()}: {initial_types.get(vtype, 0)} -> {final_types.get(vtype, 0)}")

        print("\nSequence changes:")
        print(f"  Nucleotide changes: {stats['nucleotide_changes']} ({stats['change_percentage']}%)")
        print(f"  Optimization successful: {stats['optimization_successful']}")
        print(f"  All constraints satisfied: {stats['constraints_satisfied']}")

        if not stats['optimization_successful']:
            print("\n❌ Optimization did not satisfy all constraints - see details above")
            sys.exit(1)

        if result['output_file']:
            print(f"\n✅ Manufacturing-compliant sequence saved to: {result['output_file']}")
        else:
            print("\n✅ Optimization completed successfully")

        # Show violation details if any remain
        if stats['final_violations'] > 0:
            print(f"\n⚠️  Warning: {stats['final_violations']} constraints still not satisfied")

        return result

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()