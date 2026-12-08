"""The layers of the modules keep to themselves — checked on the imports of their files.

- The domain of a module is plain Python: no framework, no file or network, nothing of an adapter.
- Its use cases use its domain only.
- A module uses another only through its domain, and needs nothing of the entry points.
- Only the wiring chooses adapters.
- shared/ is what every part may use: it needs nothing of the rest of the app.

core/, cli/ and web/ are the code not moved into modules yet: that list only shrinks.
"""
import ast
from pathlib import Path

import pytest

PACKAGE = "wildintel_zooniverse"
SRC = Path(__file__).resolve().parents[2] / "src" / PACKAGE
FRAMEWORKS = ("dishka", "dynaconf", "fastapi", "httpx", "panoptes_client", "pydantic", "rich", "starlette", "tenacity",
              "trapper_client", "typer", "uvicorn")
LEGACY = {"core", "cli", "web"}


def _imports(path: Path) -> set[str]:
    """What a file imports, by absolute name (the package uses no relative imports)."""
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert not node.level, f"{path} has a relative import"
            names.add(node.module or "")
            names |= {f"{node.module}.{a.name}" for a in node.names}
    return names


def _files(pattern: str) -> list[Path]:
    return sorted(SRC.glob(pattern))


def _name(path: Path) -> str:
    return str(path.relative_to(SRC))


def _of_the_app(name: str, *folders: str) -> bool:
    return name.startswith(tuple(f"{PACKAGE}.{f}." for f in folders)) or name in {f"{PACKAGE}.{f}" for f in folders}


@pytest.mark.parametrize("path", _files("modules/*/domain/**/*.py") + _files("modules/*/application/**/*.py"), ids=_name)
def test_the_domain_and_the_use_cases_are_plain_python(path: Path):
    wrong = {i for i in _imports(path)
             if i.split(".")[0] in FRAMEWORKS or ".infrastructure" in i or _of_the_app(i, *LEGACY, "entrypoints")}
    if "domain" in path.parts:
        wrong |= {i for i in _imports(path) if ".application" in i}
    assert not wrong, f"{_name(path)} imports {sorted(wrong)}"


@pytest.mark.parametrize("path", _files("modules/**/*.py"), ids=_name)
def test_a_module_needs_nothing_outside_the_modules(path: Path):
    wrong = {i for i in _imports(path) if _of_the_app(i, *LEGACY, "entrypoints")}
    assert not wrong, f"{_name(path)} imports {sorted(wrong)}"


@pytest.mark.parametrize("path", _files("modules/*/**/*.py"), ids=_name)
def test_a_module_uses_another_only_through_its_domain(path: Path):
    own = path.relative_to(SRC / "modules").parts[0]
    others = [i.split(".") for i in _imports(path) if i.startswith(f"{PACKAGE}.modules.")]
    wrong = [".".join(p) for p in others if p[2] != own and p[3:4] != ["domain"]]
    assert not wrong, f"{_name(path)} imports {wrong}"


@pytest.mark.parametrize("path", [p for p in sorted(SRC.rglob("*.py"))
                                  if p.relative_to(SRC).parts[0] != "modules" and "wiring" not in p.parts], ids=_name)
def test_only_the_wiring_chooses_adapters(path: Path):
    wrong = {i for i in _imports(path)
             if i.startswith(f"{PACKAGE}.modules.") and (".infrastructure" in i or ".application" in i)}
    assert not wrong, f"{_name(path)} imports {sorted(wrong)}"


@pytest.mark.parametrize("module", [p for p in _files("modules/*") if p.is_dir() and p.name != "__pycache__"], ids=_name)
def test_a_module_has_its_layers_and_its_readme_says_its_contract(module: Path):
    assert all((module / layer).is_dir() for layer in ("domain", "application", "infrastructure"))
    readme = (module / "README.md").read_text(encoding="utf-8")
    ports = ast.parse((module / "domain" / "ports.py").read_text(encoding="utf-8"))
    operations = [f.name for c in ports.body if isinstance(c, ast.ClassDef) and c.name.endswith("Service")
                  for f in c.body if isinstance(f, ast.FunctionDef)]
    assert operations and not [o for o in operations if f"`{o}`" not in readme]


@pytest.mark.parametrize("path", _files("shared/**/*.py"), ids=_name)
def test_the_shared_code_needs_nothing_of_the_rest_of_the_app(path: Path):
    wrong = {i for i in _imports(path) if _of_the_app(i, *LEGACY, "entrypoints", "modules")}
    assert not wrong, f"{_name(path)} imports {sorted(wrong)}"


def test_no_folder_but_those_of_the_architecture_and_the_ones_still_to_move():
    assert {p.name for p in SRC.iterdir() if p.is_dir() and p.name != "__pycache__"} == {"entrypoints", "modules", "shared", *LEGACY}
