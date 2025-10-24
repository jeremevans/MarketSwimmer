import subprocess
import sys
import shutil


def test_marketswimmer_legacy_flag_version():
    """Run the CLI with a legacy short flag and ensure it exits successfully.

    This is a lightweight integration test that calls the module entrypoint via
    the same Python interpreter running the tests. It ensures our rewrite in
    `main()` handles legacy flags like `-v`.
    """
    python_exe = sys.executable
    cmd = [python_exe, "-m", "marketswimmer.cli", "-v"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 0, f"CLI failed: {result.stdout}\n{result.stderr}"
