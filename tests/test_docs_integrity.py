"""Documentation-integrity regressions.

Complements tests/test_shared_lib.py (which checks the shared API advertised in
scripts/README.md): these guard the *rendered structure* and the *counts*
claimed in the shipped Markdown, so a later edit cannot silently reintroduce an
empty table (BUG-BW) or a tool-count that disagrees with the server (BUG-BX).
"""

import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

_SEPARATOR = re.compile(r"^\|[\s:|-]+\|$")


def _tracked_markdown():
    out = subprocess.run(
        ["git", "ls-files", "*.md"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    return [PROJECT_ROOT / f for f in out.stdout.split() if f]


def test_no_empty_markdown_tables():
    """A 'header + delimiter' pair must be followed by a table row.

    Otherwise the pair renders as an empty table (the BUG-BW shape in the
    README Performance Summary: header, delimiter, prose, then the real table).
    """
    offenders = []
    for path in _tracked_markdown():
        lines = path.read_text().splitlines()
        for i in range(len(lines) - 1):
            if lines[i].strip().startswith("|") and _SEPARATOR.match(lines[i + 1].strip()):
                j = i + 2
                while j < len(lines) and not lines[j].strip():
                    j += 1
                following = lines[j].strip() if j < len(lines) else ""
                if not following.startswith("|"):
                    offenders.append(f"{path.relative_to(PROJECT_ROOT)}:{i + 1}")
    assert offenders == [], f"empty Markdown table(s) at {offenders}"


def test_step_docs_tool_counts_match_server():
    """Every tool-count claim in the step docs must equal the real tool count.

    BUG-BX: STEP6_COMPLETION.md advertised 14 tools in two places but its
    Success Metrics line said 13.
    """
    import asyncio

    import server

    actual = len(asyncio.run(server.mcp.list_tools()))
    claims = {
        "STEP6_COMPLETION.md": (
            r"server with (\d+) tools",
            r"Main MCP server \((\d+) tools\)",
            r"\*\*(\d+)\*\* MCP tools implemented",
        ),
        "STEP7_COMPLETION.md": (
            r"All (\d+) tools are functional",
            r"(\d+) tools detected",
            r"Total Tools \| (\d+)",
            r"all (\d+) tools",
        ),
    }
    found_any = False
    for rel, patterns in claims.items():
        text = (PROJECT_ROOT / rel).read_text()
        for pattern in patterns:
            for n in re.findall(pattern, text):
                found_any = True
                assert int(n) == actual, f"{rel}: /{pattern}/ claims {n} tools, server has {actual}"
    assert found_any, "no tool-count claims were found to check"


def test_example_data_readme_matches_the_genbank_files():
    """BUG-CH: examples/data/README.md claimed the two GenBank files held the
    same upstream sequence; they are actually different files (4720 bp circular
    vs 10247 bp linear). Guard both the wording and the documented shapes."""
    from Bio import SeqIO

    readme = (PROJECT_ROOT / "examples" / "data" / "README.md").read_text().lower()
    assert "identical" not in readme, "the false 'identical sequence' claim came back"
    assert "re-export of the same" not in readme

    ex = SeqIO.read(PROJECT_ROOT / "examples" / "data" / "example_sequence.gbk", "genbank")
    rec = SeqIO.read(PROJECT_ROOT / "examples" / "data" / "record.gb", "genbank")
    assert (len(ex.seq), ex.annotations.get("topology")) == (4720, "circular")
    assert (len(rec.seq), rec.annotations.get("topology")) == (10247, "linear")
    assert str(ex.seq) != str(rec.seq)


def test_configs_readme_matches_the_config_files():
    """BUG-CJ: configs/README.md listed a phantom 'Global default configuration'
    priority layer, showed only 3 of the 5 comprehensive presets, and carried
    stale sizes. Guard those against the actual files."""
    import json

    configs_dir = PROJECT_ROOT / "configs"
    readme = (configs_dir / "README.md").read_text()

    # (a) no phantom global-default layer (default_config.json is not read)
    assert "Global default configuration" not in readme

    # (b) every comprehensive preset must be named in the README and exist
    cp = json.loads((configs_dir / "comprehensive_optimization_config.json").read_text())
    for name in ("bacterial_expression", "yeast_expression", "mammalian_expression",
                 "high_gc_optimization", "low_gc_optimization"):
        assert name in cp["presets"], f"{name} not in the config file"
        assert name in readme, f"{name} not documented in configs/README.md"

    # (c) documented sizes must not drift far from reality
    for fname, kb in (("restriction_site_removal_config.json", 0.7),
                      ("gc_content_optimization_config.json", 0.8),
                      ("codon_optimization_config.json", 1.3),
                      ("manufacturing_constraints_config.json", 1.9),
                      ("comprehensive_optimization_config.json", 2.0),
                      ("default_config.json", 1.4)):
        assert f"{kb}KB" in readme, f"{kb}KB not documented for {fname}"
        actual = (configs_dir / fname).stat().st_size / 1024
        assert abs(actual - kb) <= 0.2, f"{fname}: {actual:.2f}KB vs documented {kb}KB"


def test_readme_output_default_matches_scripts(tmp_path):
    """BUG-CM: README said --output defaults to an 'auto-generated' file, but
    the scripts write nothing when --output is omitted (that fallback lives in
    the MCP job manager, not in the scripts)."""
    readme = (PROJECT_ROOT / "README.md").read_text()
    assert "default: auto-generated" not in readme

    proc = subprocess.run(
        [sys.executable,
         str(PROJECT_ROOT / "scripts" / "restriction_site_removal.py"),
         "--input", str(PROJECT_ROOT / "examples" / "data" / "sample_gene.fasta")],
        capture_output=True, text=True, cwd=str(tmp_path), check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert list(tmp_path.iterdir()) == [], "a file was written without --output"
