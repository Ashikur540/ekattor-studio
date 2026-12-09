"""
template_store.py — reads the style recipes (templates).

A template is a small .json file in the "templates" folder.
It says: which shots to make, which prompt each shot uses,
and which text to show on each shot.

To add a new style: copy one .json file, change it, restart the server.
No Python change is needed.
"""
import json

from app.config import TEMPLATES_DIR


class TemplateStore:
    def __init__(self):
        # id -> template dict. Example: "gold_sparkle" -> {...}
        self.templates = {}
        self.load_all()

    def load_all(self):
        """Read every .json file in the templates folder."""
        for path in sorted(TEMPLATES_DIR.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            self.templates[data["id"]] = data

    def list(self):
        """All templates, as a list."""
        return list(self.templates.values())

    def get(self, template_id):
        """One template. Returns None if the id does not exist."""
        return self.templates.get(template_id)
