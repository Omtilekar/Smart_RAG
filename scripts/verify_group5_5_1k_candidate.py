"""Verify provisional, staged, or committed candidate content against an external digest."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

PARENT = "8cce38c45f5b70fa015a4a99106b5807a7408470"
CANDIDATE = "group5_5_1k_candidate_v1"
SCOPE = tuple(sorted((
    "scripts/verify_group5_5_1g_candidate.py", "scripts/verify_group5_5_1i_candidate.py",
    "scripts/verify_group5_5_1k_candidate.py", "src/api/query_contract.py", "src/guards/input.py",
    "tests/test_b7t_proposal_policy.py", "tests/test_b7u5_technical_audit.py", "tests/test_b7v_handoff.py",
    "tests/test_group5_5_1g_candidate.py", "tests/test_group5_5_1i_candidate.py", "tests/test_group5_5_1k_candidate.py",
    "reports/versioned_candidate/5_1f_repair.patch", "reports/versioned_candidate/group5_5_1g_candidate_v1.json",
    "reports/candidate_integrity_5_1i/candidate_specification.json", "reports/candidate_integrity_5_1i/candidate_manifest.json",
    "reports/candidate_integrity_5_1i/candidate-package/candidate_files.patch",
    "reports/candidate_integrity_5_1i/candidate-package/candidate_specification.json",
    "reports/candidate_integrity_5_1i/candidate-package/candidate_manifest.json",
)))
CONFIGS = tuple(sorted((
    "configs/eval_tags.yaml", "configs/group3_company_aliases.json", "configs/group3_dense_coverage_inventory_v1.json",
    "configs/group3_entity_catalogue_v1.json", "configs/phase_4_4_full_corpus_vector_index.json",
)))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def safe_file(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("unsafe path")
    part = PurePosixPath(name)
    if part.is_absolute() or str(part) != name or any(x in (".", "..") for x in part.parts):
        raise ValueError("unsafe path")
    path = root
    for item in part.parts:
        path /= item
        if path.is_symlink():
            raise ValueError("symlink path")
    if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("missing or escaped file")
    return path


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL)


def verify(root: Path, spec_path: Path, expected_digest: str, mode: str, package_path: Path,
           expected_commit: str | None = None) -> list[str]:
    """The caller must authenticate the spec, verifier, and optional commit independently."""
    errors: list[str] = []
    if mode not in ("provisional", "staged", "committed") or not re.fullmatch(r"[0-9a-f]{64}", expected_digest or ""):
        return ["invalid mode or missing external specification digest"]
    try:
        raw = spec_path.read_bytes()
        spec = json.loads(raw)
        if raw != canonical(spec) or sha(raw) != expected_digest:
            errors.append("specification is noncanonical or does not match supplied digest")
        if spec.get("candidate_id") != CANDIDATE or spec.get("parent_checkpoint_sha") != PARENT:
            errors.append("candidate identity or parent changed")
        if sha(package_path.read_bytes()) != spec["reconstruction_package"]["sha256"]:
            errors.append("reconstruction package changed")
        head = git(root, "rev-parse", "HEAD").decode().strip()
        if mode in ("provisional", "staged") and head != PARENT:
            errors.append("HEAD is not the approved parent")
        if mode == "committed":
            parents = git(root, "show", "-s", "--format=%P", "HEAD").decode().split()
            if parents != [PARENT]:
                errors.append("committed parent mismatch")
            if expected_commit and head != expected_commit:
                errors.append("committed identity mismatch")
            changed = git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames", "-z", "HEAD^", "HEAD").decode().split("\0")
            if sorted(x for x in changed if x) != list(SCOPE):
                errors.append("committed changed-file set mismatch")
        else:
            staged = git(root, "diff", "--cached", "--name-only", "--no-renames", "-z").decode().split("\0")
            staged = sorted(x for x in staged if x)
            if (mode == "provisional" and staged) or (mode == "staged" and staged != list(SCOPE)):
                errors.append("Git index changed-file set mismatch")
        for key, allowed in (("candidate_content", SCOPE), ("config_identity", CONFIGS)):
            rows = spec[key]
            paths = [row["path"] for row in rows]
            if paths != list(allowed) or len(paths) != len(set(paths)):
                errors.append(f"{key} path set or order mismatch")
            for row in rows:
                name = row["path"]
                if name not in allowed:
                    errors.append(f"unexpected {key} path")
                    continue
                if row.get("mode") != "100644" or row.get("normalization") != "lf" or row.get("type") != "file":
                    errors.append(f"file policy mismatch: {name}")
                    continue
                try:
                    if mode == "provisional":
                        content = safe_file(root, name).read_bytes()
                        info = git(root, "ls-files", "--stage", "--", name).decode().strip()
                        baseline = subprocess.run(["git", "cat-file", "-e", f"{PARENT}:{name}"], cwd=root, capture_output=True).returncode == 0
                        if bool(info) != baseline or (info and not info.startswith("100644 ")):
                            errors.append(f"provisional tracking or mode mismatch: {name}")
                    elif mode == "staged":
                        info = git(root, "ls-files", "--stage", "--", name).decode().strip()
                        if not info.startswith("100644 "):
                            errors.append(f"index mode or file missing: {name}")
                            continue
                        content = git(root, "show", f":{name}")
                    else:
                        info = git(root, "ls-tree", "HEAD", "--", name).decode().strip()
                        if not info.startswith("100644 blob "):
                            errors.append(f"tree mode or file missing: {name}")
                            continue
                        content = git(root, "show", f"HEAD:{name}")
                    if sha(content.replace(b"\r\n", b"\n")) != row.get("sha256"):
                        errors.append(f"content mismatch: {name}")
                except (OSError, ValueError, subprocess.SubprocessError):
                    errors.append(f"missing or unsafe file: {name}")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        errors.append("invalid specification, package, or Git state")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("provisional", "staged", "committed"), required=True)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--expected-digest", required=True)
    parser.add_argument("--expected-commit")
    args = parser.parse_args()
    errors = verify(args.root.resolve(), args.spec, args.expected_digest, args.mode, args.package, args.expected_commit)
    for error in errors:
        print(error)
    if errors:
        return 1
    print(f"PASS {args.mode}: matches supplied identity; independent authentication remains necessary")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
