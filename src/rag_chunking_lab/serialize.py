"""Sérialisation JSON/JSONL déterministe et écriture atomique."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel


def dumps(value: Any) -> str:
    """Sérialisation JSON déterministe (clés triées, pas d'ASCII escaping)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def model_to_jsonable(model: BaseModel) -> Any:
    """Convertit un modèle Pydantic en structure JSON (enums/frozenset inclus)."""
    return model.model_dump(mode="json")


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, path)


def write_json(path: Path, value: Any) -> None:
    """Écrit un fichier JSON de façon atomique."""
    _atomic_write(path, dumps(value) + "\n")


def write_jsonl(path: Path, items: list[Any]) -> None:
    """Écrit un fichier JSONL (un objet JSON par ligne) de façon atomique."""
    _atomic_write(path, "".join(dumps(item) + "\n" for item in items))
