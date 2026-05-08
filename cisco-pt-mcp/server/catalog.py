from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Catalogs:
    devices: dict[str, Any]
    ports: dict[str, Any]
    cables: dict[str, Any]
    modules: dict[str, Any]
    templates: dict[str, Any]


def load_catalog_file(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_catalogs(base_dir: Path) -> Catalogs:
    catalogs_dir = base_dir / "catalogs"
    return Catalogs(
        devices=load_catalog_file(catalogs_dir / "devices.json"),
        ports=load_catalog_file(catalogs_dir / "ports.json"),
        cables=load_catalog_file(catalogs_dir / "cables.json"),
        modules=load_catalog_file(catalogs_dir / "modules.json"),
        templates=load_catalog_file(catalogs_dir / "templates.json"),
    )
