"""Real MCP transport tests.

The other suites call the tools in-process, which cannot catch protocol-level
problems - e.g. a payload that fails FastMCP's output-schema/structured-content
check (that is how BUG-AN, numpy scalars in optimize_gc_content, slipped past
every in-process test). These tests start the server over stdio and talk to it
with the MCP client.
"""

import asyncio
import json
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE = PROJECT_ROOT / "examples" / "data" / "sample_gene.fasta"
HIGHGC = PROJECT_ROOT / "examples" / "data" / "high_gc_sequence.fasta"

PARAMS = StdioServerParameters(
    command=sys.executable,
    args=[str(PROJECT_ROOT / "src" / "server.py")],
    cwd=str(PROJECT_ROOT),
)


async def _call(session, name, args):
    result = await session.call_tool(name, args)
    text = result.content[0].text if result.content else "{}"
    return json.loads(text)


async def _with_session(fn):
    async with stdio_client(PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            return await fn(session)


def test_all_tools_are_exposed_over_stdio():
    async def run(session):
        return [t.name for t in (await session.list_tools()).tools]

    names = asyncio.run(_with_session(run))
    assert len(names) == 14, names
    for expected in ("get_job_status", "remove_restriction_sites", "optimize_gc_content",
                     "submit_batch_restriction_site_removal", "validate_dna_sequence"):
        assert expected in names


def test_sync_tool_payloads_survive_the_protocol():
    """BUG-AN regression: numpy scalars used to fail the structured-content check."""
    async def run(session):
        gc = await _call(session, "optimize_gc_content",
                         {"input_file": str(HIGHGC), "gc_min": 0.4, "gc_max": 0.6})
        bad = await _call(session, "validate_dna_sequence", {"sequence": "ATGCXYZ"})
        good = await _call(session, "validate_dna_sequence", {"sequence": "ATGCGTACGTAGCTAGCTAG"})
        # BUG-BU: a multi-line / space-separated sequence must validate like the
        # optimisation tools treat it (they strip whitespace).
        multiline = await _call(session, "validate_dna_sequence",
                                {"sequence": "ATGAAGACCGGTCTCAATGGC\nTAGCTGAATTCAAGCTTGGATCC"})
        spaced = await _call(session, "validate_dna_sequence", {"sequence": "ATGC GTAC GTAG"})
        return gc, bad, good, multiline, spaced

    gc, bad, good, multiline, spaced = asyncio.run(_with_session(run))
    assert gc["status"] == "success"
    assert isinstance(gc["statistics"]["final_gc"], (int, float))
    assert 0.4 <= gc["statistics"]["final_gc"] <= 0.6
    assert bad["status"] == "error"
    assert good["status"] == "success" and good["valid"] is True
    assert multiline["status"] == "success" and multiline["sequence_length"] == 44
    assert spaced["status"] == "success" and spaced["sequence_length"] == 12


def test_job_lifecycle_over_stdio():
    async def run(session):
        submitted = await _call(session, "submit_codon_optimization",
                                {"input_file": str(SAMPLE), "species": "e_coli",
                                 "job_name": "transport_test"})
        job_id = submitted["job_id"]
        deadline = time.time() + 300
        status = await _call(session, "get_job_status", {"job_id": job_id})
        while status.get("status") in ("pending", "running") and time.time() < deadline:
            await asyncio.sleep(1)
            status = await _call(session, "get_job_status", {"job_id": job_id})
        result = await _call(session, "get_job_result", {"job_id": job_id})
        return status, result

    status, result = asyncio.run(_with_session(run))
    assert status["status"] == "completed", status
    assert result["status"] == "success"
    assert result.get("result_available") is True
    assert result.get("output_file") and Path(result["output_file"]).exists()
    assert "sequence" in result
