"""Job management for long-running tasks."""

import uuid
import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from loguru import logger

class JobStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class JobManager:
    """Manages asynchronous job execution."""

    def __init__(self, jobs_dir: Path = None):
        self.jobs_dir = jobs_dir or Path(__file__).parent.parent.parent / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._running_jobs: Dict[str, subprocess.Popen] = {}
        self._cancelled: set = set()

    def submit_job(
        self,
        script_path: str,
        args: Dict[str, Any],
        job_name: str = None
    ) -> Dict[str, Any]:
        """Submit a new job for background execution.

        Args:
            script_path: Path to the script to run
            args: Arguments to pass to the script
            job_name: Optional name for the job

        Returns:
            Dict with job_id and status
        """
        job_id = str(uuid.uuid4())[:8]
        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        # Save job metadata
        metadata = {
            "job_id": job_id,
            "job_name": job_name or f"job_{job_id}",
            "script": script_path,
            "args": args,
            "status": JobStatus.PENDING.value,
            "submitted_at": datetime.now().isoformat(),
            "started_at": None,
            "completed_at": None,
            "error": None
        }

        self._save_metadata(job_id, metadata)

        # Start job in background
        self._start_job(job_id, script_path, args, job_dir)

        return {
            "status": "submitted",
            "job_id": job_id,
            "message": f"Job submitted. Use get_job_status('{job_id}') to check progress."
        }

    def _start_job(self, job_id: str, script_path: str, args: Dict, job_dir: Path):
        """Start job execution in background thread."""
        def run_job():
            metadata = self._load_metadata(job_id)
            metadata["status"] = JobStatus.RUNNING.value
            metadata["started_at"] = datetime.now().isoformat()
            self._save_metadata(job_id, metadata)

            try:
                # Build command
                cmd = [sys.executable, script_path]
                for key, value in args.items():
                    if value is not None:
                        # Handle different argument types
                        if key == "enzyme_names" and isinstance(value, list):
                            # Multiple enzyme flags
                            for enzyme in value:
                                cmd.extend(["--enzyme", str(enzyme)])
                        elif isinstance(value, bool):
                            if value:  # Only add flag if True
                                cmd.append(f"--{key.replace('_', '-')}")
                        elif isinstance(value, list):
                            # Convert list to comma-separated string
                            cmd.extend([f"--{key.replace('_', '-')}", ",".join(map(str, value))])
                        else:
                            cmd.extend([f"--{key.replace('_', '-')}", str(value)])

                # Set output paths if not provided
                if "output" not in args and "output_file" not in args and "output_dir" not in args:
                    output_file = job_dir / "output.fasta"
                    cmd.extend(["--output", str(output_file)])

                # Run script
                log_file = job_dir / "job.log"
                with open(log_file, 'w') as log:
                    process = subprocess.Popen(
                        cmd,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        cwd=str(Path(script_path).parent.parent)
                    )
                    self._running_jobs[job_id] = process
                    process.wait()

                # Update status (do not overwrite a cancellation)
                if job_id in self._cancelled:
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata["error"] = None
                elif process.returncode == 0:
                    metadata["status"] = JobStatus.COMPLETED.value
                    # Record the artifact the caller asked for (an explicit
                    # --output, e.g. <output_dir>/codon_optimized.fasta) before
                    # falling back to the manager's own default location.
                    script_root = Path(script_path).parent.parent
                    candidates = []
                    for key in ("output", "output_file"):
                        value = args.get(key)
                        if value:
                            candidate = Path(str(value))
                            if not candidate.is_absolute():
                                candidate = script_root / candidate
                            candidates.append(candidate)
                    candidates.append(job_dir / "output.fasta")
                    for candidate in candidates:
                        if candidate.exists():
                            metadata["output_file"] = str(candidate)
                            break
                    # Batch jobs write several files into --output-dir instead
                    out_dir = args.get("output_dir")
                    if out_dir and Path(out_dir).is_dir():
                        produced = sorted(
                            str(p) for p in Path(out_dir).iterdir() if p.is_file()
                        )
                        if produced:
                            metadata["output_files"] = produced
                else:
                    metadata["status"] = JobStatus.FAILED.value
                    metadata["error"] = f"Process exited with code {process.returncode}"

            except Exception as e:
                metadata["status"] = JobStatus.FAILED.value
                metadata["error"] = str(e)
                logger.error(f"Job {job_id} failed: {e}")

            finally:
                if job_id in self._cancelled:
                    metadata["status"] = JobStatus.CANCELLED.value
                metadata["completed_at"] = datetime.now().isoformat()
                self._save_metadata(job_id, metadata)
                self._running_jobs.pop(job_id, None)
                self._cancelled.discard(job_id)

        thread = threading.Thread(target=run_job, daemon=True)
        thread.start()

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a submitted job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}
        if "status" not in metadata:
            return {
                "status": "error",
                "error": f"Job {job_id} metadata is malformed (missing 'status')",
            }

        result = {
            "job_id": job_id,
            "job_name": metadata.get("job_name"),
            "status": metadata["status"],
            "submitted_at": metadata.get("submitted_at"),
            "started_at": metadata.get("started_at"),
            "completed_at": metadata.get("completed_at")
        }

        if metadata["status"] == JobStatus.FAILED.value:
            result["error"] = metadata.get("error")

        if metadata["status"] == JobStatus.COMPLETED.value:
            result["output_file"] = metadata.get("output_file")

        return result

    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        """Get results of a completed job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        if "status" not in metadata:
            return {
                "status": "error",
                "error": f"Job {job_id} metadata is malformed (missing 'status')",
            }

        if metadata["status"] != JobStatus.COMPLETED.value:
            return {
                "status": "error",
                "error": f"Job not completed. Current status: {metadata['status']}"
            }

        # Load output file if available
        output_file = metadata.get("output_file")
        output_files = metadata.get("output_files") or []
        result = {"status": "success", "job_id": job_id}
        result["result_available"] = bool(
            (output_file and Path(output_file).exists()) or output_files
        )
        if output_files:
            result["output_files"] = output_files

        if output_file and Path(output_file).exists():
            try:
                with open(output_file) as f:
                    content = f.read().strip()
                    result["output_file"] = output_file
                    result["output_content"] = content
                    # Also provide sequence if it's a FASTA file
                    if content.startswith('>'):
                        lines = content.split('\n')
                        sequence = ''.join(lines[1:])
                        result["sequence"] = sequence
                        result["sequence_length"] = len(sequence)
            except Exception as e:
                result["error"] = f"Failed to read output file: {e}"

        return result

    def get_job_log(self, job_id: str, tail: int = 50) -> Dict[str, Any]:
        """Get log output from a job."""
        job_dir = self.jobs_dir / job_id
        log_file = job_dir / "job.log"

        if not log_file.exists():
            return {"status": "error", "error": f"Log not found for job {job_id}"}

        try:
            with open(log_file) as f:
                lines = f.readlines()

            # tail <= 0 (or None) means "all lines"; a negative value must not
            # silently slice from the front (lines[-(-5):] == lines[5:]).
            selected = lines if tail is None or tail <= 0 else lines[-tail:]

            return {
                "status": "success",
                "job_id": job_id,
                "log_lines": selected,
                "total_lines": len(lines)
            }
        except Exception as e:
            return {"status": "error", "error": f"Failed to read log: {e}"}

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        """Cancel a running job."""
        if job_id in self._running_jobs:
            try:
                self._cancelled.add(job_id)
                self._running_jobs[job_id].terminate()
                metadata = self._load_metadata(job_id)
                if metadata:
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata["completed_at"] = datetime.now().isoformat()
                    self._save_metadata(job_id, metadata)
                return {"status": "success", "message": f"Job {job_id} cancelled"}
            except Exception as e:
                return {"status": "error", "error": f"Failed to cancel job: {e}"}

        return {"status": "error", "error": f"Job {job_id} not running"}

    def list_jobs(self, status: Optional[str] = None) -> Dict[str, Any]:
        """List all jobs, optionally filtered by status."""
        jobs = []
        try:
            for job_dir in self.jobs_dir.iterdir():
                # Skip symlinks: a symlinked job dir aliases a real one and would
                # be listed twice (cleanup_jobs.discover_jobs skips them too).
                if job_dir.is_dir() and not job_dir.is_symlink():
                    metadata = self._load_metadata(job_dir.name)
                    if metadata and metadata.get("status"):
                        if status is None or metadata["status"] == status:
                            jobs.append({
                                "job_id": metadata.get("job_id", job_dir.name),
                                "job_name": metadata.get("job_name"),
                                "status": metadata["status"],
                                "submitted_at": metadata.get("submitted_at"),
                                "script": metadata.get("script", "").split("/")[-1] if metadata.get("script") else None
                            })

            # Sort by submission time (newest first)
            jobs.sort(key=lambda x: x.get("submitted_at", ""), reverse=True)

            return {"status": "success", "jobs": jobs, "total": len(jobs)}
        except Exception as e:
            return {"status": "error", "error": f"Failed to list jobs: {e}"}

    def _save_metadata(self, job_id: str, metadata: Dict):
        """Save job metadata to disk atomically (write temp file, then rename).

        Writing in place truncates the file first, so a concurrent
        get_job_status() could read a half-written file, hit a JSONDecodeError
        and report the job as "not found".
        """
        try:
            meta_file = self.jobs_dir / job_id / "metadata.json"
            meta_file.parent.mkdir(parents=True, exist_ok=True)
            tmp_file = meta_file.with_name(f"metadata.{uuid.uuid4().hex[:8]}.tmp")
            with open(tmp_file, 'w') as f:
                json.dump(metadata, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_file, meta_file)
        except Exception as e:
            logger.error(f"Failed to save metadata for job {job_id}: {e}")

    def _load_metadata(self, job_id: str) -> Optional[Dict]:
        """Load job metadata from disk."""
        try:
            meta_file = self.jobs_dir / job_id / "metadata.json"
            if meta_file.exists():
                with open(meta_file) as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    logger.warning(
                        f"Job {job_id} metadata is not a JSON object; ignoring it"
                    )
                    return None
                return data
        except Exception as e:
            logger.error(f"Failed to load metadata for job {job_id}: {e}")
        return None

# Global job manager instance
job_manager = JobManager()