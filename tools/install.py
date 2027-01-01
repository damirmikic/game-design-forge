#!/usr/bin/env python3
"""Copy a kit of skills into a game project, without the plugin system.

  python3 tools/install.py jam-48h path/to/game
  python3 tools/install.py full path/to/game --force     overwrite existing copies

The coherence engine and iteration tracker are always included: the others rely on them.
"""
import argparse, json, pathlib, shutil, sys

SKILLS = pathlib.Path(__file__).resolve().parent.parent / "skills"


def main(argv=None):
    suite = json.loads((SKILLS / "design-coherence-engine/references/suite.json").read_text(encoding="utf-8"))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kit", choices=list(suite["kits"])); p.add_argument("project"); p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    project = pathlib.Path(a.project)
    if not project.is_dir():
        sys.exit(f"No such folder: {project}")
    names = list(dict.fromkeys(["design-coherence-engine", "design-iteration-tracker", *suite["kits"][a.kit]["skills"]]))
    dest = project / ".claude" / "skills"
    clash = [n for n in names if (dest / n).exists()]
    if clash and not a.force:
        sys.exit("Already installed: " + ", ".join(clash) + "\nNothing was changed. Use --force to replace them.")
    for n in names:
        shutil.copytree(SKILLS / n, dest / n, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    print(f"Installed {len(names)} skills into {dest}")


if __name__ == "__main__":
    main()
