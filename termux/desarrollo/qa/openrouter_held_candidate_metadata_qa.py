"""QA-only public metadata qualification for one held candidate. No network or key access.

Input capture times describe caller-supplied public observations, not proof of
authenticity. This verifier never authorizes or invokes a provider. Exact match
pins a candidate's public token pricing and strict ZDR listing only.
"""
import argparse
import json
import math
import os
import stat
import time

MODEL_ID = "z-ai/glm-5.3:free"
PROVIDER = "Decart"
TAG = "decart/fp4"
ENDPOINT_NAME = "Decart | z-ai/glm-5.3-20260816:free"
MODEL_MAX = 128 * 1024
ZDR_MAX = 8 * 1024 * 1024
ZDR_ROWS_MAX = 4096
MAX_AGE = 300
MAX_SKEW = 60


class MetadataRejected(ValueError):
    """Fixed reason code only; never includes input contents."""


def require(condition, reason):
    if not condition:
        raise MetadataRejected(reason)


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate_json_key")
        result[key] = value
    return result


def finite_float(value):
    result = float(value)
    require(math.isfinite(result), "nonfinite_number")
    return result


def bad_constant(_):
    raise MetadataRejected("nonfinite_number")


def parse(raw, max_size):
    require(type(raw) is bytes and 0 < len(raw) <= max_size, "body_size_or_type")
    try:
        data = json.loads(raw.decode("utf-8", "strict"),
                          object_pairs_hook=no_duplicates,
                          parse_float=finite_float, parse_constant=bad_constant)
    except MetadataRejected:
        raise
    except (UnicodeError, ValueError, RecursionError):
        raise MetadataRejected("invalid_json") from None
    require(type(data) is dict and set(data) == {"data"}, "invalid_envelope")
    return data["data"]


def fresh(model_capture, zdr_capture, now):
    for value in (model_capture, zdr_capture, now):
        require(type(value) in (int, float) and 0 < value <= 10**12 and math.isfinite(value),
                "invalid_timestamp")
    require(0 <= now - model_capture <= MAX_AGE and 0 <= now - zdr_capture <= MAX_AGE,
            "stale_or_future_snapshot")
    require(abs(model_capture - zdr_capture) <= MAX_SKEW, "capture_skew")


def endpoint(row, strict_zdr):
    require(type(row) is dict, "malformed_endpoint")
    require(row.get("model_id") == MODEL_ID and row.get("provider_name") == PROVIDER
            and row.get("tag") == TAG and row.get("name") == ENDPOINT_NAME,
            "endpoint_identity")
    # Check only the presently observed public price shape. Additional price
    # dimensions (even zero), dynamic fields, or omitted token prices require
    # a new review, not an automatic fallback. Missing request price is unknown.
    pricing = row.get("pricing")
    require(type(pricing) is dict and set(pricing) == {"prompt", "completion", "discount"}
            and type(pricing["prompt"]) is str and pricing["prompt"] == "0"
            and type(pricing["completion"]) is str and pricing["completion"] == "0"
            and type(pricing["discount"]) is int and pricing["discount"] == 0,
            "token_price_or_shape")
    require(type(row.get("native_tools")) is dict and not row["native_tools"],
            "native_tools_not_empty_or_unknown")
    require(type(row.get("status")) is int and row["status"] == 0, "endpoint_status")
    if strict_zdr or "safety_retention" in row:
        require(row.get("safety_retention") is False, "safety_retention_or_unknown")


def qualify(model_raw, zdr_raw, *, model_capture, zdr_capture, now):
    """Validate metadata only; even a current match always keeps generation closed."""
    fresh(model_capture, zdr_capture, now)
    data = parse(model_raw, MODEL_MAX)
    require(type(data) is dict and data.get("id") == MODEL_ID, "model_identity")
    architecture = data.get("architecture")
    require(type(architecture) is dict and architecture.get("modality") == "text->text"
            and architecture.get("input_modalities") == ["text"]
            and architecture.get("output_modalities") == ["text"], "text_only_architecture")
    rows = data.get("endpoints")
    require(type(rows) is list and len(rows) == 1, "model_endpoint_count")
    endpoint(rows[0], strict_zdr=False)
    zdr = parse(zdr_raw, ZDR_MAX)
    require(type(zdr) is list and 0 < len(zdr) <= ZDR_ROWS_MAX
            and all(type(row) is dict for row in zdr), "invalid_zdr_catalog")
    matches = [row for row in zdr if row.get("model_id") == MODEL_ID]
    require(len(matches) == 1, "strict_zdr_candidate_count")
    endpoint(matches[0], strict_zdr=True)
    return {
        "metadata": "catalog_match_only",
        "model_id": MODEL_ID,
        "endpoint_tag": TAG,
        "provider": PROVIDER,
        "public_token_prices": "zero_observed",
        "public_strict_zdr_listing": True,
        "capture_freshness_only": True,
        "generation_allowed": False,
        "account_authorization": "not_verified",
        "account_balance": "not_verified",
        "account_privacy": "not_verified",
        "byok_and_plugins": "not_verified",
        "request_cost": "not_verified",
        "capture_authenticity": "not_verified",
    }


def read_bounded(path, limit):
    """Explicit local public snapshot only, no symlink or special-file read."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= limit,
                "file_size_or_type")
        raw = stream.read(limit + 1)
        require(0 < len(raw) == info.st_size <= limit, "file_changed_or_too_large")
        return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-snapshot", required=True)
    parser.add_argument("--zdr-snapshot", required=True)
    parser.add_argument("--model-capture", required=True, type=float)
    parser.add_argument("--zdr-capture", required=True, type=float)
    args = parser.parse_args()
    try:
        result = qualify(read_bounded(args.model_snapshot, MODEL_MAX),
                         read_bounded(args.zdr_snapshot, ZDR_MAX),
                         model_capture=args.model_capture, zdr_capture=args.zdr_capture,
                         now=time.time())
    except MetadataRejected as err:
        print(json.dumps({"metadata": "blocked", "reason": str(err),
                          "generation_allowed": False, "account_authorization": "not_verified"}))
        return 2
    except (OSError, OverflowError):
        print(json.dumps({"metadata": "blocked", "reason": "snapshot_read_or_timestamp",
                          "generation_allowed": False, "account_authorization": "not_verified"}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
