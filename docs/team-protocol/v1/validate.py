"""Offline parser, schema validation and intrinsic checks for NLB protocol v1."""

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import sys

SCHEMA = Path(__file__).with_name("message.schema.json")


class InvalidMessage(ValueError):
    """The bytes do not represent a valid v1 message."""


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise InvalidMessage(f"duplicate key {key!a}")
        data[key] = value
    return data


def invalid_constant(value):
    raise InvalidMessage(f"non-JSON number {value}")


def finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise InvalidMessage("number outside supported finite range")
    return number


def require(condition, message):
    if not condition:
        raise InvalidMessage(message)


def check_unicode(value):
    if isinstance(value, str):
        # JSON escape sequences can create lone surrogates after UTF-8 decoding.
        value.encode("utf-8", errors="strict")
    elif isinstance(value, dict):
        for key, item in value.items():
            check_unicode(key)
            check_unicode(item)
    elif isinstance(value, list):
        for item in value:
            check_unicode(item)


def check_intrinsic(message):
    sender, recipient = message["sender"], message["recipient"]
    kind, payload = message["message_type"], message["payload"]
    require(sender != recipient, "sender and recipient must differ")
    own_id = message["message_id"]
    require(own_id != message.get("in_reply_to") and own_id not in message.get("depends_on", []),
            "a message cannot reference itself")

    repositories = [message["repository"], *message.get("dependencies", [])]
    pins = {pin["repository"].casefold(): pin for pin in repositories}
    names = pins.keys()
    require(len(names) == len(repositories), "repository pins must be unique, ignoring case")
    for pin in repositories:
        require(pin["repository"].split("/")[1] not in (".", ".."), "invalid repository name")
    require(kind == "result" or all("result_sha" not in pin for pin in repositories),
            "result_sha is allowed only in a result")

    if kind == "assignment":
        roles = {"implement": "developer", "review": "reviewer", "accept": "tester"}
        purpose = payload["purpose"]
        require(recipient == roles[purpose], f"{purpose} assignment has the wrong recipient role")
        require(sender == "owner" or (sender == "reviewer" and purpose != "review"),
                "assignment sender cannot assign this purpose")
        if purpose in ("review", "accept"):
            require(all("expected_target_sha" in pin for pin in repositories),
                    "review and acceptance assignments must pin each expected target")
    elif kind == "review":
        require(all(item["repository"].casefold() in names for item in payload["findings"]),
                "review finding names an unpinned repository")
        require(payload["verdict"] != "fail" or bool(payload["findings"]),
                "a failed review requires a finding")
    elif kind in ("approval", "approval_request"):
        check_scope(payload["scope"], pins)

    for evidence in message.get("evidence", []):
        if evidence["kind"] == "git_blob":
            require(evidence["repository"].casefold() in names, "evidence names an unpinned repository")
            path = evidence["path"]
        else:
            path = evidence["name"]
            require("/" not in path, "portable file name must be a basename")
        require(all(part not in ("", ".", "..") for part in path.split("/")),
                "evidence path must be canonical and relative")


def check_scope(scope, pins):
    pin = pins.get(scope["repository"].casefold())
    require(pin is not None and pin.get("expected_target_sha") == scope["target_sha"],
            "approval scope must match an expected repository target")
    operation = scope["operation"]
    if operation == "non_ref_action":
        return
    ref = scope["ref"]
    require(not re.search(r"[\x00-\x20\x7f~^:?*\[\\]", ref) and ".." not in ref
            and "@{" not in ref and not ref.endswith(".")
            and all(part and not part.startswith(".") and not part.endswith(".lock")
                    for part in ref.split("/")),
            "approval requires a valid full Git ref")
    if operation == "delete_ref":
        require(scope["precondition"]["sha"] == scope["target_sha"],
                "deletion target must match the required current SHA")


def portable_filename(message):
    return "--".join(message[key] for key in ("recipient", "task_id", "message_type", "message_id")) + ".json"


def parse_message(raw, schema_validator, *, filename=None):
    """Validate original bytes without authenticating the sender or acting on the payload."""
    try:
        message = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=unique_object,
                             parse_constant=invalid_constant, parse_float=finite_float)
        check_unicode(message)
        require(isinstance(message, dict), "message must be a JSON object")
        require(message.get("protocol_version") == "1.0", "missing or unsupported protocol_version")
        error = next(schema_validator.iter_errors(message), None)
        if error is not None:
            location = ".".join(map(str, error.absolute_path)) or "<message>"
            # Do not echo potentially large or sensitive payload fields.
            raise InvalidMessage(f"{location}: schema constraint {error.validator!r} failed")
        check_intrinsic(message)
        if filename is not None:
            require(filename == portable_filename(message), "filename does not match recipient, task, type and message ID")
        return message
    except InvalidMessage:
        raise
    except (ValueError, RecursionError) as error:
        raise InvalidMessage("invalid UTF-8 or JSON") from error


def load_validator():
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as error:
        raise ValueError("bundled v1 schema is invalid") from error
    return Draft202012Validator(schema)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", type=Path, help="One standalone UTF-8 JSON message")
    args = parser.parse_args(argv)
    try:
        raw = args.message.read_bytes()
        validator = load_validator()
    except (OSError, ValueError, ImportError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    try:
        message = parse_message(raw, validator, filename=args.message.name)
    except InvalidMessage as error:
        print(f"INVALID: {error}", file=sys.stderr)
        return 1
    print(f"VALID {message['message_id']} sha256={hashlib.sha256(raw).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
