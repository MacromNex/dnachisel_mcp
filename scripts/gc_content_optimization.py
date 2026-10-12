#!/usr/bin/env python3
"""
Script: gc_content_optimization.py
Description: Optimize GC content in DNA sequences for manufacturing constraints

Original Use Case: examples/use_case_2_gc_content_optimization.py
Dependencies Removed: None (minimal dependencies already)
Dependencies Minimized: Only essential dnachisel imports

Usage:
    python scripts/gc_content_optimization.py --input <input_file> --output <output_file>

Example:
    python scripts/gc_content_optimization.py --input examples/data/high_gc_sequence.fasta --output results/gc_optimized.fasta --gc-min 0.4 --gc-max 0.6
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
from pathlib import Path
from typing import Union, Optional, Dict, Any
import json
import sys

# Essential DNAChisel imports
from dnachisel import DnaOptimizationProblem, EnforceGCContent
from dnachisel.biotools import gc_content

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "gc_min": 0.4,
    "gc_max": 0.6,
    "window_size": 50,
    "window_gc_min": 0.25,
    "window_gc_max": 0.8,
    "output_format": "fasta"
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

def save_fasta(sequence: str, file_path: Path, header: str = "gc_optimized_sequence") -> None:
    """Save DNA sequence to FASTA file."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        f.write(f">{header}\n")
        # Write sequence in 80 character lines
        for i in range(0, len(sequence), 80):
            f.write(sequence[i:i+80] + '\n')

def analyze_gc_windows(sequence: str, window_size: int = 50) -> Dict[str, float]:
    """Analyze GC content in sliding windows."""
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


def _batch_output_name(input_file, used, suffix):
    """Unique output file name for a batch input (adds _2, _3 on collisions)."""
    stem = Path(input_file).stem
    count = used.get(stem, 0)
    used[stem] = count + 1
    return f"{stem}{suffix}" if count == 0 else f"{stem}_{count + 1}{suffix}"


