#!/usr/bin/env python3
"""Offline dual-version verification. No authority or effect is granted here."""

import argparse
from functools import lru_cache
import hashlib
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
legacy_spec = importlib.util.spec_from_file_location(
    "team_protocol_v1", ROOT.parent / "v1" / "validate.py"
)
v1 = importlib.util.module_from_spec(legacy_spec)
legacy_spec.loader.exec_module(v1)
InvalidMessage = v1.InvalidMessage


@lru_cache(maxsize=1)
def load_v11_validator():
    from jsonschema import Draft202012Validator

    schema = json.loads((ROOT / "message.schema.json").read_bytes())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


@lru_cache(maxsize=1)
def load_v1_validator():
    return v1.load_validator()


def parse_message(raw, *, filename=None, legacy_sha256=None):
    try:
        message = json.loads(raw.decode("utf-8", errors="strict"),
                             object_pairs_hook=v1.unique_object,
                             parse_constant=v1.invalid_constant, parse_float=v1.finite_float)
        v1.check_unicode(message)
        v1.require(isinstance(message, dict), "message must be a JSON object")
    except (ValueError, RecursionError) as error:
        if isinstance(error, InvalidMessage):
            raise
        raise InvalidMessage("invalid UTF-8 or JSON") from error
    version = message.get("protocol_version")
    if version == "1.0":
        return v1.parse_message(raw, load_v1_validator(),
                                filename=filename, legacy_sha256=legacy_sha256)
    v1.require(version == "1.1", "missing or unsupported protocol_version")
    error = next(load_v11_validator().iter_errors(message), None)
    if error is not None:
        location = ".".join(map(str, error.absolute_path)) or "<message>"
        raise InvalidMessage(f"{location}: schema constraint {error.validator!r} failed")
    v1.check_intrinsic(message)
    if legacy_sha256 is not None:
        v1.require(filename is not None, "legacy verification requires the original basename")
        v1.require(re.fullmatch(r"[0-9a-f]{64}", legacy_sha256), "invalid expected legacy SHA-256")
        historical_name = f"{message['recipient']}--{v1._filename_tail(message)}"
        v1.require(filename == historical_name,
                   "filename does not match the historical portable basename")
        v1.require(hashlib.sha256(raw).hexdigest() == legacy_sha256,
                   "original bytes do not match the expected legacy SHA-256")
    elif filename is not None:
        v1.require(filename == v1.portable_filename(message),
                   "filename does not match recipient, sender, task, type and message ID")
    return message


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--legacy-sha256", metavar="SHA256")
    mode.add_argument("--print-filename", action="store_true")
    args = parser.parse_args(argv)
    try:
        raw = args.message.read_bytes()
        message = parse_message(raw, filename=None if args.print_filename else args.message.name,
                                legacy_sha256=args.legacy_sha256)
    except InvalidMessage as error:
        print(f"INVALID: {error}")
        return 1
    except (OSError, ImportError, ValueError) as error:
        print(f"ERROR: {error}")
        return 2
    if args.print_filename:
        print(v1.portable_filename(message))
    else:
        print(f"VALID {message['message_id']} sha256={hashlib.sha256(raw).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
