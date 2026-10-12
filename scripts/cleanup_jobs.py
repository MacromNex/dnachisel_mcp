#!/usr/bin/env python3
"""Safely inspect, archive, or delete expired terminal DnaChisel jobs.

Safety model (R13 / A21), matching the house style used by the other MCP
projects in this workspace:

  * dry-run by default - nothing is mutated unless ``--apply`` is given;
  * deleting additionally requires the explicit ``--delete`` flag;
  * only jobs whose ``metadata.json`` reports a terminal status
    (completed / failed / cancelled) and whose ``completed_at`` is older than
    ``--older-than-days`` are eligible;
  * ``--archive-dir`` moves jobs into a ``YYYY-MM/<job_id>`` tree instead of
    deleting them;
  * every applied action is written to a ``cleanup-manifest-<ts>.json``.
"""

import argparse
import json
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


TERMINAL_STATUSES = ("completed", "failed", "cancelled")
ROOT = Path(__file__).resolve().parent.parent


def parse_timestamp(value: str) -> datetime:
    """Parse an ISO timestamp into a timezone-naive local datetime."""
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    return parsed


def load_metadata(job_dir: Path) -> Optional[Dict[str, Any]]:
    """Load metadata, skipping malformed or incomplete job directories."""
    metadata_file = job_dir / "metadata.json"
    if not metadata_file.is_file():
        return None
    try:
        metadata = json.loads(metadata_file.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(metadata, dict):
        return None
    return metadata


def discover_jobs(
    jobs_dir: Path,
    statuses: Iterable[str],
    older_than_days: float,
    now: Optional[datetime] = None,
) -> List[Dict[str, Any]]:
    """Return eligible terminal jobs without mutating the filesystem."""
    jobs_dir = jobs_dir.resolve()
    if not jobs_dir.is_dir():
        raise FileNotFoundError(f"Jobs directory not found: {jobs_dir}")

    now = now or datetime.now()
    cutoff = now - timedelta(days=older_than_days)
    status_set = set(statuses)
    eligible = []

    for job_dir in sorted(jobs_dir.iterdir(), key=lambda path: path.name):
        if job_dir.is_symlink() or not job_dir.is_dir():
            continue
        metadata = load_metadata(job_dir)
        if not metadata or metadata.get("status") not in status_set:
            continue
        completed_at = metadata.get("completed_at")
        if not completed_at:
            continue
        try:
            completed = parse_timestamp(completed_at)
        except (TypeError, ValueError):
            continue
        if completed > cutoff:
            continue
        eligible.append(
            {
                "job_id": metadata.get("job_id", job_dir.name),
                "job_name": metadata.get("job_name"),
                "status": metadata["status"],
                "completed_at": completed_at,
                "source": str(job_dir),
            }
        )

    return eligible


def archive_job(job: Dict[str, Any], archive_dir: Path) -> Dict[str, Any]:
    """Move one eligible job into a completed_at based archive tree."""
    source = Path(job["source"])
    month_dir = archive_dir / parse_timestamp(job["completed_at"]).strftime("%Y-%m")
    destination = month_dir / job["job_id"]
    if destination.exists():
        raise FileExistsError(f"Archive destination already exists: {destination}")
    month_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(destination))
    return {"destination": str(destination)}


def delete_job(job: Dict[str, Any]) -> Dict[str, Any]:
    """Delete one explicitly eligible job directory."""
    shutil.rmtree(Path(job["source"]))
    return {"destination": None}


