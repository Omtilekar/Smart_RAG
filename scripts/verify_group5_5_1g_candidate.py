"""Version-aware checks for the 5.1a historical freeze and provisional 5.1g candidate."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
CHECKPOINT = "8cce38c45f5b70fa015a4a99106b5807a7408470"
MANIFEST = "reports/versioned_candidate/group5_5_1g_candidate_v1.json"
B7U5 = "configs/group3_b7u5_audit_manifest.json"
B7V_BOM = "results/group3_b7v_candidate_bill_of_materials.json"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def git_blob(path: str, root: Path = ROOT) -> bytes:
    return subprocess.check_output(["git", "show", f"{CHECKPOINT}:{path}"], cwd=root)


def historical_b7u5(root: Path = ROOT) -> list[str]:
    """The fixed B7u5 oracle must still describe the files in the 5.1a commit."""
    errors = []
    frozen = git_blob(B7U5, root)
    if canonical((root / B7U5).read_bytes()) != canonical(frozen):
        errors.append("historical B7u5 manifest changed")
    candidate = json.loads(frozen)["candidate"]
    digest = sha("\n".join(f"{p}\t{h}" for p, h in sorted(candidate["files"].items())).encode())
    if digest != candidate["combined_sha256"]:
        errors.append("B7u5 combined digest changed")
    for path, expected in candidate["files"].items():
        blob = git_blob(path, root)
        if expected not in (sha(blob), sha(blob.replace(b"\n", b"\r\n"))):
            errors.append(f"historical B7u5 file drift: {path}")
    return errors


def historical_b7v_snapshot(target: Path, root: Path = ROOT) -> list[str]:
    """Materialize exact frozen BOM bytes; report unversioned evidence that is unavailable."""
    from scripts import verify_group3_b7v_handoff as old

    archive = subprocess.check_output(["git", "archive", "--format=zip", CHECKPOINT], cwd=root)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        bom_bytes = z.read(B7V_BOM)
        if canonical((root / B7V_BOM).read_bytes()) != canonical(bom_bytes):
            return ["historical B7v BOM changed"]
        bom = json.loads(bom_bytes)
        expected = {f["path"]: f["sha256"] for f in bom["files"]}
        required = set(expected) | {B7V_BOM, old.DISP, old.GATES, old.PREFLIGHT, B7U5, *old.DOCS}
        available = set(z.namelist())
        errors = []
        for path in sorted(required):
            if Path(path).is_absolute() or ".." in Path(path).parts:
                errors.append(f"unsafe historical path: {path}")
                continue
            if path in available:
                data = z.read(path)
            elif (root / path).is_file():
                data = (root / path).read_bytes()
            else:
                errors.append(f"unversioned historical evidence unavailable: {path}")
                continue
            wanted = expected.get(path)
            if wanted and sha(data) != wanted:
                variants = (canonical(data), canonical(data).replace(b"\n", b"\r\n"))
                converted = next((v for v in variants if sha(v) == wanted), None)
                if converted is None:
                    local = root / path
                    if local.is_file() and sha(local.read_bytes()) == wanted:
                        converted = local.read_bytes()
                    elif local.is_file() and canonical(local.read_bytes()) == canonical(data):
                        errors.append(f"unversioned exact worktree bytes unavailable: {path}")
                        continue
                    else:
                        errors.append(f"historical BOM hash mismatch: {path}")
                        continue
                data = converted
            dest = target / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
    return errors


def current_candidate(root: Path = ROOT, manifest_path: Path | None = None) -> list[str]:
    """Report legacy drift; unanchored 5.1g identities cannot be approved."""
    path = manifest_path or root / MANIFEST
    m = json.loads(path.read_text(encoding="utf-8"))
    errors = ["legacy 5.1g identity is unanchored; use the 5.1i verifier"]
    if m["candidate_id"] != "group5_5_1g_candidate_v1" or m["parent_checkpoint_sha"] != CHECKPOINT:
        errors.append("candidate identity or parent changed")
    for row in m["candidate_content"]:
        file = root / row["path"]
        if not file.is_file() or sha(canonical(file.read_bytes())) != row["canonical_lf_sha256"]:
            errors.append(f"candidate file drift: {row['path']}")
    for row in m["config_identity"]:
        file = root / row["path"]
        if not file.is_file() or sha(canonical(file.read_bytes())) != row["canonical_lf_sha256"]:
            errors.append(f"candidate config drift: {row['path']}")
    for row in m["historical_evidence"]:
        file = root / row["path"]
        if not file.is_file() or sha(canonical(file.read_bytes())) != row["canonical_lf_sha256"]:
            errors.append(f"historical evidence drift: {row['path']}")
    patch = m["repair_patch"]
    file = root / patch["path"]
    if not file.is_file() or sha(file.read_bytes()) != patch["sha256"]:
        errors.append("5.1f repair patch drift")
    return errors


def main() -> int:
    from scripts import verify_group3_b7v_handoff as old

    with tempfile.TemporaryDirectory(prefix="b7v_historical_") as directory:
        historical_errors = historical_b7v_snapshot(Path(directory))
        if not historical_errors:
            historical_errors = [f"{section}: {error}" for section, errors in old.run_all(Path(directory)).items() for error in errors]
    results = (("historical B7u5", historical_b7u5()), ("historical B7v", historical_errors), ("current 5.1g", current_candidate()))
    for label, errors in results:
        print(f"{label}: {'PASS' if not errors else 'FAIL'}")
        for error in errors:
            print(f"  {error}")
    return 0 if not any(errors for _, errors in results) else 1


if __name__ == "__main__":
    sys.exit(main())
