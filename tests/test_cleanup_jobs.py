"""Safety and behavior tests for the job cleanup utility."""

import json
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANUP_SCRIPT = PROJECT_ROOT / "scripts" / "cleanup_jobs.py"


def make_job(jobs_dir, job_id, status, completed_at):
    job_dir = jobs_dir / job_id
    job_dir.mkdir(parents=True)
    (job_dir / "metadata.json").write_text(
        json.dumps(
            {
                "job_id": job_id,
                "job_name": job_id,
                "status": status,
                "completed_at": completed_at,
            }
        )
    )
    (job_dir / "job.log").write_text("log\n")
    return job_dir


def run_cleanup(jobs_dir, *args):
    return subprocess.run(
        [sys.executable, str(CLEANUP_SCRIPT), "--jobs-dir", str(jobs_dir), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_dry_run_selects_only_old_terminal_jobs(tmp_path):
    jobs_dir = tmp_path / "jobs"
    old = make_job(jobs_dir, "old-job", "completed", "2026-01-01T00:00:00")
    recent = make_job(jobs_dir, "recent-job", "completed", "2026-10-06T00:00:00")
    running = make_job(jobs_dir, "running-job", "running", "2026-01-01T00:00:00")
    corrupt = jobs_dir / "corrupt-job"
    corrupt.mkdir()
    (corrupt / "metadata.json").write_text("{bad json")

    result = run_cleanup(
        jobs_dir, "--older-than-days", "30", "--dry-run", "--now", "2026-10-07T00:00:00"
    )

    assert result.returncode == 0
    assert "old-job" in result.stdout
    assert "recent-job" not in result.stdout
    assert "running-job" not in result.stdout
    assert "corrupt-job" not in result.stdout
    assert old.exists() and recent.exists() and running.exists()


def test_apply_archive_moves_jobs_and_writes_manifest(tmp_path):
    jobs_dir = tmp_path / "jobs"
    old = make_job(jobs_dir, "old-job", "completed", "2026-01-01T00:00:00")
    running = make_job(jobs_dir, "running-job", "running", "2026-01-01T00:00:00")
    archive = tmp_path / "archive"

    result = run_cleanup(
        jobs_dir,
        "--older-than-days",
        "30",
        "--now",
        "2026-10-07T00:00:00",
        "--archive-dir",
        str(archive),
        "--apply",
    )

    assert result.returncode == 0
    assert not old.exists()
    assert running.exists()
    assert (archive / "2026-01" / "old-job" / "metadata.json").exists()
    manifests = list(jobs_dir.glob("cleanup-manifest-*.json"))
    assert len(manifests) == 1
    manifest = json.loads(manifests[0].read_text())
    assert manifest["mode"] == "archive"
    assert manifest["jobs"][0]["job_id"] == "old-job"
    assert manifest["jobs"][0]["success"] is True


def test_apply_delete_requires_explicit_delete_flag(tmp_path):
    jobs_dir = tmp_path / "jobs"
    old = make_job(jobs_dir, "old-job", "failed", "2026-01-01T00:00:00")

    missing_action = run_cleanup(
        jobs_dir, "--older-than-days", "30", "--now", "2026-10-07T00:00:00", "--apply"
    )
    assert missing_action.returncode != 0
    assert old.exists()

    deleted = run_cleanup(
        jobs_dir,
        "--older-than-days",
        "30",
        "--now",
        "2026-10-07T00:00:00",
        "--delete",
        "--apply",
    )
    assert deleted.returncode == 0
    assert not old.exists()
    assert list(jobs_dir.glob("cleanup-manifest-*.json"))


def test_cancel_status_is_eligible_and_missing_dir_errors(tmp_path):
    jobs_dir = tmp_path / "jobs"
    cancelled = make_job(jobs_dir, "cancelled-job", "cancelled", "2026-01-01T00:00:00")
    preview = run_cleanup(
        jobs_dir,
        "--older-than-days",
        "30",
        "--now",
        "2026-10-07T00:00:00",
        "--status",
        "cancelled",
    )
    assert preview.returncode == 0
    assert "cancelled-job" in preview.stdout
    assert cancelled.exists()

    missing = run_cleanup(tmp_path / "nope", "--dry-run")
    assert missing.returncode == 2


def test_warns_when_archive_dir_is_inside_the_repo(tmp_path):
    """An in-repo archive would be picked up by 'git add -A' - warn about it."""
    jobs_dir = tmp_path / "jobs"
    make_job(jobs_dir, "old-job", "completed", "2026-01-01T00:00:00")

    inside = PROJECT_ROOT / "job-archive-test"
    result = run_cleanup(jobs_dir, "--older-than-days", "30",
                         "--now", "2026-10-07T00:00:00",
                         "--archive-dir", str(inside), "--dry-run")
    assert result.returncode == 0
    assert "is inside the repository" in result.stdout
    assert not inside.exists(), "a dry run must not create the archive"

    outside = tmp_path / "archive"
    result2 = run_cleanup(jobs_dir, "--older-than-days", "30",
                          "--now", "2026-10-07T00:00:00",
                          "--archive-dir", str(outside), "--dry-run")
    assert "is inside the repository" not in result2.stdout


def test_negative_older_than_days_is_rejected(tmp_path):
    """A negative age is meaningless and must be rejected, not treated as 0.

    BUG-CB: --older-than-days -1 selected every terminal job (cutoff in the
    future), so '--delete --apply' would have removed them all.
    """
    jobs_dir = tmp_path / "jobs"
    make_job(jobs_dir, "old", "completed", "2026-01-01T00:00:00")

    result = run_cleanup(jobs_dir, "--older-than-days", "-1",
                         "--now", "2026-10-01T00:00:00")
    assert result.returncode != 0
    assert "--older-than-days must be >= 0" in (result.stdout + result.stderr)

    # 0 is still valid (everything terminal is already eligible)
    ok = run_cleanup(jobs_dir, "--older-than-days", "0",
                     "--now", "2026-10-01T00:00:00")
    assert ok.returncode == 0, ok.stdout + ok.stderr


def test_manifest_names_are_unique_within_a_second(tmp_path, monkeypatch):
    """BUG-CG: two --apply runs in the same second must not overwrite each
    other's cleanup manifest (that would destroy an audit record)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("cleanup_jobs_mod", CLEANUP_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    jobs_dir = tmp_path / "jobs"
    jobs_dir.mkdir()

    fixed = mod.datetime(2026, 10, 12, 14, 15, 6, 123456)

    class FrozenDateTime(mod.datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed

    monkeypatch.setattr(mod, "datetime", FrozenDateTime)

    p1 = mod.write_manifest(jobs_dir, "archive", [{"job_id": "a"}])
    p2 = mod.write_manifest(jobs_dir, "archive", [{"job_id": "b"}])
    assert p1 != p2, "the frozen second produced the same manifest name twice"
    assert p1.exists() and p2.exists()
    assert len(list(jobs_dir.glob("cleanup-manifest-*.json"))) == 2
