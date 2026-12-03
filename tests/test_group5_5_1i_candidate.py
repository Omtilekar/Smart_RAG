"""Adversarial verification against a separately supplied candidate digest."""
import copy
import os
import subprocess
from pathlib import Path

import pytest

from scripts import verify_group5_5_1i_candidate as v


@pytest.fixture
def candidate(tmp_path, monkeypatch):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, stderr=subprocess.DEVNULL).decode().strip()

    git("init", "-q")
    git("-c", "user.name=Candidate Test", "-c", "user.email=candidate@example.invalid", "commit", "--allow-empty", "-qm", "baseline")
    head = git("rev-parse", "HEAD")
    monkeypatch.setattr(v, "CHECKPOINT", head)
    for name in (*v.FILES, *v.CONFIGS, *v.SUPPORT, v.PACKAGE):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"sample\n")
    git("add", "--", *sorted(v.TRACKED_FILES), *v.CONFIGS)
    def rows(names, normalization="lf"):
        return [{"path": name, "sha256": v.digest(b"sample\n"), "mode": "100644", "type": "file", "normalization": "lf",
                 "git_tracked": name in v.TRACKED_FILES or name in v.CONFIGS} | {"normalization": normalization} for name in names]
    spec = {"candidate_id": v.CANDIDATE, "head": head, "parent_checkpoint_sha": head,
            "candidate_content": rows(v.FILES), "config_identity": rows(v.CONFIGS), "support_files": rows(v.SUPPORT),
            "reconstruction_package": {"path": v.PACKAGE, "sha256": v.digest(b"sample\n")}, "status": "provisional"}
    def save(value):
        data = v.canonical_json(value)
        for name in (v.SPEC, v.MANIFEST):
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return v.digest(data)
    anchor = save(spec)
    return tmp_path, spec, anchor, save, git


def test_matching_candidate_and_line_endings(candidate):
    root, _, anchor, _, _ = candidate
    (root / v.FILES[2]).write_bytes(b"sample\r\n")
    assert v.verify(root, anchor) == []


@pytest.mark.parametrize("mutation", ["status", "head", "removed", "substituted", "extra", "source_rehashed", "version", "parent", "specification"])
def test_anchored_identity_rejects_manifest_mutations(candidate, mutation):
    root, original, anchor, save, _ = candidate
    spec = copy.deepcopy(original)
    if mutation == "status":
        spec["status"] = "approved"
    elif mutation == "head":
        spec["head"] = "0" * 40
    elif mutation == "removed":
        spec["candidate_content"].pop(0)
    elif mutation == "substituted":
        spec["candidate_content"][0] = copy.deepcopy(spec["candidate_content"][1])
    elif mutation == "extra":
        spec["candidate_content"].append(copy.deepcopy(spec["candidate_content"][0]))
    elif mutation == "source_rehashed":
        (root / v.FILES[2]).write_bytes(b"modified\n")
        spec["candidate_content"][2]["sha256"] = v.digest(b"modified\n")
    elif mutation == "version":
        spec["candidate_id"] = "different"
    elif mutation == "parent":
        spec["parent_checkpoint_sha"] = "0" * 40
    else:
        spec["new_field"] = "unauthorized"
    save(spec)
    assert v.verify(root, anchor)


@pytest.mark.parametrize("path", ["../outside.py", "/absolute.py", "C:/escape.py", "tests/extra.py"])
def test_path_set_rejected_even_with_recomputed_digest(candidate, path):
    root, spec, _, save, _ = candidate
    spec["candidate_content"][0]["path"] = path
    assert v.verify(root, save(spec))


def test_duplicate_rejected_even_with_recomputed_digest(candidate):
    root, spec, _, save, _ = candidate
    spec["candidate_content"][0] = copy.deepcopy(spec["candidate_content"][1])
    assert v.verify(root, save(spec))


def test_missing_modified_and_package_files_rejected(candidate):
    root, _, anchor, _, _ = candidate
    path = root / v.FILES[2]
    path.write_bytes(b"changed\n")
    assert v.verify(root, anchor)
    path.unlink()
    assert v.verify(root, anchor)
    path.write_bytes(b"sample\n")
    (root / v.PACKAGE).write_bytes(b"changed")
    assert v.verify(root, anchor)


def test_manifest_must_match_and_be_canonical(candidate):
    root, _, anchor, _, _ = candidate
    (root / v.MANIFEST).write_text("{}", encoding="utf-8")
    assert v.verify(root, anchor)


def test_missing_anchor_and_wrong_git_head_rejected(candidate):
    root, _, anchor, _, git = candidate
    assert v.verify(root, "")
    git("-c", "user.name=Candidate Test", "-c", "user.email=candidate@example.invalid", "commit", "--allow-empty", "-qm", "other")
    assert "Git HEAD does not equal parent checkpoint" in v.verify(root, anchor)


def test_symlink_escape_rejected(candidate, tmp_path_factory):
    root, _, anchor, _, _ = candidate
    path = root / v.FILES[2]
    outside = tmp_path_factory.mktemp("outside")
    (outside / "query_contract.py").write_bytes(b"sample\n")
    path.unlink()
    if os.name == "nt":
        path.parent.rmdir()
        subprocess.run(["cmd", "/c", "mklink", "/J", str(path.parent), str(outside)], check=True, capture_output=True)
    else:
        path.symlink_to(outside / "query_contract.py")
    assert v.verify(root, anchor)
