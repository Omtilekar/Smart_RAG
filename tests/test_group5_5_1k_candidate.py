"""Git-state and tamper tests using disposable repositories."""
import copy
import os
import subprocess
from pathlib import Path

import pytest

from scripts import verify_group5_5_1k_candidate as v


@pytest.fixture
def candidate(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL).decode().strip()
    def put(name, data):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    git("init", "-q")
    put("src/base.py", b"old\n")
    put("configs/settings.json", b"config\n")
    put("unrelated.txt", b"unrelated\n")
    git("add", "--", "src/base.py", "configs/settings.json", "unrelated.txt")
    commit = ("-c", "user.name=Verifier Test", "-c", "user.email=test@example.invalid", "commit", "-qm")
    git(*commit, "parent")
    parent = git("rev-parse", "HEAD")
    monkeypatch.setattr(v, "PARENT", parent)
    monkeypatch.setattr(v, "SCOPE", ("scripts/new.py", "src/base.py"))
    monkeypatch.setattr(v, "CONFIGS", ("configs/settings.json",))
    put("src/base.py", b"new\n")
    put("scripts/new.py", b"script\n")
    package = tmp_path / "candidate.patch"
    package.write_bytes(b"package\n")
    def rows(paths):
        return [{"path": n, "mode": "100644", "type": "file", "normalization": "lf", "sha256": v.sha((root / n).read_bytes())} for n in paths]
    spec = {"candidate_id": v.CANDIDATE, "parent_checkpoint_sha": parent, "candidate_content": rows(v.SCOPE),
            "config_identity": rows(v.CONFIGS), "reconstruction_package": {"sha256": v.sha(package.read_bytes())}}
    spec_path = tmp_path / "spec.json"
    def save(data):
        raw = v.canonical(data)
        spec_path.write_bytes(raw)
        return v.sha(raw)
    anchor = save(spec)
    def verify(mode="provisional", digest=anchor, expected_commit=None):
        return v.verify(root, spec_path, digest, mode, package, expected_commit)
    def stage():
        git("add", "--", *v.SCOPE)
    return root, spec, anchor, save, verify, stage, git, commit, package


def test_all_three_states_and_committed_object_identity(candidate):
    root, _, _, _, check, stage, git, commit, _ = candidate
    assert check() == []
    stage()
    assert check("staged") == []
    git(*commit, "candidate")
    head = git("rev-parse", "HEAD")
    assert check("committed", expected_commit=head) == []
    assert check("committed", expected_commit="0" * 40)
    (root / "src/base.py").write_bytes(b"dirty but not committed\n")
    assert check("committed", expected_commit=head) == []


@pytest.mark.parametrize("change", ["version", "parent", "removed", "substituted", "duplicate", "source_and_hash", "wrong_digest"])
def test_external_anchor_rejects_mutations(candidate, change):
    root, original, anchor, save, check, _, _, _, _ = candidate
    spec = copy.deepcopy(original)
    if change == "version": spec["candidate_id"] = "other"
    elif change == "parent": spec["parent_checkpoint_sha"] = "0" * 40
    elif change == "removed": spec["candidate_content"].pop()
    elif change == "substituted": spec["candidate_content"][0]["path"] = "scripts/other.py"
    elif change == "duplicate": spec["candidate_content"][0] = copy.deepcopy(spec["candidate_content"][1])
    elif change == "source_and_hash":
        (root / "src/base.py").write_bytes(b"changed\n")
        spec["candidate_content"][1]["sha256"] = v.sha(b"changed\n")
    save(spec)
    assert check(digest="0" * 64 if change == "wrong_digest" else anchor)


@pytest.mark.parametrize("path", ["../escape", "/absolute", "C:/escape", "scripts/other.py"])
def test_unsafe_or_unapproved_path_rejected_even_with_new_digest(candidate, path):
    _, spec, _, save, check, _, _, _, _ = candidate
    spec["candidate_content"][0]["path"] = path
    assert check(digest=save(spec))


def test_missing_source_and_modified_package_rejected(candidate):
    root, _, _, _, check, _, _, _, package = candidate
    (root / "src/base.py").unlink()
    assert check()
    (root / "src/base.py").write_bytes(b"new\n")
    package.write_bytes(b"tampered\n")
    assert check()


@pytest.mark.parametrize("change", ["extra", "deletion", "mode", "staged_content"])
def test_staged_scope_and_content_fail_closed(candidate, change):
    root, _, _, _, check, stage, git, _, _ = candidate
    stage()
    if change == "extra":
        (root / "extra.txt").write_text("extra", encoding="utf-8")
        git("add", "extra.txt")
    elif change == "deletion":
        (root / "unrelated.txt").unlink()
        git("add", "-u", "unrelated.txt")
    elif change == "mode":
        git("update-index", "--chmod=+x", "src/base.py")
    else:
        (root / "src/base.py").write_bytes(b"changed\n")
        git("add", "src/base.py")
    assert check("staged")


def test_committed_wrong_parent_rejected(candidate):
    _, _, _, _, check, stage, git, commit, _ = candidate
    git("-c", "user.name=Verifier Test", "-c", "user.email=test@example.invalid", "commit", "--allow-empty", "-qm", "intermediate")
    stage()
    git(*commit, "candidate")
    assert "committed parent mismatch" in check("committed")


def test_committed_unapproved_diff_rejected(candidate):
    root, _, _, _, check, stage, git, commit, _ = candidate
    stage()
    (root / "extra.txt").write_text("extra", encoding="utf-8")
    git("add", "extra.txt")
    git(*commit, "candidate")
    assert "committed changed-file set mismatch" in check("committed")


def test_symlink_or_junction_escape_rejected(candidate, tmp_path_factory):
    root, _, _, _, check, _, _, _, _ = candidate
    outside = tmp_path_factory.mktemp("outside")
    (outside / "base.py").write_bytes(b"new\n")
    path = root / "src/base.py"
    path.unlink()
    if os.name == "nt":
        path.parent.rmdir()
        subprocess.run(["cmd", "/c", "mklink", "/J", str(path.parent), str(outside)], check=True, capture_output=True)
    else:
        path.symlink_to(outside / "base.py")
    assert check()
