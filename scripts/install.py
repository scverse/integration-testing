"""Install the scverse package checked out in the current directory, with its test dependencies.

Inputs (environment variables):
- ``PACKAGE``: the package's name, as in ``packages.json``
- ``EXTRAS``: JSON list of extras to install (or ``null``)
- ``IS_PRE``: ``true`` to test against pre-releases and the scverse packages' ``main`` branches
"""

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).parent.parent

# always installed from their main branch
DATASTRUCTURES = ("anndata", "mudata", "spatialdata")
# overrides when testing pre-releases
OVERRIDES_PRE = ("pandas>=3",)

package = os.environ["PACKAGE"]
extras_matrix: tuple[str, ...] = tuple(
    json.loads(os.environ.get("EXTRAS") or "null") or ()
)
is_pre = os.environ.get("IS_PRE") == "true"

pyproject = tomllib.loads(Path("pyproject.toml").read_text())
has_test_group = "test" in pyproject.get("dependency-groups", {})
extras = extras_matrix if has_test_group else ("test", *extras_matrix)

from_git = (
    *DATASTRUCTURES,
    *(p["name"] for p in json.loads((ROOT / "packages.json").read_text()) if is_pre),
)
# the package under test comes from its checkout, so don't constrain it
constraints = tuple(
    f"{name} @ git+https://github.com/scverse/{name}@main"
    for name in dict.fromkeys(from_git)
    if name != package
)

with TemporaryDirectory() as tmp:
    constraints_file = Path(tmp, "constraints.txt")
    overrides_file = Path(tmp, "overrides.txt")
    constraints_file.write_text("\n".join(constraints) + "\n")
    overrides_file.write_text("\n".join(OVERRIDES_PRE) + "\n")
    cmd = (
        *("uv", "pip", "install", "--compile", "--system", "-v"),
        f".[{','.join(extras)}]" if extras else ".",
        *("-c", ROOT / "constraints.txt", "-c", constraints_file),
        *(("--group", "test") if has_test_group else ()),
        *(("--prerelease", "allow", "--override", overrides_file) if is_pre else ()),
    )
    print(*cmd, flush=True)
    sys.exit(subprocess.run(cmd, check=False).returncode)
