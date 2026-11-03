"""Current-candidate identity is separate from the B7u5/B7v historical attestation."""

import hashlib

from scripts.verify_group5_5_1g_candidate import ROOT, MANIFEST, current_candidate


def test_prior_5_1g_identity_detects_later_candidate_changes():
    errors = current_candidate()
    assert "legacy 5.1g identity is unanchored; use the 5.1i verifier" in errors
    assert "candidate file drift: src/api/query_contract.py" in errors


def test_prior_manifest_is_preserved():
    content = (ROOT / MANIFEST).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(content).hexdigest() == "c169194d8931732bcffe5ddfb04e51e453031b18c7d2de7085914cdeed7a8225"
