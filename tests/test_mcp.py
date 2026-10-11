#!/usr/bin/env python3
"""
Test script for MCP server functionality.
"""

import os
import sys
import tempfile
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

def check_imports():
    """Test that all modules can be imported correctly."""
    print("Testing imports...")

    try:
        # imported on purpose: smoke-tests that the module resolves
        from jobs.manager import job_manager, JobStatus  # noqa: F401
        print("✅ Job manager imports successfully")

        # imported on purpose: smoke-tests that the module resolves
        import server  # noqa: F401
        print("✅ Server imports successfully")

        # Test that scripts can be imported
        scripts_dir = Path(__file__).parent.parent / "scripts"
        sys.path.insert(0, str(scripts_dir))

        from restriction_site_removal import run_restriction_site_removal  # noqa: F401
        print("✅ Restriction site removal script imports successfully")

        from gc_content_optimization import run_gc_content_optimization  # noqa: F401
        print("✅ GC content optimization script imports successfully")

        from codon_optimization import run_codon_optimization  # noqa: F401
        print("✅ Codon optimization script imports successfully")

        print("All imports successful! ✅")
        return True

    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def check_sync_tool():
    """Test a synchronous tool with a simple sequence."""
    print("\nTesting synchronous tool...")

    try:
        from restriction_site_removal import run_restriction_site_removal

        # Create a simple test sequence with a BsaI site
        test_sequence = "ATGAAGACCGGTCTCAATGGCTAGCTGAATTCAAGCTTGGATCCTAG"

        # Create temporary input file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.fasta', delete=False) as f:
            f.write(f">test_sequence\n{test_sequence}\n")
            input_file = f.name

        try:
            result = run_restriction_site_removal(
                input_file=input_file,
                enzyme_names=["BsaI"]
            )

            if result and "result" in result:
                print("✅ Restriction site removal completed successfully")
                print(f"   Original length: {len(test_sequence)}")
                print(f"   Optimized length: {len(result['result'])}")
                print(f"   Nucleotide changes: {result.get('statistics', {}).get('nucleotide_changes', 'N/A')}")
                return True
            else:
                print(f"❌ Unexpected result format: {result}")
                return False

        finally:
            os.unlink(input_file)

    except Exception as e:
        print(f"❌ Sync tool test failed: {e}")
        return False

def check_job_manager():
    """Test the job manager functionality."""
    print("\nTesting job manager...")

    try:
        from jobs.manager import job_manager

        # Test job listing (should be empty initially)
        jobs = job_manager.list_jobs()
        if jobs["status"] == "success":
            print(f"✅ Job listing works (found {len(jobs['jobs'])} jobs)")
        else:
            print(f"❌ Job listing failed: {jobs}")
            return False

        # Test invalid job status check
        status = job_manager.get_job_status("invalid_id")
        if status["status"] == "error":
            print("✅ Invalid job ID handling works")
        else:
            print(f"❌ Invalid job ID should return error, got: {status}")
            return False

        print("Job manager tests passed! ✅")
        return True

    except Exception as e:
        print(f"❌ Job manager test failed: {e}")
        return False

def check_validation():
    """Test sequence validation utility."""
    print("\nTesting sequence validation...")

    try:
        # Import from the lib module within scripts
        sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "lib"))
        from utils import validate_dna_sequence

        # Test valid sequence
        valid_seq = "ATGCGATGC"
        valid_result = validate_dna_sequence(valid_seq)
        if valid_result.get("is_valid", False):
            print("✅ Valid DNA sequence passes validation")
        else:
            print(f"❌ Valid DNA sequence failed validation: {valid_result}")
            return False

        # Test invalid sequence
        invalid_seq = "ATGCXYZ"
        invalid_result = validate_dna_sequence(invalid_seq)
        if not invalid_result.get("is_valid", True):
            print("✅ Invalid DNA sequence fails validation correctly")
        else:
            print(f"❌ Invalid DNA sequence passed validation: {invalid_result}")
            return False

        print("Validation tests passed! ✅")
        return True

    except Exception as e:
        print(f"❌ Validation test failed: {e}")
        return False

# --- pytest entry points -------------------------------------------------------
# The check_* helpers return bools so the standalone runner can count them.
# pytest ignores return values, so wrap each one in an assert to make a failing
# check actually fail the test suite.

def test_imports():
    assert check_imports()

def test_sync_tool():
    assert check_sync_tool()

def test_job_manager():
    assert check_job_manager()

def test_validation():
    assert check_validation()


def main():
    """Run all tests."""
    print("🧪 Testing DnaChisel MCP Server\n" + "="*50)

    tests = [
        check_imports,
        check_sync_tool,
        check_job_manager,
        check_validation
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1
        print()

    print("="*50)
    print(f"Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! MCP server is ready.")
        return 0
    else:
        print(f"❌ {total - passed} tests failed. Check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())