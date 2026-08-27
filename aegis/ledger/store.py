"""Simple file-based provenance ledger."""

from __future__ import annotations

import json
from pathlib import Path

from aegis.core.models import ProvenanceRecord


class Ledger:
    def __init__(self, root: Path | str = ".aegis/ledger"):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "index.jsonl"

    def append(self, record: ProvenanceRecord) -> Path:
        path = self.root / f"{record.id}.json"
        path.write_text(record.model_dump_json(indent=2))
        with self.index_path.open("a") as f:
            f.write(json.dumps({"id": record.id, "change_id": record.change_id, "ts": record.created_at.isoformat()}) + "\n")
        return path

    def latest(self, n: int = 20) -> list[ProvenanceRecord]:
        if not self.index_path.exists():
            return []
        lines = self.index_path.read_text().strip().splitlines()[-n:]
        records = []
        for line in reversed(lines):
            meta = json.loads(line)
            p = self.root / f"{meta['id']}.json"
            if p.exists():
                records.append(ProvenanceRecord.model_validate_json(p.read_text()))
        return records
