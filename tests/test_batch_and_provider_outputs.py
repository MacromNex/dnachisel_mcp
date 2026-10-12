"""Semantic checks for batch execution, GC window constraints and providers.

Complements tests/test_semantic_outputs.py: these cover the paths that file
output does not obviously reveal (per-file batch results, sliding-window GC,
and all four synthesis-provider specifications).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

from Bio import SeqIO
from Bio.Restriction import RestrictionBatch
from Bio.Seq import Seq
from dnachisel.biotools import gc_content

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
SAMPLE = PROJECT_ROOT / "examples" / "data" / "sample_gene.fasta"
HIGHGC = PROJECT_ROOT / "examples" / "data" / "high_gc_sequence.fasta"

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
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
    found = RestrictionBatch(list(enzymes)).search(Seq(seq))
    return {e: p for e, p in found.items() if p}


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


def longest_homopolymer(seq):
    return max((len(m.group(0)) for m in re.finditer(r"(A+|T+|G+|C+)", seq)), default=0)


def test_batch_gc_honours_requested_range(tmp_path):
    out = tmp_path / "bgc"
    code, log = run_script_retry("gc_content_optimization.py", "--inputs", str(HIGHGC),
                           "--gc-min", "0.45", "--gc-max", "0.55",
                           "--output-dir", str(out))
    assert code == 0, log
    produced = list(out.glob("*.fasta"))
    assert len(produced) == 1
    assert 0.45 - 1e-9 <= gc_content(load(produced[0])) <= 0.55 + 1e-9


def test_batch_restriction_leaves_no_sites_in_each_file(tmp_path):
    out = tmp_path / "br"
    code, log = run_script_retry("restriction_site_removal.py",
                           "--inputs", f"{SAMPLE},{HIGHGC}",
                           "--output-dir", str(out))
    assert code == 0, log
    produced = sorted(out.glob("*.fasta"))
    assert len(produced) == 2
    for f in produced:
        assert cut_positions(load(f), ["BsaI", "BsmBI", "AarI", "BbsI"]) == {}


def test_batch_reports_partial_failure_with_nonzero_exit(tmp_path):
    out = tmp_path / "partial"
    code, log = run_script_retry("restriction_site_removal.py",
                           "--inputs", f"{SAMPLE},{tmp_path}/missing.fasta",
                           "--output-dir", str(out))
    assert code != 0, "a partially failed batch must not exit 0"
    assert "1 of 2 file(s) failed" in log
    assert len(list(out.glob("*.fasta"))) == 1, "the successful file must still be written"


def test_gc_window_constraints_hold(tmp_path):
    out = tmp_path / "g.fasta"
    code, log = run_script_retry("gc_content_optimization.py", "--input", str(HIGHGC),
                           "--output", str(out), "--gc-min", "0.4", "--gc-max", "0.6",
                           "--window-size", "50", "--window-gc-min", "0.25",
                           "--window-gc-max", "0.8")
    assert code == 0, log
    res = load(out)
    assert 0.4 - 1e-9 <= gc_content(res) <= 0.6 + 1e-9
    assert bad_windows(res, 0.25, 0.8, 50) == []


def test_every_provider_spec_holds(tmp_path):
    for provider in ("gen9", "idtdna", "twist", "genscript"):
        out = tmp_path / f"m_{provider}.fasta"
        code, log = run_script_retry("manufacturing_constraints.py", "--input", str(SAMPLE),
                               "--output", str(out), "--provider", provider)
        assert code == 0, log
        res = load(out)
        spec = mfg.PROVIDER_CONSTRAINTS[provider]
        assert cut_positions(res, [s.replace("_site", "") for s in spec["restrictions"]]) == {}, provider
        lo, hi = spec["gc_global"]
        assert lo - 1e-9 <= gc_content(res) <= hi + 1e-9, provider
        assert homopolymer_violations(res, spec["homopolymers"]) == {}, provider
        wlo, whi, win = spec["gc_window"]
        assert bad_windows(res, wlo, whi, win) == [], provider


def test_ambiguous_and_invalid_string_inputs_are_reported_clearly(tmp_path):
    code, log = run_script_retry("restriction_site_removal.py", "--input",
                           "ATGCATGCNNNATGCATGCATGC", "--output", str(tmp_path / "n.fasta"))
    assert code == 1 and "unsupported characters ['N']" in log

    code, log = run_script_retry("restriction_site_removal.py", "--input",
                           "ATGCXYZATGCATGCATGCATGC", "--output", str(tmp_path / "x.fasta"))
    assert code == 1 and "neither an existing file nor a DNA sequence" in log


def test_invalid_numeric_options_are_rejected_clearly(tmp_path):
    """Bad numeric values must give a clear message, not an internal error."""
    code, log = run_script_retry("gc_content_optimization.py", "--input", str(HIGHGC),
                           "--window-size", "0", "--output", str(tmp_path / "w.fasta"))
    assert code == 1 and "--window-size must be >= 1" in log

    code, log = run_script_retry("codon_optimization.py", "--length", "-5",
                           "--output", str(tmp_path / "l.fasta"))
    assert code == 1 and "--length must be >= 1" in log

    code, log = run_script_retry("restriction_site_removal.py", "--input", str(SAMPLE),
                           "--max-enzymes", "0", "--output", str(tmp_path / "m.fasta"))
    assert code == 1 and "--max-enzymes must be >= 1" in log


def _run_example(script, *args):
    proc = subprocess.run(
        [PY, str(PROJECT_ROOT / "examples" / script), *args],
        capture_output=True, text=True, cwd=str(PROJECT_ROOT), check=False,
    )
    return proc.returncode, proc.stdout + proc.stderr


def test_invalid_locations_are_rejected_clearly(tmp_path):
    """Bad --start/--end and coding regions must not surface internal errors."""
    out = tmp_path / "x.fasta"
    code, log = run_script_retry("codon_optimization.py", "--input", str(SAMPLE), "--species", "e_coli",
                           "--start", "500", "--end", "100", "--output", str(out))
    assert code == 1 and "end must be greater than start" in log

    code, log = run_script_retry("codon_optimization.py", "--input", str(SAMPLE), "--species", "e_coli",
                           "--start", "-30", "--end", "300", "--output", str(out))
    assert code == 1 and "start must be >= 0" in log

    code, log = run_script_retry("codon_optimization.py", "--input", str(SAMPLE), "--species", "e_coli",
                           "--start", "0", "--end", "99999", "--output", str(out))
    assert code == 1 and "beyond the sequence length" in log

    # the example script must reject the same cases
    code, log = _run_example("use_case_3_codon_optimization.py", "--input", str(SAMPLE),
                             "--species", "e_coli", "--start", "500", "--end", "100",
                             "--output", str(out))
    assert code == 1 and "must be greater than start" in log

    # comprehensive: a non-3x coding region must explain the reason
    code, log = run_script_retry("comprehensive_optimization.py", "--input", str(SAMPLE), "--species", "e_coli",
                           "--gc-target", "0.5", "--coding-start", "0", "--coding-end", "400",
                           "--coding-strand", "1", "--output", str(out))
    assert code == 1 and "Length not divisible by 3" in log

    code, log = _run_example("use_case_5_comprehensive_optimization.py", "--input", str(SAMPLE),
                             "--species", "e_coli", "--gc-target", "0.5",
                             "--coding-start", "0", "--coding-end", "99999", "--coding-strand", "1",
                             "--output", str(out))
    assert code == 1 and "beyond the sequence length" in log


def test_invalid_config_numeric_values_are_rejected(tmp_path):
    """--config values must be validated like CLI options (clear message)."""
    cfg = tmp_path / "gc.json"
    cfg.write_text(json.dumps({"window_size": 0}))
    code, log = run_script_retry("gc_content_optimization.py", "--config", str(cfg),
                           "--input", str(HIGHGC), "--output", str(tmp_path / "a.fasta"))
    assert code == 1 and "Sliding-window size must be >= 1" in log

    cfg2 = tmp_path / "codon.json"
    cfg2.write_text(json.dumps({"default_protein_length": 0}))
    code, log = run_script_retry("codon_optimization.py", "--config", str(cfg2),
                           "--output", str(tmp_path / "b.fasta"))
    assert code == 1 and "Random protein length must be >= 1" in log

    cfg3 = tmp_path / "mfg.json"
    cfg3.write_text(json.dumps({"default_sequence_length": -1}))
    code, log = run_script_retry("manufacturing_constraints.py", "--config", str(cfg3),
                           "--output", str(tmp_path / "c.fasta"))
    assert code == 1 and "Random sequence length must be >= 1" in log


def test_missing_file_error_message_is_not_doubled():
    """BUG-BH: the sync tools used to say 'File not found: Input file not found: …'."""
    import server

    for tool in ("remove_restriction_sites", "optimize_gc_content",
                 "apply_manufacturing_constraints"):
        result = getattr(server, tool)(input_file="/definitely/missing.fasta")
        assert result["status"] == "error", (tool, result)
        assert result["error"] == "Input file not found: /definitely/missing.fasta", (tool, result["error"])


def test_wrong_config_types_are_rejected(tmp_path):
    """A config value of the wrong type must be named, not cause a TypeError."""
    cases = [
        ("gc_content_optimization.py", {"gc_min": "0.4"}, ["--input", str(HIGHGC)],
         "Config key 'gc_min' must be a number"),
        ("gc_content_optimization.py", {"window_size": "50"}, ["--input", str(HIGHGC)],
         "Config key 'window_size' must be a number"),
        ("codon_optimization.py", {"available_species": "e_coli,s_cerevisiae"},
         ["--input", str(SAMPLE)], "Config key 'available_species' must be a list"),
        ("codon_optimization.py", {"species": 123}, ["--input", str(SAMPLE)],
         "Config key 'species' must be a string"),
        ("comprehensive_optimization.py", {"gc_target": "0.5"}, ["--input", str(SAMPLE)],
         "Config key 'gc_target' must be a number"),
        ("restriction_site_removal.py", {"default_enzymes": "BsaI"}, ["--input", str(SAMPLE)],
         "Config key 'default_enzymes' must be a list"),
        ("manufacturing_constraints.py", {"default_sequence_length": "10"},
         ["--input", str(SAMPLE)], "Config key 'default_sequence_length' must be a number"),
    ]
    for i, (script, cfg, extra, expected) in enumerate(cases):
        cfg_path = tmp_path / f"c{i}.json"
        cfg_path.write_text(json.dumps(cfg))
        code, log = run_script_retry(script, "--config", str(cfg_path), *extra,
                               "--output", str(tmp_path / f"o{i}.fasta"))
        assert code == 1, (script, cfg, log[-200:])
        assert expected in log, (script, cfg, log[-200:])


def test_output_format_is_validated_not_ignored(tmp_path):
    """'output_format' is declared in every DEFAULT_CONFIG - it must not be
    silently ignored when a user asks for a format the scripts cannot write."""
    bad = tmp_path / "fmt.json"
    bad.write_text(json.dumps({"output_format": "json"}))
    code, log = run_script_retry("gc_content_optimization.py", "--config", str(bad),
                           "--input", str(HIGHGC), "--output", str(tmp_path / "a.fasta"))
    assert code == 1 and "output_format" in log and "fasta" in log.lower(), log[-200:]

    ok = tmp_path / "fmt_ok.json"
    ok.write_text(json.dumps({"output_format": "FASTA"}))
    code, log = run_script_retry("gc_content_optimization.py", "--config", str(ok),
                           "--input", str(HIGHGC), "--output", str(tmp_path / "b.fasta"))
    assert code == 0, log[-200:]


def test_batch_inputs_with_same_stem_do_not_overwrite(tmp_path):
    """BUG-BK: a/gene.fasta and b/gene.fasta must both be produced."""
    a = tmp_path / "a"; b = tmp_path / "b"
    a.mkdir(); b.mkdir()
    (a / "gene.fasta").write_text(SAMPLE.read_text())
    (b / "gene.fasta").write_text(HIGHGC.read_text())

    for script, marker in (("restriction_site_removal.py", "restriction_removed"),
                           ("gc_content_optimization.py", "gc_optimized")):
        out = tmp_path / f"out_{marker}"
        code, log = run_script_retry(script, "--inputs", f"{a / 'gene.fasta'},{(b / 'gene.fasta')}",
                               "--output-dir", str(out))
        assert code == 0, log[-300:]
        produced = sorted(out.glob("*.fasta"))
        assert len(produced) == 2, (script, [p.name for p in produced])
        assert len({p.read_text() for p in produced}) == 2, "outputs must not overwrite each other"


def test_comprehensive_rejects_unimplemented_config_keys(tmp_path):
    """Declared-but-unimplemented keys must not be silently ignored (BUG-BR/BS)."""
    cases = [
        ({"manufacturing_provider": "twist"}, "manufacturing_provider"),
        ({"verify_translation": False}, "verify_translation"),
        ({"optimization_phases": ["objectives"]}, "optimization_phases"),
    ]
    for i, (cfg, key) in enumerate(cases):
        path = tmp_path / f"u{i}.json"
        path.write_text(json.dumps(cfg))
        code, log = run_script("comprehensive_optimization.py", "--config", str(path),
                               "--input", str(SAMPLE), "--output", str(tmp_path / f"o{i}.fasta"))
        assert code == 1, (key, log[-200:])
        assert key in log, (key, log[-200:])

    # the shipped config (keys removed) and a default run must still work
    code, log = run_script("comprehensive_optimization.py",
                           "--config", str(PROJECT_ROOT / "configs" / "comprehensive_optimization_config.json"),
                           "--input", str(SAMPLE), "--output", str(tmp_path / "ok.fasta"))
    assert code == 0, log[-200:]


ALL_SCRIPTS = (
    "restriction_site_removal.py",
    "gc_content_optimization.py",
    "codon_optimization.py",
    "manufacturing_constraints.py",
    "comprehensive_optimization.py",
)


def test_empty_sequence_is_rejected_clearly(tmp_path):
    """An empty/blank input file must give a clear message, not a raw internal error."""
    empty = tmp_path / "empty.fasta"
    empty.write_text("")
    blanks = tmp_path / "blanks.fasta"
    blanks.write_text(">only_header\n   \n\n")
    for script in ALL_SCRIPTS:
        for src in (empty, blanks):
            code, log = run_script(script, "--input", str(src),
                                   "--output", str(tmp_path / "out.fasta"))
            assert code == 1, f"{script} ({src.name}): expected exit 1, got {code}\n{log}"
            assert "empty" in log.lower(), f"{script} ({src.name}): unclear message\n{log}"
            for leaked in ("division by zero", "index out of range", "Traceback"):
                assert leaked not in log, f"{script} ({src.name}) leaked '{leaked}'\n{log}"


def test_blank_string_input_is_not_resolved_to_cwd(tmp_path):
    """An explicit empty string must be rejected, not treated as the current directory."""
    for script in ALL_SCRIPTS:
        code, log = run_script(script, "--input", "",
                               "--output", str(tmp_path / "out.fasta"))
        assert code != 0, f"{script}: expected non-zero exit, got {code}\n{log}"
        assert "Is a directory" not in log, f"{script} resolved '' to the cwd\n{log}"


def test_partial_location_flags_are_rejected(tmp_path):
    """A half-specified region must not be silently ignored (BUG-BY).

    A lone --start (or --coding-start/--coding-end/--coding-strand) used to be
    dropped, so the tool optimised the whole sequence (codon) or an
    auto-detected region (comprehensive) instead of the requested one.
    """
    out = tmp_path / "p.fasta"

    for flags, token in (
        (["--start", "0"], "--start and --end"),
        (["--end", "300"], "--start and --end"),
        (["--strand", "-1"], "--strand requires"),
    ):
        code, log = run_script("codon_optimization.py", "--input", str(SAMPLE),
                               *flags, "--output", str(out))
        assert code == 1 and token in log, f"codon {flags}: {log}"

    for flags, token in (
        (["--coding-start", "0"], "--coding-start and --coding-end"),
        (["--coding-end", "300"], "--coding-start and --coding-end"),
        (["--coding-strand", "-1"], "--coding-strand requires"),
    ):
        code, log = run_script("comprehensive_optimization.py", "--input", str(SAMPLE),
                               *flags, "--output", str(out))
        assert code == 1 and token in log, f"comprehensive {flags}: {log}"

    # the example scripts must reject the same half-specified regions
    code, log = _run_example("use_case_3_codon_optimization.py", "--input", str(SAMPLE),
                             "--start", "0", "--output", str(out))
    assert code == 1 and "--start and --end" in log, log

    code, log = _run_example("use_case_5_comprehensive_optimization.py", "--input", str(SAMPLE),
                             "--coding-start", "0", "--output", str(out))
    assert code == 1 and "--coding-start and --coding-end" in log, log


def test_long_sequence_string_is_treated_as_a_sequence(tmp_path):
    """A >255 nt sequence string must be optimised, not mistaken for a filename.

    BUG-BZ: on Linux ``Path(<720 nt seq>).exists()`` raised ENAMETOOLONG, so
    the three sync tools (and the scripts) errored on a documented input form.
    """
    seq = load(SAMPLE)  # 720 bp, all ATCG
    assert len(seq) > 255

    import server

    for tool in (server.remove_restriction_sites,
                 server.optimize_gc_content,
                 server.apply_manufacturing_constraints):
        res = tool(input_file=seq)
        assert res.get("status") == "success", (tool.__name__, res)
        assert len(res["result"]) == len(seq)

    # the CLI (argv) path must accept it too
    code, log = run_script("restriction_site_removal.py", "--input", seq,
                           "--output", str(tmp_path / "long.fasta"))
    assert code == 0, log
    assert load(tmp_path / "long.fasta") == res["result"] or len(load(tmp_path / "long.fasta")) == len(seq)


def test_example1_rejects_unknown_enzyme(tmp_path):
    """use_case_1 must reject an unknown enzyme, not silently no-op (BUG-CC).

    A typo used to create a meaningless literal pattern: the optimizer changed
    nothing yet the script printed 'Optimization complete!' and exited 0.
    """
    code, log = _run_example("use_case_1_restriction_site_removal.py",
                             "--input", str(SAMPLE), "--enzyme", "NotAZyme",
                             "--output", str(tmp_path / "u1.fasta"))
    assert code == 1 and "Unknown restriction enzyme" in log, log

    code, log = _run_example("use_case_1_restriction_site_removal.py",
                             "--input", str(SAMPLE), "--enzyme", "EcoRI",
                             "--output", str(tmp_path / "u1b.fasta"))
    assert code == 0, log


def test_homopolymer_helper_flags_the_boundary_run():
    """BUG-CF: HomopolymerPattern(base, N) forbids runs of N *or more*, so the
    verification helper must treat a run of exactly N as a violation."""
    limits = {"A": 3, "T": 3, "G": 3, "C": 3}
    assert homopolymer_violations("ATCG" + "A" * 2 + "CGTA", limits) == {}
    assert homopolymer_violations("ATCG" + "A" * 3 + "CGTA", limits) == {"A": 3}
    assert homopolymer_violations("ATCG" + "C" * 4 + "GTA", limits) == {"C": 4}
