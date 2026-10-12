"""Semantic output verification for the optimisation scripts.

These tests do not trust exit codes or the scripts' own printed statistics:
each one re-derives the promised property from the produced FASTA (and
cross-checks the reported counts against an independent recomputation).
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

sys.path.insert(0, str(PROJECT_ROOT))
from scripts import manufacturing_constraints as mfg  # noqa: E402


def load(path):
    return str(SeqIO.read(str(path), "fasta").seq).upper()


_SOLVER_FLAKE = (
    "Random search did not find a solution",
    "Exhaustive search failed",
)


def run_script(script, *args):
    proc = subprocess.run(
        [PY, str(PROJECT_ROOT / "scripts" / script), *args],
        capture_output=True, text=True, cwd=str(PROJECT_ROOT), check=False,
    )
    return proc.returncode, proc.stdout + proc.stderr


def run_script_retry(script, *args):
    """Like the helper above, but retry once on solver non-convergence.

    DnaChisel resolves constraints with a randomised search and exposes no
    seed, so a rare 'did not find a solution' is not a code regression.
    """
    code, log = run_script(script, *args)
    if code != 0 and any(token in log for token in _SOLVER_FLAKE):
        code, log = run_script(script, *args)
    return code, log

def homopolymer_violations(seq, limits):
    """Per-base runs that meet-or-exceed THAT base's provider limit.

    HomopolymerPattern(base, N) forbids runs of N *or more*, so a run of
    exactly N is already a violation (a strict ">" would miss that edge).
    """
    return {
        base: longest
        for base, longest in (
            (b, max((len(m.group(0)) for m in re.finditer(b + r"+", seq)), default=0))
            for b in limits
        )
        if longest >= limits[base]
    }


def cut_positions(seq, enzymes):
    """Restriction sites actually present (non-empty position lists)."""
    found = RestrictionBatch(list(enzymes)).search(Seq(seq))
    return {e: pos for e, pos in found.items() if pos}


def window_gc_out_of_range(seq, lo, hi, window):
    seq = seq.upper()
    bad = []
    for i in range(0, max(1, len(seq) - window + 1)):
        w = seq[i:i + window]
        if len(w) < window:
            break
        g = (w.count("G") + w.count("C")) / len(w)
        if not lo <= g <= hi:
            bad.append((i, round(g, 3)))
    return bad


def test_restriction_removal_leaves_no_target_sites(tmp_path):
    out = tmp_path / "r.fasta"
    code, log = run_script_retry("restriction_site_removal.py", "--input", str(SAMPLE),
                           "--output", str(out), "--enzyme", "BsaI", "--enzyme", "BsmBI")
    assert code == 0, log
    src, res = load(SAMPLE), load(out)
    assert cut_positions(res, ["BsaI", "BsmBI"]) == {}
    assert len(src) == len(res)
    reported = int(re.search(r"Nucleotide changes: (\d+)", log).group(1))
    assert reported == sum(1 for a, b in zip(src, res) if a != b)


def test_gc_optimization_reaches_target_range(tmp_path):
    out = tmp_path / "g.fasta"
    code, log = run_script_retry("gc_content_optimization.py", "--input", str(HIGHGC),
                           "--output", str(out), "--gc-min", "0.4", "--gc-max", "0.6")
    assert code == 0, log
    res = load(out)
    final_gc = gc_content(res)
    assert 0.4 - 1e-9 <= final_gc <= 0.6 + 1e-9
    reported = float(re.search(r"Final GC content: ([\d.]+)%", log).group(1)) / 100
    assert abs(reported - final_gc) < 0.001


def test_codon_optimization_preserves_protein(tmp_path):
    out = tmp_path / "c.fasta"
    code, log = run_script_retry("codon_optimization.py", "--input", str(SAMPLE),
                           "--output", str(out), "--species", "e_coli")
    assert code == 0, log
    src, res = load(SAMPLE), load(out)
    assert translate(src) == translate(res)
    assert translate(res)[:-1].count("*") == 0
    assert re.search(r"Amino acid changes: (\d+)", log).group(1) == "0"


def test_manufacturing_constraints_satisfy_provider_spec(tmp_path):
    out = tmp_path / "m.fasta"
    code, log = run_script_retry("manufacturing_constraints.py", "--input", str(SAMPLE),
                           "--output", str(out), "--provider", "gen9")
    assert code == 0, log
    res = load(out)
    spec = mfg.PROVIDER_CONSTRAINTS["gen9"]
    assert cut_positions(res, [s.replace("_site", "") for s in spec["restrictions"]]) == {}
    lo, hi = spec["gc_global"]
    assert lo - 1e-9 <= gc_content(res) <= hi + 1e-9
    # Per-base limits: gen9 allows A/T up to 9 but G/C only up to 6.
    assert homopolymer_violations(res, spec["homopolymers"]) == {}
    wlo, whi, win = spec["gc_window"]
    assert window_gc_out_of_range(res, wlo, whi, win) == []


def test_comprehensive_honours_gc_target_and_protein(tmp_path):
    src = load(SAMPLE)
    for target in (0.4, 0.5, 0.7):
        out = tmp_path / f"x_{target}.fasta"
        code, log = run_script_retry("comprehensive_optimization.py", "--input", str(SAMPLE),
                               "--output", str(out), "--species", "e_coli",
                               "--gc-target", str(target))
        assert code == 0, log
        res = load(out)
        assert abs(gc_content(res) - target) <= 0.05, f"target={target} gc={gc_content(res)}"
        assert translate(src) == translate(res)


def test_comprehensive_reports_no_skipped_specs_on_happy_path():
    from scripts.comprehensive_optimization import run_comprehensive_optimization

    result = run_comprehensive_optimization(str(SAMPLE), species="e_coli", gc_target=0.5)
    stats = result["statistics"]
    assert stats["skipped_specs"] == []
    assert stats["optimization_successful"] is True


def test_comprehensive_fails_when_a_spec_is_skipped(monkeypatch):
    """BUG-AW: a silently dropped constraint must not look like success."""
    import scripts.comprehensive_optimization as co

    original = co.AvoidPattern
    calls = {"n": 0}

    def flaky(arg):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("injected spec failure")
        return original(arg)

    monkeypatch.setattr(co, "AvoidPattern", flaky)
    stats = co.run_comprehensive_optimization(
        str(SAMPLE), species="e_coli", gc_target=0.5
    )["statistics"]
    assert stats["skipped_specs"], "the skipped spec must be recorded"
    assert stats["optimization_successful"] is False


def test_codon_optimization_handles_minus_strand(tmp_path):
    """--strand -1 must validate/report on the strand actually optimised."""
    from Bio.Seq import Seq

    forward = load(SAMPLE)
    molecule = str(Seq(forward).reverse_complement())  # its minus strand IS the CDS
    inp = tmp_path / "rev.fasta"
    inp.write_text(f">rev\n{molecule}\n")
    out = tmp_path / "rev_out.fasta"
    code, log = run_script_retry("codon_optimization.py", "--input", str(inp), "--output", str(out),
                           "--species", "e_coli", "--start", "0", "--end", str(len(molecule)),
                           "--strand", "-1")
    assert code == 0, log[-500:]
    assert "Protein sequence maintained: True" in log
    assert "Amino acid changes: 0" in log
    minus_in = str(Seq(load(inp)).reverse_complement())
    minus_out = str(Seq(load(out)).reverse_complement())
    assert translate(minus_in) == translate(minus_out)


def test_comprehensive_multiple_coding_regions(tmp_path):
    """Two regions must both be translation-protected; mismatched flags error."""
    src = load(SAMPLE)
    out = tmp_path / "two.fasta"
    code, log = run_script_retry("comprehensive_optimization.py", "--input", str(SAMPLE),
                           "--output", str(out), "--species", "e_coli", "--gc-target", "0.5",
                           "--coding-start", "0", "--coding-end", "360",
                           "--coding-start", "360", "--coding-end", "720",
                           "--coding-strand", "1")
    assert code == 0, log[-400:]
    assert "Coding regions: 2" in log
    assert translate(src) == translate(load(out))

    # mismatched start/end counts must be rejected, not silently zipped
    code, log = run_script_retry("comprehensive_optimization.py", "--input", str(SAMPLE),
                           "--output", str(tmp_path / "bad.fasta"), "--species", "e_coli",
                           "--coding-start", "0", "--coding-start", "360",
                           "--coding-end", "720")
    assert code == 1, log[-200:]
    assert "must match" in log


def test_comprehensive_partial_region_keeps_its_protein(tmp_path):
    """A single region is translation-protected (global constraints may still
    touch bases outside it - that is documented behaviour)."""
    src = load(SAMPLE)
    out = tmp_path / "one.fasta"
    code, log = run_script_retry("comprehensive_optimization.py", "--input", str(SAMPLE),
                           "--output", str(out), "--species", "e_coli", "--gc-target", "0.5",
                           "--coding-start", "0", "--coding-end", "360", "--coding-strand", "1")
    assert code == 0, log[-400:]
    res = load(out)
    assert translate(src[:360]) == translate(res[:360])
    assert 0.45 <= gc_content(res) <= 0.55
