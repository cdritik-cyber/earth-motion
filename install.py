"""Install the self-contained EarthMotion skill. No network calls or shell changes."""

import argparse
import os
import shutil
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "skills" / "earth-motion"


def destinations(target, project=None):
    if project is None:
        codex = Path.home() / ".agents" / "skills"
        claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "skills"
    else:
        codex, claude = project / ".agents" / "skills", project / ".claude" / "skills"
    folders = {"codex": codex, "claude": claude}
    return [path / "earth-motion" for key, path in folders.items() if target in (key, "both")]


def install(target, project=None, update=False):
    folders = destinations(target, project)
    for folder in folders:
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ValueError(f"Unexpected destination: {folder}")
        if folder.exists() and not update:
            raise ValueError(f"{folder} exists. Use --update to keep a backup and replace it.")
        if folder.resolve() == SOURCE or SOURCE in folder.resolve().parents:
            raise ValueError("Choose a project outside the skill source.")
    for folder in folders:
        folder.parent.mkdir(parents=True, exist_ok=True)
        backup = None
        with tempfile.TemporaryDirectory(dir=folder.parent) as td:
            stage = Path(td) / "new"
            shutil.copytree(
                SOURCE, stage, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
            )
            if folder.exists():
                # Keep backups outside skills/ so old instructions are never auto-discovered.
                backups = folder.parent.parent / "earth-motion-backups"
                backups.mkdir(exist_ok=True)
                backup = Path(tempfile.mkdtemp(dir=backups)) / "earth-motion"
                folder.rename(backup)
                print(f"Previous version: {backup}")
            try:
                stage.rename(folder)
            except OSError:
                if backup is not None:
                    backup.rename(folder)
                raise
        print(f"Installed: {folder}")
    print("Open a new agent session and ask EarthMotion to orbit the Taj Mahal.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["codex", "claude", "both"])
    parser.add_argument("--project", type=Path, help="Install for one project instead of your user")
    parser.add_argument("--update", action="store_true", help="Back up and replace existing skills")
    args = parser.parse_args()
    try:
        install(args.target, args.project, args.update)
    except (OSError, ValueError) as err:
        parser.exit(2, f"{err}\n")