def write_manifest(jobs_dir: Path, mode: str, records: List[Dict[str, Any]]) -> Path:
    """Persist a cleanup manifest inside the jobs directory."""
    manifest = {
        "created_at": datetime.now().isoformat(),
        "mode": mode,
        "jobs": records,
    }
    # Second-resolution names collided: two --apply runs in the same second
    # overwrote each other's manifest, losing an audit record (BUG-CG). Use
    # microseconds and still guarantee a fresh name.
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    manifest_path = jobs_dir / f"cleanup-manifest-{stamp}.json"
    counter = 1
    while manifest_path.exists():
        manifest_path = jobs_dir / f"cleanup-manifest-{stamp}-{counter}.json"
        counter += 1
    manifest_path.write_text(json.dumps(manifest, indent=2))
    return manifest_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect expired terminal DnaChisel jobs safely. Defaults to "
            "dry-run; use --apply with --archive-dir or --delete to mutate data."
        )
    )
    parser.add_argument(
        "--jobs-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "jobs",
        help="Job directory (default: project jobs/)",
    )
    parser.add_argument(
        "--status",
        nargs="+",
        choices=TERMINAL_STATUSES,
        default=list(TERMINAL_STATUSES),
        help="Terminal statuses eligible for cleanup",
    )
    parser.add_argument(
        "--older-than-days",
        type=float,
        default=30,
        help="Minimum completed age in days (default: 30)",
    )
    parser.add_argument(
        "--now",
        help="Override current time for deterministic dry-runs (ISO 8601)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview only (default)")
    mode.add_argument("--apply", action="store_true", help="Apply the selected action")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--archive-dir", type=Path, help="Move jobs into this archive")
    action.add_argument(
        "--delete", action="store_true", help="Permanently delete eligible jobs"
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.older_than_days < 0:
        parser.error("--older-than-days must be >= 0")
    if args.apply and not (args.archive_dir or args.delete):
        parser.error("--apply requires --archive-dir or --delete")

    try:
        now = parse_timestamp(args.now) if args.now else None
        jobs = discover_jobs(
            args.jobs_dir,
            statuses=args.status,
            older_than_days=args.older_than_days,
            now=now,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if not jobs:
        print("No eligible jobs.")
        return 0

    # --dry-run and --apply are mutually exclusive, so not applying is the
    # dry-run case; name it explicitly so the flag is actually honoured.
    will_apply = args.apply and not args.dry_run
    mode = "archive" if args.archive_dir else "delete" if args.delete else "inspect"
    if args.archive_dir is not None:
        # Warn when the archive lands inside the repository without being ignored:
        # a later 'git add -A' would sweep it (and the raw job data) into a commit.
        _arch = args.archive_dir.resolve()
        try:
            _rel = _arch.relative_to(ROOT)
        except ValueError:
            _rel = None
        if _rel is not None:
            _ignored = {"jobs", "results", "test_results", "env", "repo", "logs", "output", "tmp"}
            if not (_rel.parts and _rel.parts[0] in _ignored):
                print(
                    f"Warning: archive directory '{_arch}' is inside the repository "
                    f"({ROOT}) and is not gitignored - add it to .gitignore or use a path "
                    "outside the repo, otherwise 'git add -A' would commit it."
                )
    if not will_apply:
        for job in jobs:
            suffix = ""
            if args.archive_dir:
                suffix = f" -> {args.archive_dir}"
            print(
                f"DRY-RUN {job['status']} {job['completed_at']} "
                f"{job['job_id']}{suffix}"
            )
        return 0

    records = []
    had_error = False
    archive_dir = args.archive_dir.resolve() if args.archive_dir else None
    for job in jobs:
        record = dict(job)
        record["success"] = False
        try:
            if archive_dir:
                record.update(archive_job(job, archive_dir))
            else:
                record.update(delete_job(job))
            record["success"] = True
            print(f"{mode.upper()} {job['job_id']}")
        except Exception as exc:
            had_error = True
            record["error"] = str(exc)
            print(f"ERROR {job['job_id']}: {exc}", file=sys.stderr)
        records.append(record)

    manifest_path = write_manifest(args.jobs_dir.resolve(), mode, records)
    print(f"Manifest: {manifest_path}")
    return 1 if had_error else 0


if __name__ == "__main__":
    sys.exit(main())
