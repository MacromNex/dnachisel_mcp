"""Concurrency and config-driven semantic checks.

- many jobs submitted at once must all finish, with intact metadata and their
  own artifacts (no cross-talk, no leaked bookkeeping)
- parameters that come from a --config file must actually be ENFORCED in the
  output (provider spec, GC window, enzyme count) rather than merely parsed
"""

import json
import re
import subprocess
import sys
import time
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


def run_script(script, *args):
    proc = subprocess.run(
        [PY, str(PROJECT_ROOT / "scripts" / script), *args],
        capture_output=True, text=True, cwd=str(PROJECT_ROOT), check=False,
    )
    return proc.returncode, proc.stdout + proc.stderr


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


def test_concurrent_jobs_all_complete_cleanly():
    from jobs.manager import job_manager

    n = 6
    ids = []
    for i in range(n):
        if i % 2 == 0:
            r = job_manager.submit_job(
                script_path=str(PROJECT_ROOT / "scripts" / "restriction_site_removal.py"),
                args={"input": str(SAMPLE), "enzyme_names": ["BsaI"]},
                job_name=f"conc_r_{i}",
            )
        else:
            r = job_manager.submit_job(
                script_path=str(PROJECT_ROOT / "scripts" / "gc_content_optimization.py"),
                args={"input": str(HIGHGC), "gc_min": 0.45, "gc_max": 0.55},
                job_name=f"conc_g_{i}",
            )
        ids.append(r["job_id"])

    deadline = time.time() + 300
    while time.time() < deadline:
        states = [job_manager.get_job_status(j) for j in ids]
        if all(s.get("status") in ("completed", "failed", "cancelled") for s in states):
            break
        time.sleep(1)

    states = [job_manager.get_job_status(j) for j in ids]
    assert all(s.get("status") == "completed" for s in states), states

    outputs = set()
    for j in ids:
        meta = json.loads((PROJECT_ROOT / "jobs" / j / "metadata.json").read_text())
        assert meta["job_id"] == j and meta["completed_at"]
        res = job_manager.get_job_result(j)
        assert res.get("status") == "success" and res.get("result_available") is True
        outputs.add(res["output_file"])
    assert len(outputs) == n, "each job must have its own artifact"
    assert not job_manager._running_jobs, "bookkeeping must not leak"


def test_config_provider_is_enforced(tmp_path):
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"default_provider": "twist", "default_sequence_length": 2000}))
    out = tmp_path / "m.fasta"
    code, log = run_script("manufacturing_constraints.py", "--config", str(cfg),
                           "--input", str(SAMPLE), "--output", str(out))
    assert code == 0, log
    res = load(out)
    spec = mfg.PROVIDER_CONSTRAINTS["twist"]
    assert cut_positions(res, [s.replace("_site", "") for s in spec["restrictions"]]) == {}
    lo, hi = spec["gc_global"]
    assert lo - 1e-9 <= gc_content(res) <= hi + 1e-9
    wlo, whi, win = spec["gc_window"]
    assert bad_windows(res, wlo, whi, win) == []


def test_config_gc_window_is_enforced(tmp_path):
    cfg = tmp_path / "gc.json"
    cfg.write_text(json.dumps({"gc_min": 0.45, "gc_max": 0.55,
                               "window_size": 40, "window_gc_min": 0.4, "window_gc_max": 0.6}))
    out = tmp_path / "g.fasta"
    code, log = run_script("gc_content_optimization.py", "--config", str(cfg),
                           "--input", str(HIGHGC), "--output", str(out))
    assert code == 0, log
    res = load(out)
    assert 0.45 - 1e-9 <= gc_content(res) <= 0.55 + 1e-9
    assert bad_windows(res, 0.4, 0.6, 40) == []


def test_config_max_enzymes_is_enforced(tmp_path):
    cfg = tmp_path / "r.json"
    cfg.write_text(json.dumps({"max_enzymes": 3}))
    out = tmp_path / "r.fasta"
    code, log = run_script("restriction_site_removal.py", "--config", str(cfg),
                           "--input", str(SAMPLE), "--output", str(out))
    assert code == 0, log
    assert re.search(r"Enzymes targeted: (\d+)", log).group(1) == "3"
    assert cut_positions(load(out), ["BsaI", "BsmBI", "AarI"]) == {}


def _wait(job_manager, jid, timeout=300):
    deadline = time.time() + timeout
    st = job_manager.get_job_status(jid)
    while st.get("status") in ("pending", "running") and time.time() < deadline:
        time.sleep(1)
        st = job_manager.get_job_status(jid)
    return st


