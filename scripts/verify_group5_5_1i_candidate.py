"""Verify a 5.1i candidate against a digest supplied by the reviewer."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = "8cce38c45f5b70fa015a4a99106b5807a7408470"
CANDIDATE = "group5_5_1i_candidate_v1"
SPEC = "reports/candidate_integrity_5_1i/candidate_specification.json"
MANIFEST = "reports/candidate_integrity_5_1i/candidate_manifest.json"
PACKAGE = "reports/candidate_integrity_5_1i/candidate-package/candidate_files.patch"
FILES = (
    "scripts/verify_group5_5_1g_candidate.py",
    "scripts/verify_group5_5_1i_candidate.py",
    "src/api/query_contract.py",
    "src/guards/input.py",
    "tests/test_b7t_proposal_policy.py",
    "tests/test_b7u5_technical_audit.py",
    "tests/test_b7v_handoff.py",
    "tests/test_group5_5_1g_candidate.py",
    "tests/test_group5_5_1i_candidate.py",
)
CONFIGS = (
    "configs/eval_tags.yaml",
    "configs/group3_company_aliases.json",
    "configs/group3_dense_coverage_inventory_v1.json",
    "configs/group3_entity_catalogue_v1.json",
    "configs/phase_4_4_full_corpus_vector_index.json",
)
SUPPORT = ("reports/versioned_candidate/5_1f_repair.patch", "reports/versioned_candidate/group5_5_1g_candidate_v1.json")
TRACKED_FILES = frozenset(("src/api/query_contract.py", "src/guards/input.py", "tests/test_b7t_proposal_policy.py",
                           "tests/test_b7u5_technical_audit.py", "tests/test_b7v_handoff.py"))


def canonical_json(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_file(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("unsafe path")
    part = PurePosixPath(name)
    if part.is_absolute() or str(part) != name or any(x in (".", "..") for x in part.parts):
        raise ValueError("unsafe path")
    path = root
    for component in part.parts:
        path = path / component
        if path.is_symlink():
            raise ValueError("symlink in path")
    if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("missing or escaped file")
    return path


def verify(root: Path, expected_digest: str) -> list[str]:
    """The expected digest must come from a separately authenticated source."""
    errors: list[str] = []
    if not re.fullmatch(r"[0-9a-f]{64}", expected_digest or ""):
        return ["expected specification digest required"]
    try:
        spec_bytes = safe_file(root, SPEC).read_bytes()
        manifest_bytes = safe_file(root, MANIFEST).read_bytes()
        spec = json.loads(spec_bytes)
        if spec_bytes != canonical_json(spec) or manifest_bytes != spec_bytes:
            errors.append("specification or manifest is not canonical or identical")
        if digest(spec_bytes) != expected_digest:
            errors.append("specification digest differs from supplied anchor")
        if spec.get("candidate_id") != CANDIDATE or spec.get("parent_checkpoint_sha") != CHECKPOINT or spec.get("head") != CHECKPOINT:
            errors.append("candidate identity or checkpoint metadata changed")
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, stderr=subprocess.DEVNULL).decode().strip()
        if head != CHECKPOINT:
            errors.append("Git HEAD does not equal parent checkpoint")
        package = spec["reconstruction_package"]
        if package.get("path") != PACKAGE or digest(safe_file(root, PACKAGE).read_bytes()) != package.get("sha256"):
            errors.append("reconstruction package changed")
        for key, permitted in (("candidate_content", FILES), ("config_identity", CONFIGS), ("support_files", SUPPORT)):
            rows = spec[key]
            names = [row["path"] for row in rows]
            if names != list(permitted) or len(names) != len(set(names)):
                errors.append(f"{key} path set or order changed")
            for row in rows:
                name = row["path"]
                if name not in permitted:
                    errors.append(f"unexpected {key} path")
                    continue
                normalization = "lf"
                if row.get("mode") != "100644" or row.get("type") != "file" or row.get("normalization") != normalization:
                    errors.append(f"file policy changed: {name}")
                    continue
                tracked = key == "config_identity" or name in TRACKED_FILES
                if row.get("git_tracked") is not tracked:
                    errors.append(f"file provenance changed: {name}")
                try:
                    path = safe_file(root, name)
                    content = path.read_bytes()
                    if normalization == "lf":
                        content = content.replace(b"\r\n", b"\n")
                    if digest(content) != row.get("sha256"):
                        errors.append(f"file content changed: {name}")
                    if os.name != "nt" and path.stat().st_mode & 0o111:
                        errors.append(f"executable mode changed: {name}")
                    stage = subprocess.check_output(["git", "ls-files", "--stage", "--", name], cwd=root).decode().strip()
                    if bool(stage) != tracked:
                        errors.append(f"Git tracked state changed: {name}")
                    if stage and not stage.startswith("100644 "):
                        errors.append(f"Git index mode changed: {name}")
                except (OSError, ValueError):
                    errors.append(f"missing or unsafe file: {name}")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        errors.append("invalid specification, manifest, or Git provenance")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-digest", required=True, help="SHA-256 from a separately authenticated source")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    errors = verify(args.root.resolve(), args.expected_digest)
    for error in errors:
        print(error)
    if errors:
        return 1
    print("PASS: contents match supplied digest; authenticity depends on independent anchor")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
