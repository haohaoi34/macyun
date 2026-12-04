"""Version of the terms supplied with the public site build."""
from functools import cache
import json
from pathlib import Path


@cache
def terms_version():
    path = Path(__file__).resolve().parents[2] / 'tools' / 'site.config.json'
    return json.loads(path.read_text(encoding='utf-8'))['business'].get('effective_date') or 'initial'
