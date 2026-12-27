import ast
from pathlib import Path

for path in Path("src/recipes").rglob("*.py"):
    for node in ast.walk(ast.parse(path.read_text())):
        if path.parent.name in {"domain", "services"}:
            modules = []
            if isinstance(node, ast.Import):
                modules = [n.name for n in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            if any(
                m.split(".")[0] in {"fastapi", "httpx", "asyncpg", "psycopg", "redis", "aio_pika"}
                or m.startswith(("recipes.adapters", "recipes.api"))
                for m in modules
            ):
                raise SystemExit(f"Layer dependency: {path}:{node.lineno}")
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr.startswith(("fetch", "execute"))
            and node.args
            and isinstance(node.args[0], (ast.JoinedStr, ast.BinOp))
        ):
            raise SystemExit(f"SQL interpolation: {path}:{node.lineno}")
