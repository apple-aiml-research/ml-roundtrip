#
# For licensing see accompanying LICENSE file.
# Copyright (C) 2026 Apple Inc. All Rights Reserved.
#

"""One command to check your environment:  python reference/selftest.py
Runs the oracle/guard tests, regenerates both datasets and compares them to data/, and
smoke-tests the Rasch fit.  Needs sympy, numpy, scipy, scikit-learn."""
import runpy
import sys
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, str(here))
for name in ("oracle", "generate", "rasch"):
    sys.argv = [name + ".py"] + (["--check"] if name == "generate" else [])
    runpy.run_path(str(here / f"{name}.py"), run_name="__main__")
