"""Check Must requirements against tests actually collected by pytest."""

import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sections = re.split(r"^### (N?FR-\d+):", (root / "docs/requirements.md").read_text(), flags=re.M)
required = {
    code
    for code, text in zip(sections[1::2], sections[2::2], strict=True)
    if "Приоритет:** Must" in text
}
if not required:
    sys.exit("No Must requirements found")
rows = [
    [item.strip(" \x60") for item in line.split("|")]
    for line in (root / "docs/traceability.md").read_text().splitlines()
    if line.startswith("|")
]
collection = subprocess.check_output(
    [sys.executable, "-m", "pytest", "--collect-only", "-o", "addopts=", "-q"], cwd=root, text=True
)
tests = set(re.findall(r"::(test_\w+)", collection))
failures = []
for code in sorted(required):
    matches = [row for row in rows if len(row) > 7 and row[1] == code and row[3] == "Must"]
    if len(matches) != 1:
        failures.append(f"{code}: expected one Must row")
        continue
    check = matches[0][7]
    if code == "NFR-04":
        if "scripts/test.sh" not in check or not (root / "scripts/test.sh").is_file():
            failures.append(f"{code}: missing coverage suite")
    else:
        names = set(re.findall(r"\btest_\w+\b(?!\.py)", check))
        if not names or names - tests:
            failures.append(f"{code}: missing collected test {sorted(names - tests)}")
if failures:
    sys.exit("\n".join(failures))
print(f"{len(required)} Must requirements verified: {', '.join(sorted(required))}")
