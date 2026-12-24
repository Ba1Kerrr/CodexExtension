"""Generate the native Codex marketplace from the packages in plugins/."""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "plugins"
CATALOG = ROOT / ".agents" / "plugins" / "marketplace.json"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def entries():
    for package in sorted(PLUGINS.iterdir()):
        if not package.is_dir() or package.name.startswith("."):
            continue
        manifest = package / "plugin.json"
        if not manifest.is_file():
            manifest = package / ".codex-plugin" / "plugin.json"
        if not manifest.is_file():
            raise ValueError(f"{package.name}: missing plugin manifest")
        if not manifest.resolve().is_relative_to(PLUGINS):
            raise ValueError(f"{package.name}: manifest resolves outside plugins/")

        with manifest.open(encoding="utf-8-sig") as file:
            metadata = json.load(file)
        name = metadata.get("name")
        if name != package.name or not SLUG.fullmatch(name):
            raise ValueError(f"{manifest}: name must match the directory in kebab-case")
        if not all(isinstance(metadata.get(key), str) and metadata[key].strip()
                   for key in ("version", "description")):
            raise ValueError(f"{manifest}: version and description are required")

        presentation = metadata.get("extensions", {}).get("com.openai", {}).get(
            "interface", metadata.get("interface", {}))
        category = presentation.get("category", "Developer Tools")
        if not isinstance(category, str) or not category.strip():
            raise ValueError(f"{manifest}: invalid interface category")
        yield {
            "name": name,
            "source": {"source": "local", "path": f"./plugins/{name}"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": category,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Require a current manifest.")
    mode.add_argument("--validate", action="store_true", help="Validate packages without writing.")
    args = parser.parse_args()
    catalog = {"name": "codex-extension", "plugins": list(entries())}
    output = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    if args.validate:
        return
    if args.check:
        if not CATALOG.is_file() or CATALOG.read_text(encoding="utf-8") != output:
            raise SystemExit("Marketplace manifest is stale. Run python catalog/build.py.")
        return
    CATALOG.write_text(output, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
