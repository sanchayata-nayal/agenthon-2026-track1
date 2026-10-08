"""Prepare a Track 1 Development body for the official hidden-prompt packer.

This never reads credentials, invents a team alias, or produces an uploadable ZIP.
An image reference's syntax alone does not prove publication or anonymous access.
"""
from __future__ import annotations

import argparse
import json
import re
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator


SUPPORTED_LICENSES = {"MIT", "Apache-2.0", "BSD-3-Clause"}
IMAGE_REPOSITORY = "sanchayata-nayal/agenthon-2026-track1"
HOUSE_DISCLOSURE = {
    "name": "nvidia/nemotron-3-super-120b-a12b",
    "version": "rl-030326-fp8",
    "revision": "rl-030326-fp8",
    "training_cutoff": "unpublished",
    "access": "api",
}


def submission_schema() -> dict:
    """Read the canonical schema shipped with the installed official toolkit."""
    resource = files("qfbench2_common").joinpath("schemas/submission.schema.json")
    return json.loads(resource.read_text(encoding="utf-8"))


def prepare_body(image_reference: str, license_id: str) -> dict:
    """Accept our approved GHCR route by digest; leave team sealing to the toolkit."""
    pattern = rf"ghcr\.io/{re.escape(IMAGE_REPOSITORY)}@(sha256:[0-9a-f]{{64}})"
    match = re.fullmatch(pattern, image_reference)
    if match is None:
        raise ValueError("Use the release record's exact GHCR repository and manifest digest.")
    if license_id not in SUPPORTED_LICENSES:
        raise ValueError("Explicitly choose MIT, Apache-2.0 or BSD-3-Clause; no license is assumed.")
    body = {
        "schema_version": "1.1.0",
        "interface_version": "2.0",
        "competition_id": "agenthon2026-coding-dev",
        "track": "coding",
        "phase": "dev",
        "category": "api",
        "image": {"registry": "ghcr.io", "repository": IMAGE_REPOSITORY,
                  "digest": match.group(1)},
        "image_access": "public",
        "models": [dict(HOUSE_DISCLOSURE)],
        "license": license_id,
    }
    schema = submission_schema()
    # Validate only the preparation body's fields. The final full schema and
    # self-digest validation run after the toolkit supplies the two omitted fields.
    schema["required"] = [name for name in schema["required"]
                          if name not in {"team_id", "descriptor_digest"}]
    Draft202012Validator(schema).validate(body)
    return body


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="Real digest reference from release evidence")
    parser.add_argument("--license", required=True, choices=sorted(SUPPORTED_LICENSES))
    parser.add_argument("--out", type=Path, required=True, help="Fresh descriptor-body JSON path")
    args = parser.parse_args()
    try:
        body = prepare_body(args.image, args.license)
        with args.out.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(body, indent=2, sort_keys=True) + "\n")
    except (ValueError, OSError) as error:
        parser.exit(1, f"Descriptor preparation failed: {error}\n")
    print("Prepared an unsealed body, NOT an uploadable submission. Image availability is unverified.")
    print("Use qfbench2 submission pack --descriptor <body> --team-number <actual number> --out <ZIP>.")
    print("Enter the Team Key only in that toolkit's hidden terminal prompt; then check the ZIP.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
