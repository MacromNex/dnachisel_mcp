"""MCP Server for DnaChisel

Provides both synchronous and asynchronous (submit) APIs for all tools.
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List
import sys

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(MCP_ROOT))

from jobs.manager import job_manager
from loguru import logger

def _jsonable(value):
    """Recursively convert numpy scalars/arrays and sets to plain JSON types.

    FastMCP derives an output schema from the return annotation, so a payload
    containing numpy scalars fails the client-side structured-content check
    ("has an output schema but did not return structured content").
    """
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted((_jsonable(v) for v in value), key=str)
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, float):          # covers numpy.float64
        return float(value)
    if isinstance(value, int):            # covers numpy.int64 on many builds
        return int(value)
    if type(value).__module__ == "numpy": # arrays and other numpy scalars
        try:
            return _jsonable(value.item())
        except Exception:
            try:
                return _jsonable(value.tolist())
            except Exception:
                return str(value)
    return value


# Create MCP server
mcp = FastMCP("DnaChisel")

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Synchronous Tools (for fast operations < 10 min)
# ==============================================================================

@mcp.tool()
def remove_restriction_sites(
    input_file: str,
    enzyme_names: Optional[List[str]] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Remove restriction enzyme sites from DNA sequences.

    Use this for fast restriction site removal (seconds for short sequences).

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        enzyme_names: List of enzyme names to remove (default: a built-in set of
            10 enzymes - Type IIS cutters plus common 6 bp sites such as EcoRI/
            HindIII, and the 7 bp cutters AarI and SapI)
        output_file: Optional path to save output FASTA file

    Returns:
        Dictionary with optimized sequence and statistics
    """
    try:
        from restriction_site_removal import run_restriction_site_removal

        result = run_restriction_site_removal(
            input_file=input_file,
            output_file=output_file,
            enzyme_names=enzyme_names
        )
        return _jsonable({"status": "success", **result})
    except FileNotFoundError as e:
        # The scripts already phrase this as 'Input file not found: <path>';
        # don't prefix it again.
        return {"status": "error", "error": str(e)}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"remove_restriction_sites failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def optimize_gc_content(
    input_file: str,
    gc_min: float = 0.4,
    gc_max: float = 0.6,
    window_size: int = 50,
    output_file: Optional[str] = None
) -> dict:
    """
    Optimize GC content in DNA sequences for manufacturing constraints.

    Use this for GC content optimization (seconds for short sequences).

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        gc_min: Minimum GC content (0.0-1.0)
        gc_max: Maximum GC content (0.0-1.0)
        window_size: Window size for GC analysis
        output_file: Optional path to save output FASTA file

    Returns:
        Dictionary with GC-optimized sequence and analysis
    """
    try:
        from gc_content_optimization import run_gc_content_optimization

        result = run_gc_content_optimization(
            input_file=input_file,
            output_file=output_file,
            gc_min=gc_min,
            gc_max=gc_max,
            window_size=window_size
        )
        return _jsonable({"status": "success", **result})
    except FileNotFoundError as e:
        # The scripts already phrase this as 'Input file not found: <path>';
        # don't prefix it again.
        return {"status": "error", "error": str(e)}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"optimize_gc_content failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def apply_manufacturing_constraints(
    input_file: str,
    provider: str = "gen9",
    output_file: Optional[str] = None
) -> dict:
    """
    Apply manufacturing constraints for DNA synthesis providers.

    Use this for manufacturing constraint optimization (seconds for short sequences).

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        provider: Synthesis provider (gen9, idtdna, twist, genscript)
        output_file: Optional path to save output FASTA file

    Returns:
        Dictionary with manufacturing-compliant sequence and analysis
    """
    try:
        from manufacturing_constraints import run_manufacturing_constraints

        result = run_manufacturing_constraints(
            input_file=input_file,
            output_file=output_file,
            provider=provider
        )
        return _jsonable({"status": "success", **result})
    except FileNotFoundError as e:
        # The scripts already phrase this as 'Input file not found: <path>';
        # don't prefix it again.
        return {"status": "error", "error": str(e)}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"apply_manufacturing_constraints failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Submit Tools (for long-running operations > 45 seconds)
# ==============================================================================

@mcp.tool()
def submit_codon_optimization(
    input_file: str,
    species: str = "e_coli",
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit codon optimization for background processing.

    Runs in the background; runtime grows with sequence length. Returns a job_id for tracking.

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        species: Target organism (e_coli, s_cerevisiae, b_subtilis, h_sapiens, c_elegans, d_melanogaster)
        output_dir: Directory to save outputs (optional)
        job_name: Optional name for tracking

    Returns:
        Dictionary with job_id. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results
        - get_job_log(job_id) to see logs
    """
    script_path = str(SCRIPTS_DIR / "codon_optimization.py")

    args = {
        "input": input_file,
        "species": species
    }

    if output_dir:
        args["output"] = str(Path(output_dir) / "codon_optimized.fasta")

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"codon_opt_{species}"
    )

@mcp.tool()
def submit_comprehensive_optimization(
    input_file: str,
    species: str = "e_coli",
    gc_target: float = 0.5,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit comprehensive DNA optimization for background processing.

    Runs in the background; runtime grows with sequence length. Returns a job_id for tracking.
    Combines codon optimization, GC content targeting, and manufacturing constraints.

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        species: Target organism for codon optimization
        gc_target: Target GC content (0.0-1.0)
        output_dir: Directory to save outputs (optional)
        job_name: Optional name for tracking

    Returns:
        Dictionary with job_id for tracking the comprehensive optimization
    """
    script_path = str(SCRIPTS_DIR / "comprehensive_optimization.py")

    args = {
        "input": input_file,
        "species": species,
        "gc_target": gc_target
    }

    if output_dir:
        args["output"] = str(Path(output_dir) / "comprehensive_optimized.fasta")

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"comprehensive_{species}_gc{gc_target}"
    )