def test_submit_with_output_dir_reports_the_artifact(tmp_path):
    """BUG-BD: an explicit output_dir must not hide the produced file."""
    import server
    from jobs.manager import job_manager

    # codon (single file -> output_file)
    outdir = tmp_path / "codon"
    r = server.submit_codon_optimization(input_file=str(SAMPLE), species="e_coli",
                                         output_dir=str(outdir), job_name="od_codon")
    st = _wait(job_manager, r["job_id"])
    assert st.get("status") == "completed", st
    res = job_manager.get_job_result(r["job_id"])
    assert res.get("result_available") is True
    assert res.get("output_file", "").startswith(str(outdir))
    assert Path(res["output_file"]).exists() and "sequence" in res

    # comprehensive (single file -> output_file)
    outdir2 = tmp_path / "comp"
    r2 = server.submit_comprehensive_optimization(input_file=str(SAMPLE), species="e_coli",
                                                  gc_target=0.5, output_dir=str(outdir2),
                                                  job_name="od_comp")
    st2 = _wait(job_manager, r2["job_id"])
    assert st2.get("status") == "completed", st2
    res2 = job_manager.get_job_result(r2["job_id"])
    assert res2.get("result_available") is True
    assert res2.get("output_file", "").startswith(str(outdir2))


def test_malformed_job_metadata_does_not_break_job_management(tmp_path):
    """One bad job directory must not hide the others or crash the tools.

    BUG-CA: a metadata.json that is a JSON object but lacks 'status' made
    list_jobs() fail for the whole directory, and get_job_status()/
    get_job_result() raised KeyError straight through the MCP boundary.
    """
    from jobs.manager import JobManager

    jobs_dir = tmp_path / "jobs"
    (jobs_dir / "good1").mkdir(parents=True)
    (jobs_dir / "good1" / "metadata.json").write_text(
        json.dumps({"job_id": "good1", "job_name": "g", "status": "completed",
                    "submitted_at": "2026-01-01T00:00:00"})
    )
    # valid JSON object, missing 'status'
    (jobs_dir / "partial").mkdir()
    (jobs_dir / "partial" / "metadata.json").write_text(json.dumps({"job_id": "partial"}))
    # valid JSON, but not an object
    (jobs_dir / "notobj").mkdir()
    (jobs_dir / "notobj" / "metadata.json").write_text(json.dumps(["nope"]))

    mgr = JobManager(jobs_dir=jobs_dir)

    listing = mgr.list_jobs()
    assert listing["status"] == "success", listing
    assert [j["job_id"] for j in listing["jobs"]] == ["good1"]

    for jid in ("partial", "notobj"):
        st = mgr.get_job_status(jid)
        assert st["status"] == "error" and "error" in st, st
        res = mgr.get_job_result(jid)
        assert res["status"] == "error" and "error" in res, res

    # a good job still resolves normally
    assert mgr.get_job_status("good1")["status"] == "completed"


def test_list_jobs_skips_symlinked_job_dirs(tmp_path):
    """BUG-CI: a symlinked job dir aliased a real one, so list_jobs reported
    the same job twice. cleanup_jobs.discover_jobs already skips symlinks;
    list_jobs now does too."""
    import os

    import pytest

    from jobs.manager import JobManager

    jobs_dir = tmp_path / "jobs"
    real = jobs_dir / "real"
    real.mkdir(parents=True)
    (real / "metadata.json").write_text(
        json.dumps({"job_id": "real", "job_name": "r", "status": "completed",
                    "submitted_at": "2026-01-01T00:00:00"})
    )
    try:
        os.symlink(real, jobs_dir / "link")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not supported here")

    mgr = JobManager(jobs_dir=jobs_dir)
    ids = [j["job_id"] for j in mgr.list_jobs()["jobs"]]
    assert ids == ["real"], f"expected the job once, got {ids}"


def test_presets_type_iis_matches_the_shipped_config():
    """BUG-CK: get_optimization_presets advertised type_iis as
    ["BsaI","BsmBI","BbsI","AarI"] while the shipped config lists six
    (adding SapI and BtgZI)."""
    import server

    presets = server.get_optimization_presets()
    cfg = json.loads(
        (PROJECT_ROOT / "configs" / "restriction_site_removal_config.json").read_text()
    )
    assert presets["common_enzyme_sets"]["type_iis"] == cfg["enzyme_sets"]["type_iis"]
