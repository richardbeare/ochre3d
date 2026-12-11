import subprocess
import sys
from pathlib import Path

import ochre3d


def test_package_exposes_version():
    assert ochre3d.__version__ == "0.1.0"


def test_ochre3d_slicer_command_is_installed():
    script = Path(sys.executable).parent / "ochre3d-slicer"

    result = subprocess.run([str(script), "--help"], capture_output=True, text=True)

    assert result.returncode == 0
    assert result.stdout.startswith("usage: ochre3d-slicer")
