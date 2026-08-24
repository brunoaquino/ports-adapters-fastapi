from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "src" / "enrollment"
INNER = (ROOT / "domain", ROOT / "application")
FORBIDDEN_ROOTS = frozenset(
    {
        "fastapi",
        "starlette",
        "uvicorn",
        "sqlalchemy",
        "pydantic",
    }
)


def _imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_domain_and_application_have_no_framework_imports() -> None:
    leaked: list[str] = []
    for folder in INNER:
        for path in folder.rglob("*.py"):
            found = _imported_roots(path) & FORBIDDEN_ROOTS
            if found:
                leaked.append(f"{path.relative_to(ROOT)}: {sorted(found)}")
    assert leaked == []


def test_domain_does_not_import_adapters() -> None:
    leaked: list[str] = []
    for path in (ROOT / "domain").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            module = None
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
            elif isinstance(node, ast.Import):
                module = node.names[0].name
            if module and ("adapter" in module or "composition" in module):
                leaked.append(str(path.relative_to(ROOT)))
    assert leaked == []
