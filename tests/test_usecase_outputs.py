"""Semantic verification of the examples/use_case_*.py scripts.

Same idea as tests/test_semantic_outputs.py: re-derive the promised property
from the produced FASTA instead of trusting exit codes or printed stats.
"""

import re
import subprocess
import sys
from pathlib import Path

from Bio import SeqIO
from Bio.Restriction import RestrictionBatch
from Bio.Seq import Seq
from dnachisel import translate
from dnachisel.biotools import gc_content

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
SAMPLE = PROJECT_ROOT / "examples" / "data" / "sample_gene.fasta"
HIGHGC = PROJECT_ROOT / "examples" / "data" / "high_gc_sequence.fasta"


def load(path):
    return str(SeqIO.read(str(path), "fasta").seq).upper()


_SOLVER_FLAKE = (
    "Random search did not find a solution",
    "Exhaustive search failed",
)


def run_use_case(script, *args):
    proc = subprocess.run(
        [PY, str(PROJECT_ROOT / "examples" / script), *args],
        capture_output=True, text=True, cwd=str(PROJECT_ROOT), check=False,
    )
    return proc.returncode, proc.stdout + proc.stderr


def run_use_case_retry(script, *args):
    """Like the helper above, but retry once on solver non-convergence.

    DnaChisel resolves constraints with a randomised search and exposes no
    seed, so a rare 'did not find a solution' is not a code regression.
    """
    code, log = run_use_case(script, *args)
    if code != 0 and any(token in log for token in _SOLVER_FLAKE):
        code, log = run_use_case(script, *args)
    return code, log

def cut_positions(seq, enzymes):
    found = RestrictionBatch(list(enzymes)).search(Seq(seq))
    return {e: p for e, p in found.items() if p}


def longest_homopolymer(seq):
    return max((len(m.group(0)) for m in re.finditer(r"(A+|T+|G+|C+)", seq)), default=0)


def homopolymer_violations(seq, limits):
    """Per-base runs that meet-or-exceed the base's limit (see gen9 spec)."""
    return {
        base: longest
        for base, longest in (
            (b, max((len(m.group(0)) for m in re.finditer(b + r"+", seq)), default=0))
            for b in limits
        )
        if longest >= limits[base]
    }


def bad_windows(seq, lo, hi, window):
    bad = []
    for i in range(0, max(1, len(seq) - window + 1)):
        w = seq[i:i + window]
        if len(w) < window:
            break
        g = (w.count("G") + w.count("C")) / len(w)
        if not lo <= g <= hi:
            bad.append(i)
    return bad


def test_use_case_1_removes_sites(tmp_path):
    out = tmp_path / "u1.fasta"
    code, log = run_use_case_retry("use_case_1_restriction_site_removal.py",
                             "--input", str(SAMPLE), "--enzyme", "BsaI",
                             "--enzyme", "BsmBI", "--output", str(out))
    assert code == 0, log
    src, res = load(SAMPLE), load(out)
    assert cut_positions(res, ["BsaI", "BsmBI"]) == {}
    assert len(src) == len(res)


def test_use_case_2_reaches_gc_range(tmp_path):
    out = tmp_path / "u2.fasta"
    code, log = run_use_case_retry("use_case_2_gc_content_optimization.py", "--input", str(HIGHGC),
                             "--gc-min", "0.4", "--gc-max", "0.6", "--output", str(out))
    assert code == 0, log
    assert 0.4 - 1e-9 <= gc_content(load(out)) <= 0.6 + 1e-9


def test_use_case_3_preserves_protein(tmp_path):
    out = tmp_path / "u3.fasta"
    code, log = run_use_case_retry("use_case_3_codon_optimization.py", "--input", str(SAMPLE),
                             "--species", "e_coli", "--output", str(out))
    assert code == 0, log
    assert translate(load(SAMPLE)) == translate(load(out))
    assert translate(load(out))[:-1].count("*") == 0


