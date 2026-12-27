import sys
from pathlib import Path

import yaml

from recipes.app import create_app
from recipes.config import Settings

spec = create_app(Settings(database_url="postgresql://localhost/unused")).openapi()
path = Path("docs/api/openapi.yaml")
if "--check" in sys.argv:
    if yaml.safe_load(path.read_text()) != spec:
        raise SystemExit("OpenAPI differs from application")
else:
    path.write_text(yaml.safe_dump(spec, allow_unicode=True, sort_keys=False))
