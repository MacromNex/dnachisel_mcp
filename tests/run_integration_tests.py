#!/usr/bin/env python3
"""Automated integration test runner for MCP server."""

import json
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

# Add the project root to Python path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

try:
    import sys
    import os
    sys.path.insert(0, str(PROJECT_ROOT))
    from server import mcp
    from jobs.manager import job_manager
except ImportError as e:
    print(f"❌ Failed to import MCP server components: {e}")
    print(f"PROJECT_ROOT: {PROJECT_ROOT}")
    print(f"Python path: {sys.path}")
    sys.exit(1)

class MCPTestRunner:
    """Comprehensive test runner for MCP server integration."""

    def __init__(self, server_path: str):
        self.server_path = Path(server_path)
        self.project_root = PROJECT_ROOT
        self.results = {
            "test_date": datetime.now().isoformat(),
            "server_path": str(server_path),
            "project_root": str(self.project_root),
            "tests": {},
            "issues": [],
            "summary": {}
        }
        self.job_ids = []  # Track jobs for cleanup
        self.issues = []   # Human-readable issues collected during the run

    def log(self, message: str, status: str = "INFO"):
        """Log a message with timestamp."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {status}: {message}")

    def test_server_startup(self) -> bool:
        """Test that server starts without errors."""
        self.log("Testing server startup...")
        try:
            # Test import
            from server import mcp

            # Test tool count (should be 14)
            # Note: FastMCP doesn't have a direct list_tools method
            # Count @mcp.tool decorators in source
            with open(self.server_path, 'r') as f:
                content = f.read()
            tool_count = content.count('@mcp.tool()')

            success = tool_count >= 10  # Expect at least 10 tools
            self.results["tests"]["server_startup"] = {
                "status": "passed" if success else "failed",
                "tool_count": tool_count,
                "expected_min": 10
            }

            self.log(f"Found {tool_count} tools", "PASS" if success else "FAIL")
            return success

        except Exception as e:
            self.results["tests"]["server_startup"] = {
                "status": "error",
                "error": str(e)
            }
            self.log(f"Server startup failed: {e}", "FAIL")
            return False

    def test_tool_imports(self) -> bool:
        """Test that all tool functions can be imported."""
        self.log("Testing tool imports...")
        try:
            from server import (
                get_job_status, get_job_result, get_job_log,
                cancel_job, list_jobs, remove_restriction_sites,
                optimize_gc_content, apply_manufacturing_constraints,
                submit_codon_optimization, submit_comprehensive_optimization,
                submit_batch_restriction_site_removal, submit_batch_gc_optimization,
                validate_dna_sequence, get_optimization_presets
            )

            self.results["tests"]["tool_imports"] = {
                "status": "passed",
                "imported_tools": [
                    "get_job_status", "get_job_result", "get_job_log",
                    "cancel_job", "list_jobs", "remove_restriction_sites",
                    "optimize_gc_content", "apply_manufacturing_constraints",
                    "submit_codon_optimization", "submit_comprehensive_optimization",
                    "submit_batch_restriction_site_removal", "submit_batch_gc_optimization",
                    "validate_dna_sequence", "get_optimization_presets"
                ]
            }
            self.log("All tool functions imported successfully", "PASS")
            return True

        except Exception as e:
            self.results["tests"]["tool_imports"] = {
                "status": "error",
                "error": str(e)
            }
            self.log(f"Tool import failed: {e}", "FAIL")
            return False

    def test_job_manager(self) -> bool:
        """Test job manager basic functionality."""
        self.log("Testing job manager...")
        try:
            # Test listing jobs (should not crash)
            jobs = job_manager.list_jobs()

            # Test job directory exists
            job_dir = self.project_root / "jobs"
            job_dir_exists = job_dir.exists()

            if not job_dir_exists:
                job_dir.mkdir(parents=True, exist_ok=True)
                self.log("Created jobs directory", "INFO")

            self.results["tests"]["job_manager"] = {
                "status": "passed",
                "job_directory_exists": True,
                "initial_job_count": len(jobs.get("jobs", []))
            }
            self.log("Job manager working correctly", "PASS")
            return True

        except Exception as e:
            self.results["tests"]["job_manager"] = {
                "status": "error",
                "error": str(e)
            }
            self.log(f"Job manager test failed: {e}", "FAIL")
            return False

    def test_sample_data_availability(self) -> bool:
        """Test that sample data files exist."""
        self.log("Testing sample data availability...")
        data_dir = self.project_root / "examples" / "data"
        required_files = [
            "sample_gene.fasta",
            "high_gc_sequence.fasta"
        ]

        missing_files = []
        available_files = []

        for file in required_files:
            file_path = data_dir / file
            if file_path.exists():
                available_files.append(file)
            else:
                missing_files.append(file)

        success = len(missing_files) == 0
        self.results["tests"]["sample_data"] = {
            "status": "passed" if success else "failed",
            "data_directory": str(data_dir),
            "available_files": available_files,
            "missing_files": missing_files
        }

        if success:
            self.log(f"All {len(available_files)} sample files available", "PASS")
        else:
            self.log(f"Missing files: {missing_files}", "FAIL")
            self.issues.append(f"Missing sample data files: {missing_files}")

        return success

    def test_sync_tool_execution(self) -> bool:
        """Test synchronous tool execution."""
        self.log("Testing synchronous tool execution...")

        # Test sequence validation (doesn't require files)
        try:
            from server import validate_dna_sequence
            result = validate_dna_sequence("ATGCGTACGTAGCTAGCTAG")

            success = (
                isinstance(result, dict) and
                result.get("status") == "success" and
                result.get("valid") == True
            )

            self.results["tests"]["sync_tool_execution"] = {
                "status": "passed" if success else "failed",
                "test_tool": "validate_dna_sequence",
                "result": result
            }

            if success:
                self.log("Sync tool execution working", "PASS")
            else:
                self.log(f"Sync tool returned: {result}", "FAIL")
                self.issues.append("Sync tool execution failed")

            return success

        except Exception as e:
            self.results["tests"]["sync_tool_execution"] = {
                "status": "error",
                "error": str(e)
            }
            self.log(f"Sync tool execution failed: {e}", "FAIL")
            self.issues.append(f"Sync tool execution error: {e}")
            return False

    def test_preset_retrieval(self) -> bool:
        """Test preset/configuration retrieval."""
        self.log("Testing preset retrieval...")
        try:
            from server import get_optimization_presets
            result = get_optimization_presets()

            success = (
                isinstance(result, dict) and
                result.get("status") == "success" and
                "species" in result and
                len(result["species"]) > 0
            )

            self.results["tests"]["preset_retrieval"] = {
                "status": "passed" if success else "failed",
                "species_count": len(result.get("species", [])),
                "providers_count": len(result.get("synthesis_providers", [])),
                "enzyme_sets": list(result.get("common_enzyme_sets", {}).keys())
            }

            if success:
                self.log(f"Presets retrieved: {len(result['species'])} species", "PASS")
            else:
                self.log("Preset retrieval failed", "FAIL")
                self.issues.append("Preset retrieval failed")

            return success

        except Exception as e:
            self.results["tests"]["preset_retrieval"] = {
                "status": "error",
                "error": str(e)
            }
            self.log(f"Preset retrieval failed: {e}", "FAIL")
            return False

    def test_job_submission_workflow(self) -> bool:
        """Test job submission and tracking workflow."""
        self.log("Testing job submission workflow...")

        # Skip if sample data not available
        sample_file = self.project_root / "examples" / "data" / "sample_gene.fasta"
        if not sample_file.exists():
            self.log("Sample data not available, skipping job submission test", "SKIP")
            self.results["tests"]["job_submission"] = {
                "status": "skipped",
                "reason": "Sample data not available"
            }
            return True

        try:
            from server import submit_codon_optimization, get_job_status

            # Submit a job
            job_result = submit_codon_optimization(
                input_file=str(sample_file),
                species="e_coli",
                job_name="integration_test"
            )

            if not isinstance(job_result, dict) or "job_id" not in job_result:
                self.log(f"Job submission failed: {job_result}", "FAIL")
                self.results["tests"]["job_submission"] = {
                    "status": "failed",
                    "error": "No job_id returned"
                }
                return False

            job_id = job_result["job_id"]
            self.job_ids.append(job_id)
            self.log(f"Job submitted: {job_id}", "INFO")

            # Poll until the job reaches a terminal status. Submission alone
            # is not success: we require terminal completed + a real artifact.
            deadline = time.time() + 180
            status_result = get_job_status(job_id)
            while status_result.get("status") in ("pending", "running") and time.time() < deadline:
                time.sleep(1)
                status_result = get_job_status(job_id)

            terminal = status_result.get("status")
            artifact_info = None
            artifact_ok = False
            if terminal == "completed":
                from server import get_job_result
                job_detail = get_job_result(job_id)
                out_file = job_detail.get("output_file")
                if out_file and Path(out_file).exists():
                    content = Path(out_file).read_text().strip()
                    artifact_ok = content.startswith(">") and len(content) > 1
                    artifact_info = {"output_file": out_file, "bytes": Path(out_file).stat().st_size}

            success = terminal == "completed" and artifact_ok

            self.results["tests"]["job_submission"] = {
                "status": "passed" if success else "failed",
                "job_id": job_id,
                "terminal_status": terminal,
                "artifact": artifact_info,
                "submission_result": job_result,
                "status_result": status_result
            }

            if success:
                self.log(f"Job {job_id} completed with artifact", "PASS")
            else:
                self.log(f"Job did not complete successfully (status={terminal})", "FAIL")
                self.issues.append(f"Job submission workflow failed (status={terminal})")

            return success

        except Exception as e:
            self.results["tests"]["job_submission"] = {
                "status": "error",
                "error": str(e)
            }
            self.log(f"Job submission test failed: {e}", "FAIL")
            self.issues.append(f"Job submission error: {e}")
            return False

    def test_error_handling(self) -> bool:
        """Test error handling with invalid inputs."""
        self.log("Testing error handling...")
        try:
            from server import remove_restriction_sites

            # Test with non-existent file
            result = remove_restriction_sites("/nonexistent/fake_file.fasta")

            success = (
                isinstance(result, dict) and
                result.get("status") == "error" and
                "error" in result
            )

            self.results["tests"]["error_handling"] = {
                "status": "passed" if success else "failed",
                "test_result": result,
                "expected_error": True
            }

            if success:
                self.log("Error handling working correctly", "PASS")
            else:
                self.log(f"Error handling failed: {result}", "FAIL")
                self.issues.append("Error handling not working properly")

            return success

        except Exception as e:
            self.results["tests"]["error_handling"] = {
                "status": "error",
                "error": str(e)
            }
            self.log(f"Error handling test failed: {e}", "FAIL")
            return False

    def test_tool_payloads_are_json_serializable(self) -> bool:
        """Every sync tool payload must survive json.dumps (MCP output schema)."""
        self.log("Testing tool payload serializability...")
        sample = self.project_root / "examples" / "data" / "sample_gene.fasta"
        highgc = self.project_root / "examples" / "data" / "high_gc_sequence.fasta"
        if not sample.exists() or not highgc.exists():
            self.results["tests"]["payload_json"] = {"status": "skipped", "reason": "sample data missing"}
            return True
        try:
            import json as _json
            from server import (
                remove_restriction_sites, optimize_gc_content,
                apply_manufacturing_constraints, validate_dna_sequence,
                get_optimization_presets,
            )
            payloads = {
                "remove_restriction_sites": remove_restriction_sites(str(sample), enzyme_names=["BsaI"]),
                "optimize_gc_content": optimize_gc_content(str(highgc), gc_min=0.4, gc_max=0.6),
                "apply_manufacturing_constraints": apply_manufacturing_constraints(str(sample), provider="gen9"),
                "validate_dna_sequence": validate_dna_sequence("ATGCGTACGTAGCTAGCTAG"),
                "get_optimization_presets": get_optimization_presets(),
            }
            offenders = {}
            for name, payload in payloads.items():
                try:
                    _json.dumps(payload)
                except (TypeError, ValueError) as exc:
                    offenders[name] = str(exc)
            success = not offenders
            self.results["tests"]["payload_json"] = {
                "status": "passed" if success else "failed",
                "offenders": offenders,
            }
            if success:
                self.log(f"All {len(payloads)} sync payloads are JSON-serializable", "PASS")
            else:
                self.log(f"Non-serializable payloads: {offenders}", "FAIL")
                self.issues.append(f"non-serializable tool payloads: {list(offenders)}")
            return success
        except Exception as e:
            self.results["tests"]["payload_json"] = {"status": "error", "error": str(e)}
            self.log(f"Payload test failed: {e}", "FAIL")
            self.issues.append(f"payload json error: {e}")
            return False

    def test_sync_tool_artifacts(self) -> bool:
        """Run a sync tool end-to-end and verify the FASTA artifact."""
        self.log("Testing sync tool artifact...")
        sample = self.project_root / "examples" / "data" / "sample_gene.fasta"
        if not sample.exists():
            self.results["tests"]["sync_tool_artifacts"] = {"status": "skipped", "reason": "sample data missing"}
            return True
        try:
            from server import remove_restriction_sites
            out_dir = Path(tempfile.mkdtemp(prefix="dnachisel_sync_"))
            out_file = out_dir / "no_sites.fasta"
            result = remove_restriction_sites(
                input_file=str(sample), enzyme_names=["BsaI"], output_file=str(out_file))
            content = out_file.read_text().strip() if out_file.exists() else ""
            success = (
                isinstance(result, dict) and result.get("status") == "success"
                and content.startswith(">") and len(content) > 1
            )
            self.results["tests"]["sync_tool_artifacts"] = {
                "status": "passed" if success else "failed",
                "tool": "remove_restriction_sites",
                "output_file": str(out_file),
                "bytes": out_file.stat().st_size if out_file.exists() else 0,
            }
            if success:
                self.log(f"Sync artifact written ({out_file.stat().st_size} bytes)", "PASS")
            else:
                self.log(f"Sync artifact missing/invalid: {result}", "FAIL")
                self.issues.append("sync tool artifact missing or invalid")
            return success
        except Exception as e:
            self.results["tests"]["sync_tool_artifacts"] = {"status": "error", "error": str(e)}
            self.log(f"Sync artifact test failed: {e}", "FAIL")
            self.issues.append(f"sync artifact error: {e}")
            return False

    def test_batch_tools_execution(self) -> bool:
        """Submit a batch job, wait for a terminal status, verify output files."""
        self.log("Testing batch tools execution...")
        sample = self.project_root / "examples" / "data" / "sample_gene.fasta"
        if not sample.exists():
            self.results["tests"]["batch_tools"] = {"status": "skipped", "reason": "sample data missing"}
            return True
        try:
            from server import submit_batch_restriction_site_removal, get_job_status
            out_dir = Path(tempfile.mkdtemp(prefix="dnachisel_batch_"))
            job = submit_batch_restriction_site_removal(
                input_files=[str(sample)], output_dir=str(out_dir), job_name="integration_batch")
            job_id = job["job_id"]
            self.job_ids.append(job_id)
            deadline = time.time() + 180
            status_result = get_job_status(job_id)
            while status_result.get("status") in ("pending", "running") and time.time() < deadline:
                time.sleep(1)
                status_result = get_job_status(job_id)
            produced = sorted(p.name for p in out_dir.glob("*.fasta"))
            from server import get_job_result
            detail = get_job_result(job_id)
            # R11: the tool must report that a result is actually available
            reported = detail.get("output_files") or []
            success = (
                status_result.get("status") == "completed"
                and len(produced) >= 1
                and detail.get("result_available") is True
                and len(reported) >= 1
            )
            self.results["tests"]["batch_tools"] = {
                "status": "passed" if success else "failed",
                "job_id": job_id,
                "terminal_status": status_result.get("status"),
                "outputs": produced,
                "result_available": detail.get("result_available"),
                "reported_outputs": reported,
            }
            if success:
                self.log(f"Batch job {job_id} produced {len(produced)} file(s)", "PASS")
            else:
                self.log(f"Batch job did not complete (status={status_result.get('status')})", "FAIL")
                self.issues.append(f"batch tools failed (status={status_result.get('status')})")
            return success
        except Exception as e:
            self.results["tests"]["batch_tools"] = {"status": "error", "error": str(e)}
            self.log(f"Batch tools test failed: {e}", "FAIL")
            self.issues.append(f"batch tools error: {e}")
            return False

    def cleanup(self):
        """Clean up any test jobs."""
        self.log("Cleaning up test jobs...")
        for job_id in self.job_ids:
            try:
                from server import cancel_job
                cancel_job(job_id)
            except:
                pass  # Best effort cleanup

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all integration tests."""
        self.log("Starting MCP integration tests...")

        tests = [
            ("Server Startup", self.test_server_startup),
            ("Tool Imports", self.test_tool_imports),
            ("Job Manager", self.test_job_manager),
            ("Sample Data", self.test_sample_data_availability),
            ("Sync Tools", self.test_sync_tool_execution),
            ("Sync Artifact", self.test_sync_tool_artifacts),
            ("Payload JSON", self.test_tool_payloads_are_json_serializable),
            ("Batch Tools", self.test_batch_tools_execution),
            ("Presets", self.test_preset_retrieval),
            ("Job Workflow", self.test_job_submission_workflow),
            ("Error Handling", self.test_error_handling)
        ]

        passed = 0
        total = len(tests)

        for test_name, test_func in tests:
            self.log(f"Running: {test_name}")
            try:
                success = test_func()
                if success:
                    passed += 1
            except Exception as e:
                self.log(f"Test {test_name} crashed: {e}", "FAIL")
                self.issues.append(f"{test_name} test crashed: {e}")

        # Generate summary
        self.results["summary"] = {
            "total_tests": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": f"{passed/total*100:.1f}%" if total > 0 else "N/A",
            "issues_found": len(self.issues),
            "ready_for_production": passed == total and len(self.issues) == 0
        }

        self.log(f"Tests completed: {passed}/{total} passed")
        if self.issues:
            self.log(f"Issues found: {len(self.issues)}")
            for issue in self.issues:
                self.log(f"  - {issue}", "ISSUE")

        # Cleanup
        self.cleanup()

        return self.results

def main():
    """Main test runner entry point."""
    runner = MCPTestRunner("src/server.py")
    results = runner.run_all_tests()

    # Save results
    # Write under test_results/ (gitignored) so running the tests never dirties
    # the tracked reports/ directory.
    report_path = Path("test_results/step7_integration_tests.json")
    report_path.parent.mkdir(exist_ok=True)

    with open(report_path, 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\n📊 Test report saved to: {report_path}")

    # Print summary
    summary = results["summary"]
    print(f"\n✅ Summary:")
    print(f"   Total Tests: {summary['total_tests']}")
    print(f"   Passed: {summary['passed']}")
    print(f"   Failed: {summary['failed']}")
    print(f"   Pass Rate: {summary['pass_rate']}")
    print(f"   Issues: {summary['issues_found']}")
    print(f"   Production Ready: {summary['ready_for_production']}")

    # Exit code based on results
    return 0 if summary['ready_for_production'] else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)