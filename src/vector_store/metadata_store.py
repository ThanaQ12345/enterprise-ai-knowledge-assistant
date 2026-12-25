"""Persistent vector metadata."""

import json
from pathlib import Path
from typing import Any


class MetadataStore:
    def __init__(self, path: Path):
        self.path = path

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"model": "", "dimension": 0, "records": []}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError("FAISS metadata is corrupt") from exc
        if not isinstance(data, dict) or not isinstance(data.get("records"), list):
            raise RuntimeError("FAISS metadata has an invalid format")
        return data

    def save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temporary.replace(self.path)

