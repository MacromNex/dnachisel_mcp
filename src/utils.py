"""Shared utilities for the MCP server."""

from pathlib import Path
from typing import Union, Optional, Dict, Any
import tempfile
import os

def prepare_input_file(input_data: Union[str, Path]) -> str:
    """
    Prepare input for scripts, handling both file paths and direct sequences.

    Args:
        input_data: Either a file path or a DNA sequence string

    Returns:
        Path to input file (creates temp file if input is a sequence)
    """
    input_str = str(input_data).strip()

    # Check if it's a file path
    if os.path.exists(input_str):
        return input_str

    # Check if it looks like a DNA sequence (only contains ATGC and possibly N)
    allowed_chars = set('ATGCN')
    if all(c.upper() in allowed_chars for c in input_str.replace('\n', '').replace('\r', '')):
        # Create temporary FASTA file
        temp_file = tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.fasta',
            delete=False,
            prefix='dnachisel_input_'
        )

        # Write as FASTA format
        temp_file.write(f">sequence\n{input_str}\n")
        temp_file.close()

        return temp_file.name

    # If not a valid file or sequence, return as-is (let the script handle the error)
    return input_str

def prepare_output_file(output_path: Optional[str] = None, default_name: str = "output.fasta") -> str:
    """
    Prepare output file path, creating directory if needed.

    Args:
        output_path: Optional output file path
        default_name: Default filename if no path provided

    Returns:
        Prepared output file path
    """
    if output_path:
        output_file = Path(output_path)
    else:
        # Use a default output location
        output_dir = Path("results")
        output_dir.mkdir(exist_ok=True)
        output_file = output_dir / default_name

    # Ensure parent directory exists
    output_file.parent.mkdir(parents=True, exist_ok=True)

    return str(output_file)

def cleanup_temp_files(*file_paths: str):
    """
    Clean up temporary files.

    Args:
        *file_paths: File paths to clean up
    """
    for file_path in file_paths:
        if file_path and "dnachisel_input_" in str(file_path):
            try:
                os.unlink(file_path)
            except (OSError, FileNotFoundError):
                pass  # Ignore errors during cleanup

def format_result(result: Dict[str, Any], temp_input: Optional[str] = None) -> Dict[str, Any]:
    """
    Format result and clean up temporary files.

    Args:
        result: Result dictionary from script
        temp_input: Temporary input file to clean up

    Returns:
        Formatted result dictionary
    """
    # Clean up temporary input file
    if temp_input:
        cleanup_temp_files(temp_input)

    return result