def run_gc_content_optimization(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    gc_min: Optional[float] = None,
    gc_max: Optional[float] = None,
    window_size: Optional[int] = None,
    window_gc_min: Optional[float] = None,
    window_gc_max: Optional[float] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Optimize GC content in DNA sequences.

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        gc_min: Minimum global GC content (0.0-1.0)
        gc_max: Maximum global GC content (0.0-1.0)
        window_size: Sliding window size for local GC analysis
        window_gc_min: Minimum window GC content (0.0-1.0)
        window_gc_max: Maximum window GC content (0.0-1.0)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Optimized DNA sequence
            - output_file: Path to output file (if saved)
            - metadata: Optimization metadata
            - statistics: GC content statistics

    Example:
        >>> result = run_gc_content_optimization("input.fasta", gc_min=0.4, gc_max=0.6)
        >>> print(f"GC changed from {result['statistics']['initial_gc']:.1%} to {result['statistics']['final_gc']:.1%}")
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
    for _key in ['gc_min', 'gc_max', 'window_size', 'window_gc_min', 'window_gc_max']:
        _val = config.get(_key)
        if _val is not None and (isinstance(_val, bool) or not isinstance(_val, (int, float))):
            raise ValueError(f"Config key '{_key}' must be a number (got {type(_val).__name__})")
    if config.get("window_size") is not None and config["window_size"] < 1:
        raise ValueError(f"Sliding-window size must be >= 1 (got {config['window_size']})")


    # Override config with direct parameters
    if gc_min is not None:
        config["gc_min"] = gc_min
    if gc_max is not None:
        config["gc_max"] = gc_max
    if window_size is not None:
        config["window_size"] = window_size
    if window_gc_min is not None:
        config["window_gc_min"] = window_gc_min
    if window_gc_max is not None:
        config["window_gc_max"] = window_gc_max

    # Validate GC content ranges
    if not (0 <= config["gc_min"] <= 1 and 0 <= config["gc_max"] <= 1 and config["gc_min"] <= config["gc_max"]):
        raise ValueError("Invalid global GC content range. Must be 0 <= gc_min <= gc_max <= 1")

    if not (0 <= config["window_gc_min"] <= 1 and 0 <= config["window_gc_max"] <= 1 and config["window_gc_min"] <= config["window_gc_max"]):
        raise ValueError("Invalid window GC content range. Must be 0 <= window_gc_min <= window_gc_max <= 1")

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
        # A path/sequence WAS given but cannot be resolved.
        text = str(input_file)
        if any(sep in text for sep in ("/", "\\")) or Path(text).suffix:
            raise FileNotFoundError(f"Input file not found: {input_file}")
        raise ValueError(
            "Input is neither an existing file nor a DNA sequence "
            f"(only A, T, G, C are supported): {input_file!r}"
        )
    else:
        raise FileNotFoundError(f"Input file not found: {input_file}")

    if not sequence:
        raise ValueError("Input DNA sequence is empty")

    # Calculate initial GC content
    initial_gc = gc_content(sequence)
    initial_window_analysis = analyze_gc_windows(sequence, config["window_size"])

    # Create GC content constraints
    constraints = [
        # Global GC content constraint
        EnforceGCContent(mini=config["gc_min"], maxi=config["gc_max"]),
        # Sliding window GC content constraint
        EnforceGCContent(
            mini=config["window_gc_min"],
            maxi=config["window_gc_max"],
            window=config["window_size"]
        ),
    ]

    # Create and solve optimization problem
    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        logger=None
    )

    # Resolve constraints
    problem.resolve_constraints()

    # Get results
    final_sequence = problem.sequence
    final_evaluations = problem.constraints_evaluations()
    final_violations = [c for c in final_evaluations if not c.passes]

    # Calculate final statistics
    final_gc = gc_content(final_sequence)
    final_window_analysis = analyze_gc_windows(final_sequence, config["window_size"])
    changes = sum(1 for a, b in zip(sequence, final_sequence) if a != b)

    statistics = {
        "sequence_length": len(sequence),
        "initial_gc": initial_gc,
        "final_gc": final_gc,
        "gc_change": final_gc - initial_gc,
        "nucleotide_changes": changes,
        "change_percentage": round(100 * changes / len(sequence), 2),
        "target_gc_min": config["gc_min"],
        "target_gc_max": config["gc_max"],
        "window_size": config["window_size"],
        "initial_window_analysis": initial_window_analysis,
        "final_window_analysis": final_window_analysis,
        "constraints_satisfied": len(final_violations) == 0,
        "sequence_changed": sequence != final_sequence,
        "optimization_successful": len(final_violations) == 0 and config["gc_min"] <= final_gc <= config["gc_max"]
    }

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        header = f"gc_optimized_global_{final_gc:.1%}_target_{config['gc_min']:.1%}-{config['gc_max']:.1%}"
        save_fasta(final_sequence, output_path, header)

    return {
        "result": final_sequence,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_source": input_source,
            "config": config,
            "tool": "gc_content_optimization"
        },
        "statistics": statistics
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
                       help='Input FASTA file or DNA sequence')
    parser.add_argument('--inputs',
                       help='Comma-separated input files for batch processing')
    parser.add_argument('--output-dir',
                       help='Output directory for batch processing')
    parser.add_argument('--output', '-o',
                       help='Output FASTA file path')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--gc-min', type=float, default=None,
                       help='Minimum global GC content (0.0-1.0, default: 0.4)')
    parser.add_argument('--gc-max', type=float, default=None,
                       help='Maximum global GC content (0.0-1.0, default: 0.6)')
    parser.add_argument('--window-size', type=int, default=None,
                       help='Sliding window size (default: 50)')
    parser.add_argument('--window-gc-min', type=float, default=None,
                       help='Minimum window GC content (0.0-1.0, default: 0.25)')
    parser.add_argument('--window-gc-max', type=float, default=None,
                       help='Maximum window GC content (0.0-1.0, default: 0.8)')

    args = parser.parse_args()


    # Validate numeric options up front so that meaningless values give a clear

    # message instead of an internal numpy/range error.

    for _name in ("length", "window_size", "max_enzymes"):

        _value = getattr(args, _name, None)

        if _value is not None and _value < 1:

            print(f"Error: --{_name.replace('_', '-')} must be >= 1 (got {_value})")

            sys.exit(1)

    if not args.input and not args.inputs:
        parser.error('one of --input/-i or --inputs is required')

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

    # Batch mode: one job processes many files
    if args.inputs:
        files = [f.strip() for f in args.inputs.split(',') if f.strip()]
        out_dir = Path(args.output_dir) if args.output_dir else Path('results') / 'batch_gc'
        failures = []
        # Disambiguate output names: two inputs may share a stem (e.g.
        # a/gene.fasta and b/gene.fasta) and must not overwrite each other.
        _used_names = {}

        for f in files:
            try:
                res = run_gc_content_optimization(
                    input_file=f,
                    output_file=out_dir / _batch_output_name(f, _used_names, "_gc_optimized.fasta"),
                    config=config,
                    gc_min=args.gc_min,
                    gc_max=args.gc_max,
                    window_size=args.window_size,
                    window_gc_min=args.window_gc_min,
                    window_gc_max=args.window_gc_max
                )
                print(f"  [{Path(f).name}] ok -> {res['output_file']}")
            except Exception as e:
                failures.append((f, str(e)))
                print(f"  [{Path(f).name}] FAILED: {e}")
        print(f"\nBatch complete: {len(files) - len(failures)}/{len(files)} succeeded")
        if failures:
            print(f"❌ {len(failures)} of {len(files)} file(s) failed")
            sys.exit(1)
        return

    # Run optimization
    try:
        result = run_gc_content_optimization(
            input_file=args.input,
            output_file=args.output,
            config=config,
            gc_min=args.gc_min,
            gc_max=args.gc_max,
            window_size=args.window_size,
            window_gc_min=args.window_gc_min,
            window_gc_max=args.window_gc_max
        )

        # Print results
        stats = result['statistics']
        print("\n" + "="*50)
        print("GC CONTENT OPTIMIZATION RESULTS")
        print("="*50)
        print(f"Sequence length: {stats['sequence_length']} bp")
        print(f"Target GC range: {stats['target_gc_min']:.1%} - {stats['target_gc_max']:.1%}")
        print(f"Initial GC content: {stats['initial_gc']:.1%}")
        print(f"Final GC content: {stats['final_gc']:.1%}")
        print(f"GC content change: {stats['gc_change']:+.1%}")
        print(f"Nucleotide changes: {stats['nucleotide_changes']} ({stats['change_percentage']}%)")

        print(f"\nWindow analysis (size: {stats['window_size']} bp):")
        initial_windows = stats['initial_window_analysis']
        final_windows = stats['final_window_analysis']
        print(f"  Initial window GC range: {initial_windows['min_gc']:.1%} - {initial_windows['max_gc']:.1%}")
        print(f"  Final window GC range: {final_windows['min_gc']:.1%} - {final_windows['max_gc']:.1%}")

        print(f"\nOptimization successful: {stats['optimization_successful']}")
        print(f"All constraints satisfied: {stats['constraints_satisfied']}")

        if not stats['optimization_successful']:
            print("\n❌ Optimization did not satisfy all constraints - see details above")
            sys.exit(1)

        if result['output_file']:
            print(f"\n✅ Optimized sequence saved to: {result['output_file']}")
        else:
            print("\n✅ Optimization completed successfully")

        return result

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()