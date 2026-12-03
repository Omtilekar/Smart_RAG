"""Check the snapshot in an isolated directory using the existing environment."""

import argparse
import csv
import difflib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig


ROOT = Path(__file__).resolve().parents[2]
MARKERS = "not local_data and not gpu and not model and not generation_api and not ollama"


def frozen_names() -> list[str]:
    names = []
    for root_name, depth in (("artifacts", 2), ("data", 1)):
        def visit(directory: Path, relative: str, remaining: int) -> None:
            with os.scandir(directory) as entries:
                for entry in entries:
                    name = f"{relative}/{entry.name}"
                    names.append(name)
                    if remaining > 1 and name != "artifacts/eval" and entry.is_dir(follow_symlinks=False):
                        visit(Path(entry.path), name, remaining - 1)
        visit(ROOT / root_name, root_name, depth)
    return sorted(names)


def guarded_suite(command: list[str], cwd: Path, env: dict[str, str]) -> int:
    before = frozen_names()
    try:
        result = subprocess.run(command, cwd=cwd, env=env).returncode
    finally:
        after = frozen_names()
        if before != after:
            print("frozen listing changed:", flush=True)
            print("\n".join(difflib.unified_diff(before, after, fromfile="before", tofile="after", lineterm="")), flush=True)
            raise RuntimeError("frozen listing changed; stop without cleanup")
        print("frozen listing identical", flush=True)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()
    dest = args.dest.resolve()
    if dest == ROOT or ROOT in dest.parents or dest in ROOT.parents:
        raise ValueError("destination must be outside the repository")
    if os.path.lexists(dest):
        raise ValueError("destination must not exist")
    dest.mkdir(parents=True)

    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode("utf-8").split("\0")
    paths = {p for p in tracked if p and (ROOT / p).is_file()}
    with args.manifest.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            if row["class"] == "COMMIT" and row["git_status"] == "??":
                paths.add(row["path"])
    for name in paths:
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("unsafe manifest path")
        base = path.name.lower()
        if (base.startswith(".env") and base != ".env.example") or base.startswith(("credentials", "secrets")) or name == ".claude/settings.local.json":
            raise ValueError("forbidden file in snapshot")
        if path.parts[0] in ("data", "artifacts"):
            continue
        target = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, target)

    for directory in ("data", "artifacts"):
        target = ROOT / directory
        print(f"junction {dest / directory} -> {target}", flush=True)
        subprocess.run(["cmd", "/c", "mklink", "/J", str(dest / directory), str(target)], check=True)

    for directory in {sysconfig.get_path("purelib"), sysconfig.get_path("platlib")}:
        for pth in Path(directory).glob("*.pth"):
            if str(ROOT).casefold() in pth.read_text(encoding="utf-8", errors="replace").casefold():
                raise RuntimeError(f"repository reference in {pth}")
    probe = "import pathlib,sys; root=pathlib.Path(sys.argv[1]).resolve(); dest=pathlib.Path(sys.argv[2]).resolve(); paths=[pathlib.Path(p).resolve() for p in sys.path if p]; assert root not in paths, 'real repository on sys.path'; sys.path.insert(0,str(dest)); import src; p=pathlib.Path(src.__file__).resolve(); print('src.__file__ =',p,flush=True); assert dest in p.parents, 'src imported outside copy'"
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    subprocess.run([sys.executable, "-c", probe, str(ROOT), str(dest)], cwd=dest, env=env, check=True)
    return guarded_suite([sys.executable, "-m", "pytest", "-m", MARKERS, "-q", "-p", "no:cacheprovider"], dest, env)


if __name__ == "__main__":
    sys.exit(main())