# ==============================================================================
# Batch Processing Tools
# ==============================================================================

@mcp.tool()
def submit_batch_restriction_site_removal(
    input_files: List[str],
    enzyme_names: Optional[List[str]] = None,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch restriction site removal for multiple files.

    Processes multiple input files in a single job. Each file is processed
    independently with the same enzyme constraints.

    Args:
        input_files: List of input FASTA file paths
        enzyme_names: List of enzyme names to remove from all files
        output_dir: Directory to save all outputs
        job_name: Optional name for the batch job

    Returns:
        Dictionary with job_id for tracking the batch job
    """
    if not output_dir:
        output_dir = str(MCP_ROOT / "results" / "batch_restriction")

    # Create a simple batch script call for each file
    args = {
        "inputs": ",".join(input_files),
        "output_dir": output_dir
    }

    if enzyme_names:
        args["enzyme_names"] = enzyme_names

    # Use the first script as a template for batch processing
    script_path = str(SCRIPTS_DIR / "restriction_site_removal.py")

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"batch_restriction_{len(input_files)}_files"
    )

@mcp.tool()
def submit_batch_gc_optimization(
    input_files: List[str],
    gc_min: float = 0.4,
    gc_max: float = 0.6,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch GC content optimization for multiple files.

    Processes multiple input files with the same GC constraints.

    Args:
        input_files: List of input FASTA file paths
        gc_min: Minimum GC content for all files
        gc_max: Maximum GC content for all files
        output_dir: Directory to save all outputs
        job_name: Optional name for the batch job

    Returns:
        Dictionary with job_id for tracking the batch job
    """
    if not output_dir:
        output_dir = str(MCP_ROOT / "results" / "batch_gc")

    args = {
        "inputs": ",".join(input_files),
        "gc_min": gc_min,
        "gc_max": gc_max,
        "output_dir": output_dir
    }

    script_path = str(SCRIPTS_DIR / "gc_content_optimization.py")

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"batch_gc_{len(input_files)}_files"
    )

# ==============================================================================
# Utility Tools
# ==============================================================================

@mcp.tool()
def validate_dna_sequence(sequence: str) -> dict:
    """
    Validate a DNA sequence for compatibility with optimization tools.

    Args:
        sequence: DNA sequence string to validate

    Returns:
        Dictionary with validation results and sequence statistics
    """
    try:
        from scripts.lib.utils import validate_dna_sequence as validate_seq
        from scripts.lib.analysis import calculate_sequence_statistics

        # Normalise like the optimisation tools do (they strip whitespace), so a
        # multi-line / space-separated sequence is not reported as invalid.
        cleaned = "".join(sequence.split()).upper()

        # Validate sequence. validate_dna_sequence returns a dict, not a bool.
        validation = validate_seq(cleaned, allow_ambiguous=False)

        if not validation.get("is_valid", False):
            return {
                "status": "error",
                "error": "Invalid DNA sequence. Only A, T, G, C nucleotides allowed.",
                "invalid_chars": sorted(validation.get("invalid_chars", [])),
                "warnings": list(validation.get("warnings", [])),
            }

        # Calculate statistics (coerce numpy scalars to plain floats for transport)
        stats = calculate_sequence_statistics(cleaned, cleaned)
        stats = {k: float(v) if isinstance(v, float) else v for k, v in stats.items()}

        return {
            "status": "success",
            "valid": True,
            "sequence_length": len(cleaned),
            **stats
        }

    except Exception as e:
        return {"status": "error", "error": f"Validation failed: {e}"}

@mcp.tool()
def get_optimization_presets() -> dict:
    """
    Get available optimization presets and configurations.

    Returns:
        Dictionary with available species, providers, and enzyme sets
    """
    try:
        return {
            "status": "success",
            "species": [
                "e_coli", "s_cerevisiae", "b_subtilis",
                "h_sapiens", "c_elegans", "d_melanogaster"
            ],
            "synthesis_providers": [
                "gen9", "idtdna", "twist", "genscript"
            ],
            "common_enzyme_sets": {
                "type_iis": ["BsaI", "BsmBI", "BbsI", "SapI", "BtgZI", "AarI"],
                "common_6bp": ["EcoRI", "HindIII", "BamHI", "XhoI", "SacI", "SpeI"],
                "cloning": ["BsaI", "BsmBI", "BbsI", "SpeI", "XbaI", "EcoRI"],
                "all_default": ["BsaI", "BsmBI", "AarI", "BbsI", "BtgZI", "SapI", "EcoRI", "HindIII", "BamHI", "XhoI"]
            },
            "gc_content_ranges": {
                "manufacturing_safe": {"min": 0.3, "max": 0.7},
                "e_coli_optimal": {"min": 0.4, "max": 0.6},
                "mammalian_optimal": {"min": 0.45, "max": 0.65},
                "strict": {"min": 0.48, "max": 0.52}
            }
        }
    except Exception as e:
        return {"status": "error", "error": f"Failed to get presets: {e}"}

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    mcp.run()