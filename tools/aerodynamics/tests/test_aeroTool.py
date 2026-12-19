import subprocess
import sys
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent.parent


def test_aerodynamics_tool_writes_output(tmp_path):
    """Run the tool like RCE does and check that it writes a CPACS file."""
    test_input = TOOL_DIR / "tests" / "testData" / "test_input.xml"
    test_output = tmp_path / "cpacs_out.xml"

    subprocess.run(
        [sys.executable, str(TOOL_DIR / "main.py"),
         f"--cpacs_input={test_input}", f"--cpacs_output={test_output}"],
        cwd=tmp_path,
        check=True,
    )
    assert test_output.is_file()
