"""Block new diagnostic occurrences while existing findings are being fixed."""

from collections import Counter
from pathlib import Path
import re
import subprocess
import sys


def _relative_path(path, root):
    root = Path(root).resolve()
    path = Path(path)
    if not path.is_absolute():
        path = root / path
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def findings(root, tool):
    args = {
        "black": ["--check", "--diff", "--workers", "2"],
        "flake8": ["--max-line-length=100"],
        "mypy": ["--python-version", "3.12", "--no-incremental", "--no-color-output"],
    }
    result = subprocess.run(
        [sys.executable, "-m", tool, *args[tool], "src", "tests"],
        cwd=root, capture_output=True, text=True,
    )
    issues = Counter()
    path = None
    for line in result.stdout.splitlines():
        line = line.lstrip("\ufeff")
        if tool == "black":
            if line.startswith("--- "):
                path = _relative_path(line[4:].split("\t")[0], root)
            elif path and line.startswith(("+", "-")) and not line.startswith("+++ "):
                issues[(path, line)] += 1
        elif match := re.match(r"(.+?\.py):\d+:(?:\d+:)? (.*)", line):
            if tool == "flake8" or match[2].startswith("error:"):
                issues[(_relative_path(match[1], root), match[2])] += 1
    if result.returncode not in (0, 1) or (result.returncode and not issues):
        raise RuntimeError(result.stderr + result.stdout)
    return issues


if __name__ == "__main__":
    reference = Path(sys.argv[1]).resolve()
    failed = False
    for name in ("black", "flake8", "mypy"):
        before = findings(reference, name)
        after = findings(Path.cwd(), name)
        new = after - before
        print(name, "existing", sum(before.values()), "new", sum(new.values()))
        for file, message in new:
            print(file, message)
        failed |= bool(new)
    sys.exit(int(failed))
