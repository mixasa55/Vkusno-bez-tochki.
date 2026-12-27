"""Small deterministic mutation suite in an isolated copy. No working tree edits."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RULES = "src/recipes/domain/rules.py"
CASES = [
    (RULES, "if not is_known", "if is_known"),
    (RULES, "minutes > limit", "minutes >= limit"),
    (RULES, "minutes > limit", "minutes < limit"),
    (RULES, "kcal > limit", "kcal >= limit"),
    (RULES, "kcal > limit", "kcal < limit"),
    (RULES, "limit_kcal is not None", "limit_kcal is None"),
    ("src/recipes/domain/models.py", "kcal=kcal / servings", "kcal=kcal * servings"),
    ("src/recipes/domain/models.py", "amount_g <= 0", "amount_g < 0"),
    ("src/recipes/domain/models.py", "if not self.title.strip()", "if False"),
    ("src/recipes/services/policies.py", "max_cooking_time_min=45", "max_cooking_time_min=44"),
    ("src/recipes/domain/models.py", "positions != list", "positions == list"),
]
CHECKS = [
    ("src/recipes/app.py", "import structlog", "import sys\nimport structlog", "ruff check src"),
    ("src/recipes/app.py", "app = FastAPI(", "app =FastAPI(", "ruff format --check src"),
    ("src/recipes/app.py", "return app", "return 123", "mypy src"),
    (RULES, "from collections", "import fastapi\nfrom collections", "python scripts/boundary.py"),
    ("docs/api/openapi.yaml", "Recipes API", "Other", "python scripts/openapi.py --check"),
    ("src/recipes/api/middleware.py", "DENY", "ALLOW", "pytest -k test_errors"),
    ("src/recipes/api/recipes.py", "if not viewer:", "if False:", "pytest -k test_rights"),
    ("src/recipes/api/auth.py", "len(q) >= limit", "len(q) > limit", "pytest -k test_limit"),
    (
        "src/recipes/services/ownership.py",
        "owner != viewer",
        "owner == viewer",
        "pytest -k test_rights",
    ),
    ("src/recipes/api/recipes.py", "if saved:", "if False:", "pytest -k test_rights"),
]
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    for folder in ("src", "scripts", "tests", "docs"):
        shutil.copytree(folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy("pyproject.toml", root)
    env = {**os.environ, "PYTHONPATH": str(root / "src"), "PYTHONDONTWRITEBYTECODE": "1"}

    def run(command):
        return subprocess.run(command.split(), cwd=root, env=env, capture_output=True, text=True)

    suite = "pytest tests/unit -x --tb=no --randomly-seed=1"
    checks = "--checks" in sys.argv
    cases = CHECKS if checks else CASES
    for cmd in sorted({c[3] if checks else suite for c in cases}):
        clean = run(cmd)
        if clean.returncode:
            raise SystemExit(clean.stdout + clean.stderr)
    killed = 0
    for filename, old, new, *args in cases:
        target = root / filename
        original = target.read_text()
        assert old in original, old
        target.write_text(original.replace(old, new, 1))
        result = run(args[0] if args else suite)
        target.write_text(original)
        detected = result.returncode == 1
        killed += detected
        failure = next((x for x in result.stdout.splitlines() if x.startswith("FAILED")), "")
        print(filename, old, "=>", new, "detected" if detected else "survived", failure, flush=True)
    print(f"{killed}/{len(cases)} = {100 * killed / len(cases):.1f}%")
    if killed / len(cases) < (1 if checks else 0.7):
        raise SystemExit(1)
