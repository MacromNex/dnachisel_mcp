"""Regression tests for the shared API advertised in scripts/README.md."""

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.lib import (  # noqa: E402
    load_fasta,
    save_fasta,
    validate_dna_sequence,
    analyze_gc_windows,
    analyze_codon_changes,
)
from scripts.lib.io import load_json_config, save_json_config  # noqa: E402


def test_save_fasta_accepts_str_and_path(tmp_path):
    for target in (str(tmp_path / "a.fasta"), tmp_path / "nested" / "b.fasta"):
        save_fasta("ATGCATGCATGC", target, header="t")
        assert load_fasta(target) == "ATGCATGCATGC"
    assert (tmp_path / "nested" / "b.fasta").exists()


def test_load_fasta_raises_valueerror_for_invalid_sequence(tmp_path):
    bad = tmp_path / "bad.fasta"
    bad.write_text(">x\nATGCNNN\n")
    with pytest.raises(ValueError):
        load_fasta(str(bad))


def test_json_config_round_trip(tmp_path):
    target = tmp_path / "sub" / "c.json"
    save_json_config({"a": 1}, str(target))
    assert load_json_config(str(target)) == {"a": 1}


def test_documented_helpers_work():
    assert validate_dna_sequence("ATGC")["is_valid"] is True
    assert validate_dna_sequence("ATGCX")["is_valid"] is False
    windows = analyze_gc_windows("ATGC" * 13, 10)
    assert windows["num_windows"] >= 1
    assert analyze_codon_changes("ATGAAATAA", "ATGAAATAA")["changed_codons"] == 0
    assert "error" in analyze_codon_changes("ATGAAA", "ATGAAATAA")
