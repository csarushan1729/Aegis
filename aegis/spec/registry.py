"""Spec Registry – versioned, causal store of living specifications."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from aegis.core.models import Spec, SpecStatus


class SpecRegistry:
    """File-based registry (easily swapped for DB later)."""

    def __init__(self, root: Path | str = ".aegis/specs"):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path_for(self, name: str, version: int | None = None) -> Path:
        if version is None:
            # latest
            candidates = sorted(self.root.glob(f"{name}.v*.json"), reverse=True)
            if not candidates:
                raise FileNotFoundError(f"No versions of spec '{name}' found")
            return candidates[0]
        return self.root / f"{name}.v{version}.json"

    def save(self, spec: Spec) -> Path:
        path = self.root / f"{spec.name}.v{spec.version}.json"
        path.write_text(spec.model_dump_json(indent=2))
        # also write a "latest" pointer for convenience
        latest = self.root / f"{spec.name}.latest.json"
        latest.write_text(json.dumps({"version": spec.version, "path": str(path)}))
        return path

    def load(self, name: str, version: int | None = None) -> Spec:
        path = self._path_for(name, version)
        data = json.loads(path.read_text())
        return Spec.model_validate(data)

    def list_specs(self, status: SpecStatus | None = SpecStatus.ACTIVE) -> list[Spec]:
        specs: list[Spec] = []
        seen: set[str] = set()
        for path in sorted(self.root.glob("*.v*.json"), reverse=True):
            name = path.name.split(".v")[0]
            if name in seen:
                continue
            seen.add(name)
            try:
                spec = Spec.model_validate_json(path.read_text())
                if status is None or spec.status == status:
                    specs.append(spec)
            except Exception:
                continue
        return specs

    def find_for_targets(self, changed_files: list[str]) -> list[Spec]:
        """Return specs whose targets intersect the changed files."""
        relevant: list[Spec] = []
        for spec in self.list_specs():
            if not spec.targets:
                # global specs always apply
                relevant.append(spec)
                continue
            for target in spec.targets:
                if any(target in f or f.endswith(target) for f in changed_files):
                    relevant.append(spec)
                    break
        return relevant

    def iter_all_versions(self, name: str) -> Iterator[Spec]:
        for path in sorted(self.root.glob(f"{name}.v*.json")):
            yield Spec.model_validate_json(path.read_text())
