"""Synthetic packaging checks: no registered team, actual digest, key or upload."""
import importlib.util
import json
import sys
import zipfile
from pathlib import Path

import pytest
from qfbench2_common.team_claim import pack_submission
from qfbench2_common.contracts.errors import ContractError


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from check_submission_zip import check_zip  # noqa: E402
from prepare_descriptor import prepare_body  # noqa: E402


TOY_IMAGE = "ghcr.io/sanchayata-nayal/agenthon-2026-track1@sha256:" + "a" * 64
TOY_KEY = "synthetic-only-test-key-never-registered"


def packed(tmp_path):
    path = tmp_path / "synthetic.zip"
    pack_submission(prepare_body(TOY_IMAGE, "MIT"), 42, TOY_KEY, path)
    return path


def rewrite(path, transform):
    with zipfile.ZipFile(path) as archive:
        members = {entry.filename: archive.read(entry) for entry in archive.infolist()}
    transform(members)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)


def test_preparation_leaves_alias_and_digest_to_toolkit():
    body = prepare_body(TOY_IMAGE, "MIT")
    assert "team_id" not in body and "descriptor_digest" not in body
    assert len(body) == 10 and body["category"] == "api"
    assert body["models"][0]["training_cutoff"] == "unpublished"


@pytest.mark.parametrize("reference", [
    "ghcr.io/example/solver@sha256:" + "a" * 64,
    TOY_IMAGE.replace("@sha256:", ":latest@sha256:"),
    TOY_IMAGE + "\n", TOY_IMAGE.upper(), TOY_IMAGE[:-1],
])
def test_preparation_refuses_wrong_route_or_digest_format(reference):
    with pytest.raises(ValueError):
        prepare_body(reference, "MIT")


def test_preparation_requires_explicit_supported_license():
    with pytest.raises(ValueError):
        prepare_body(TOY_IMAGE, "TBD")


def test_actual_official_packer_and_read_only_checker(tmp_path):
    path = packed(tmp_path)
    before = path.read_bytes()
    result = check_zip(path, 42)
    assert result["zip_structure_and_byte_binding"] == "passed"
    assert result["hmac_authentication"].startswith("not checked")
    assert path.read_bytes() == before
    assert TOY_KEY.encode() not in before


def test_wrong_registered_team_number_is_refused(tmp_path):
    with pytest.raises(ValueError, match="team number"):
        check_zip(packed(tmp_path), 43)


def test_reformatting_descriptor_breaks_claim_byte_binding(tmp_path):
    path = packed(tmp_path)
    rewrite(path, lambda members: members.update({"submission.json": members["submission.json"] + b"\n"}))
    with pytest.raises(ValueError, match="exact descriptor bytes"):
        check_zip(path)


def test_changed_descriptor_fails_self_digest(tmp_path):
    path = packed(tmp_path)
    def change(members):
        body = json.loads(members["submission.json"])
        body["license"] = "Apache-2.0"
        members["submission.json"] = json.dumps(body).encode()
    rewrite(path, change)
    with pytest.raises(ContractError, match="does not match"):
        check_zip(path)


def test_extra_file_is_refused(tmp_path):
    path = packed(tmp_path)
    rewrite(path, lambda members: members.update({"extra.txt": b"unwanted"}))
    with pytest.raises(ValueError, match="exactly"):
        check_zip(path)


def test_legacy_secret_bearing_claim_is_refused(tmp_path):
    path = packed(tmp_path)
    def change(members):
        members["team-claim.json"] = json.dumps({"schema_version":"1.0", "team_key":TOY_KEY}).encode()
    rewrite(path, change)
    with pytest.raises(ValueError, match="four version-2 fields"):
        check_zip(path)


def test_duplicate_zip_member_is_refused(tmp_path):
    path = packed(tmp_path)
    with zipfile.ZipFile(path, "a") as archive:
        with pytest.warns(UserWarning, match="Duplicate name"):
            archive.writestr("submission.json", b"{}")
    with pytest.raises(ValueError, match="exactly"):
        check_zip(path)


def test_inventory_refuses_host_execution():
    if sys.platform == "linux":
        pytest.skip("Inventory is intended to execute in Linux; release image tests it there.")
    spec = importlib.util.spec_from_file_location("image_inventory", SCRIPTS / "image_inventory.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with pytest.raises(RuntimeError, match="Linux release image"):
        module.inventory()
