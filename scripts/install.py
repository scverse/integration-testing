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
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).parent.parent

package = os.environ["PACKAGE"]
extras: list[str] = json.loads(os.environ.get("EXTRAS") or "null") or []
is_pre = os.environ.get("IS_PRE") == "true"

pyproject = tomllib.loads(Path("pyproject.toml").read_text())
has_test_group = "test" in pyproject.get("dependency-groups", {})
if not has_test_group:
    extras = ["test", *extras]

# the package under test comes from its checkout, so don't constrain it
constraints = [
    line
    for line in (ROOT / "constraints-scverse.txt").read_text().splitlines()
    if not line.startswith(f"{package} ")
]
if is_pre:
    constraints += [
        f"{name} @ git+https://github.com/scverse/{name}@main"
        for p in json.loads((ROOT / "packages.json").read_text())
        if (name := p["name"]) != package
    ]

with NamedTemporaryFile("w", suffix=".txt") as constraints_file:
    constraints_file.write("\n".join(dict.fromkeys(constraints)) + "\n")
    constraints_file.flush()
    cmd = [
        *("uv", "pip", "install", "--compile", "--system", "-v"),
        f".[{','.join(extras)}]" if extras else ".",
        *("-c", ROOT / "constraints.txt", "-c", constraints_file.name),
        *(("--group", "test") if has_test_group else ()),
        *(("--prerelease", "allow", "--override", ROOT / "overrides-pre.txt") if is_pre else ()),
    ]
    print(*cmd, flush=True)
    sys.exit(subprocess.run(cmd, check=False).returncode)
