"""
Shared I/O functions for MCP scripts.

These are extracted and simplified from repo code to minimize dependencies.
"""

from pathlib import Path
import json
from typing import Union, Dict, Any


def load_fasta(file_path: Path) -> str:
    """
    Load DNA sequence from FASTA file.

    Simplified from repo I/O functions to handle basic FASTA parsing.

    Args:
        file_path: Path to FASTA file

    Returns:
        DNA sequence string (uppercase)

    Raises:
        FileNotFoundError: If file cannot be loaded
        ValueError: If sequence contains invalid characters
    """
    try:
        with open(file_path, 'r') as f:
            content = f.read().strip()

            # Simple FASTA parser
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

    except ValueError:
        raise
    except Exception as e:
        raise FileNotFoundError(f"Could not load sequence from {file_path}: {e}")


def save_fasta(sequence: str, file_path: Union[str, Path], header: str = "optimized_sequence") -> None:
    """
    Save DNA sequence to FASTA file.

    Simplified from repo I/O functions with standard 80-character line wrapping.

    Args:
        sequence: DNA sequence to save
        file_path: Output file path
        header: FASTA header (without >)
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        f.write(f">{header}\n")
        # Write sequence in 80 character lines
        for i in range(0, len(sequence), 80):
            f.write(sequence[i:i+80] + '\n')


def load_json_config(file_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Load JSON configuration file.

    Args:
        file_path: Path to JSON config file

    Returns:
        Configuration dictionary

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If JSON is invalid
    """
    try:
        with open(file_path) as f:
            return json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found: {file_path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in config file {file_path}: {e}")


def save_json_config(config: Dict[str, Any], file_path: Union[str, Path]) -> None:
    """
    Save configuration to JSON file.

    Args:
        config: Configuration dictionary
        file_path: Output file path
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        json.dump(config, f, indent=2)