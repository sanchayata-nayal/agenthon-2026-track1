"""Read-only structural/byte-binding check of a Track 1 Development ZIP.

Does not read a Team Key or authenticate the HMAC, contact a registry, establish
House usage, consume an upload attempt, or prove organizer acceptance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator
from qfbench2_common.contracts.descriptor import SubmissionDescriptor
from qfbench2_common.team_claim import ALIAS_RE, CLAIM_SCHEMA_VERSION, validate_team_number

if __package__:
    from .prepare_descriptor import HOUSE_DISCLOSURE, submission_schema
else:
    from prepare_descriptor import HOUSE_DISCLOSURE, submission_schema


MAX_ARCHIVE_BYTES = 256 * 1024
MEMBER_LIMITS = {"submission.json": 128 * 1024, "team-claim.json": 1024}


def strict_json(data: bytes) -> dict:
    def unique_object(pairs: list[tuple]) -> dict:
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON property is refused.")
            result[key] = value
        return result

    def refuse_constant(_value: str) -> None:
        raise ValueError("Non-finite JSON number is refused.")

    result = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                        parse_constant=refuse_constant)
    if not isinstance(result, dict):
        raise ValueError("Both ZIP members must be JSON objects.")
    return result


def check_zip(path: Path, expected_team_number: int | None = None) -> dict:
    """Check exact members, canonical descriptor, claim shape and byte digest."""
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_ARCHIVE_BYTES:
        raise ValueError("ZIP must be a bounded regular file, not a link.")
    payloads = {}
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) != 2 or {entry.filename for entry in members} != set(MEMBER_LIMITS):
            raise ValueError("ZIP must contain exactly submission.json and team-claim.json at root.")
        for entry in members:
            if entry.is_dir() or entry.flag_bits & 1:
                raise ValueError("Directories and encrypted ZIP entries are refused.")
            kind = stat.S_IFMT(entry.external_attr >> 16)
            if kind not in {0, stat.S_IFREG}:
                raise ValueError("ZIP entries must be regular files.")
            if not 0 < entry.file_size <= MEMBER_LIMITS[entry.filename]:
                raise ValueError("ZIP member exceeds its byte bound.")
            payloads[entry.filename] = archive.read(entry)
    descriptor = strict_json(payloads["submission.json"])
    Draft202012Validator(submission_schema()).validate(descriptor)
    parsed = SubmissionDescriptor.from_mapping(descriptor)
    if (parsed.competition_id, parsed.track, parsed.phase, parsed.category) != (
            "agenthon2026-coding-dev", "coding", "dev", "api"):
        raise ValueError("This checker accepts only the Track 1 Development descriptor.")
    if ALIAS_RE.fullmatch(parsed.team_id) is None:
        raise ValueError("Descriptor team_id must be a toolkit-derived alias format.")
    if descriptor["models"] != [HOUSE_DISCLOSURE]:
        raise ValueError("House disclosure differs from the pinned published model metadata.")
    claim = strict_json(payloads["team-claim.json"])
    if set(claim) != {"schema_version", "site_team_id", "descriptor_sha256", "proof"}:
        raise ValueError("Claim must have exactly the four version-2 fields, with no secret.")
    if claim["schema_version"] != CLAIM_SCHEMA_VERSION:
        raise ValueError("Only secret-free claim schema 2.0 is accepted.")
    number = validate_team_number(claim["site_team_id"])
    if expected_team_number is not None and number != validate_team_number(expected_team_number):
        raise ValueError("Claim team number differs from the expected registered team number.")
    for field in ("descriptor_sha256", "proof"):
        if not isinstance(claim[field], str) or re.fullmatch(r"[0-9a-f]{64}", claim[field]) is None:
            raise ValueError("Claim digests/proof must be 64 lowercase hexadecimal characters.")
    digest = hashlib.sha256(payloads["submission.json"]).hexdigest()
    if claim["descriptor_sha256"] != digest:
        raise ValueError("Claim is not bound to these exact descriptor bytes.")
    return {"zip_structure_and_byte_binding": "passed",
            "competition_id": parsed.competition_id, "site_team_id": number,
            "image_reference": parsed.image_reference(), "license": parsed.license,
            "hmac_authentication": "not checked; organizers verify using registered Team Key",
            "registry_access": "not checked", "house_usage": "not checked",
            "official_acceptance": "not established"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("--team-number", type=int, help="Expected registered team number; never a key")
    args = parser.parse_args()
    try:
        result = check_zip(args.zip, args.team_number)
    except Exception as error:
        # Avoid printing arbitrary descriptor/claim content or schema diagnostics.
        parser.exit(1, f"ZIP check failed ({type(error).__name__}); inspect local metadata before upload.\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