def test_use_case_4_satisfies_gen9_spec(tmp_path):
    out = tmp_path / "u4.fasta"
    code, log = run_use_case_retry("use_case_4_manufacturing_constraints.py", "--input", str(SAMPLE),
                             "--provider", "gen9", "--output", str(out))
    assert code == 0, log
    res = load(out)
    assert cut_positions(res, ["BsaI", "AarI"]) == {}
    assert 0.40 - 1e-9 <= gc_content(res) <= 0.65 + 1e-9
    assert homopolymer_violations(res, {"A": 9, "T": 9, "G": 6, "C": 6}) == {}
    assert bad_windows(res, 0.25, 0.80, 100) == []


def test_use_case_5_honours_gc_target(tmp_path):
    src = load(SAMPLE)
    for target in (0.4, 0.5, 0.6):
        out = tmp_path / f"u5_{target}.fasta"
        code, log = run_use_case_retry("use_case_5_comprehensive_optimization.py",
                                 "--input", str(SAMPLE), "--species", "e_coli",
                                 "--gc-target", str(target), "--output", str(out))
        assert code == 0, log
        res = load(out)
        assert abs(gc_content(res) - target) <= 0.05, (
            f"gc_target={target} produced GC={gc_content(res):.3f}"
        )
        assert translate(src) == translate(res)
        assert cut_positions(res, ["BsaI", "BsmBI", "AarI"]) == {}


def test_use_case_3_handles_minus_strand(tmp_path):
    """The example must not report a false 'protein changed' for --strand -1."""
    from Bio.Seq import Seq

    forward = load(SAMPLE)
    molecule = str(Seq(forward).reverse_complement())
    inp = tmp_path / "rev.fasta"
    inp.write_text(f">rev\n{molecule}\n")
    out = tmp_path / "uc3_rev.fasta"
    code, log = run_use_case_retry("use_case_3_codon_optimization.py", "--input", str(inp),
                             "--output", str(out), "--species", "e_coli",
                             "--start", "0", "--end", str(len(molecule)), "--strand", "-1")
    assert code == 0, log[-500:]
    assert "Protein sequence successfully maintained" in log
    assert "Protein sequence changed" not in log
    minus_in = str(Seq(load(inp)).reverse_complement())
    minus_out = str(Seq(load(out)).reverse_complement())
    assert translate(minus_in) == translate(minus_out)


def test_use_case_1_default_enzyme_selection_is_deterministic(tmp_path):
    """BUG-BM: Bio.Restriction.AllEnzymes is a set - the default ten must not
    change from run to run."""
    picks = []
    for i in range(3):
        out = tmp_path / f"det_{i}.fasta"
        code, log = run_use_case_retry("use_case_1_restriction_site_removal.py",
                                 "--input", str(SAMPLE), "--output", str(out))
        assert code == 0, log[-200:]
        m = re.search(r"Targeting \d+ 6 bp restriction enzymes[^:]*: ([^\n]+)", log)
        assert m, log[-400:]
        picks.append(m.group(1))
        assert out.exists() and out.read_text().startswith(">"), "artifact must be written"
    assert len(set(picks)) == 1, picks


def test_use_case_2_default_run_actually_optimizes(tmp_path):
    """BUG-CD: the default (no --input) run used ~50% GC random DNA, so it
    changed nothing ('Sequence changed: False') despite claiming to demo GC
    optimisation. The default must now start outside the target and fix it."""
    out = tmp_path / "u2default.fasta"
    code, log = run_use_case_retry("use_case_2_gc_content_optimization.py", "--output", str(out))
    assert code == 0, log
    assert "Sequence changed: True" in log, log
    assert 0.4 - 1e-9 <= gc_content(load(out)) <= 0.6 + 1e-9


def test_example1_documents_the_ten_it_actually_targets(tmp_path):
    """BUG-CL: use_case_1's docstring and --help claimed the default 'targets
    all 6bp enzymes', but the code targets the first ten alphabetically (of
    524). Guard both the wording and the real behaviour."""
    src = (PROJECT_ROOT / "examples" / "use_case_1_restriction_site_removal.py").read_text()
    assert "targets all 6" not in src, "the 'targets all 6...' overstatement came back"
    assert "all 6bp enzymes" not in src
    assert "first ten 6 bp cutters" in src

    out = tmp_path / "u1.fasta"
    code, log = run_use_case_retry("use_case_1_restriction_site_removal.py",
                                   "--input", str(SAMPLE), "--output", str(out))
    assert code == 0, log
    assert "Targeting 10 6 bp restriction enzymes" in log
