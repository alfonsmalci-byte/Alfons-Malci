"""Contract prototype for the optional Luna bridge (no transport, no production).
The caller must authenticate the peer and use an encrypted channel BEFORE decoding.
This prototype only checks a read-only health handshake; no actions or user data.
Run: python3 bridge_handshake_qa.py
"""
import json
import re
import secrets
import unittest

VERSION = 1
MAX_BYTES = 2048
ROLES = frozenset(("android", "termux"))
CAPABILITIES = frozenset(("health.read",))
NONCE = re.compile(r"[0-9a-f]{64}", re.ASCII)


class InvalidHandshake(ValueError):
    pass


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise InvalidHandshake("duplicate field")
        result[key] = value
    return result


def decode(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise InvalidHandshake("invalid size")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (ValueError, RecursionError) as exc:
        raise InvalidHandshake("malformed message") from exc
    if not isinstance(value, dict):
        raise InvalidHandshake("expected object")
    return value


def check_fields(value, expected, kind):
    if set(value) != expected or type(value["v"]) is not int:
        raise InvalidHandshake("unexpected fields")
    if value["v"] != VERSION or value["kind"] != kind:
        raise InvalidHandshake("incompatible protocol")
    if not isinstance(value["nonce"], str) or not NONCE.fullmatch(value["nonce"]):
        raise InvalidHandshake("invalid challenge")
    if not isinstance(value["role"], str) or value["role"] not in ROLES:
        raise InvalidHandshake("invalid role")


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode()


def request(role):
    if not isinstance(role, str) or role not in ROLES:
        raise InvalidHandshake("invalid local role")
    nonce = secrets.token_hex(32)
    return nonce, encode(dict(v=VERSION, kind="hello", role=role, nonce=nonce))


def respond(raw, *, local_role, authenticated_peer_role):
    data = decode(raw)
    check_fields(data, {"v", "kind", "role", "nonce"}, "hello")
    if (local_role not in ROLES or authenticated_peer_role not in ROLES
            or local_role == authenticated_peer_role
            or data["role"] != authenticated_peer_role):
        raise InvalidHandshake("peer identity mismatch")
    return encode(dict(v=VERSION, kind="health", role=local_role,
                       nonce=data["nonce"], capabilities=["health.read"]))


def accept(raw, *, expected_nonce, authenticated_peer_role, local_role):
    data = decode(raw)
    check_fields(data, {"v", "kind", "role", "nonce", "capabilities"}, "health")
    if (local_role not in ROLES or authenticated_peer_role not in ROLES
            or local_role == authenticated_peer_role
            or data["role"] != authenticated_peer_role):
        raise InvalidHandshake("peer identity mismatch")
    if data["nonce"] != expected_nonce:
        raise InvalidHandshake("response does not match challenge")
    caps = data["capabilities"]
    if (not isinstance(caps, list) or not all(isinstance(x, str) for x in caps)
            or len(caps) != len(set(caps)) or set(caps) != CAPABILITIES):
        raise InvalidHandshake("unexpected capabilities")
    return frozenset(caps)


class Exchange:
    """One local outstanding challenge. Cancel on timeout, disconnect or failure."""
    def __init__(self, role):
        self.role = role
        self.pending = None

    def begin(self):
        if self.pending is not None:
            raise InvalidHandshake("challenge already outstanding")
        self.pending, raw = request(self.role)
        return raw

    def cancel(self):
        self.pending = None

    def finish(self, raw, *, authenticated_peer_role):
        nonce = self.pending
        self.cancel()
        if nonce is None:
            raise InvalidHandshake("no outstanding challenge")
        return accept(raw, expected_nonce=nonce, local_role=self.role,
                      authenticated_peer_role=authenticated_peer_role)


class BridgeContractTests(unittest.TestCase):
    def setUp(self):
        self.client = Exchange("android")
        self.hello = self.client.begin()
        self.reply = respond(self.hello, local_role="termux",
                             authenticated_peer_role="android")

    def finish(self, raw=None, peer="termux"):
        return self.client.finish(self.reply if raw is None else raw,
                                  authenticated_peer_role=peer)

    def test_roundtrip(self):
        self.assertEqual(self.finish(), {"health.read"})

    def test_replay_rejected_after_accept(self):
        self.finish()
        with self.assertRaises(InvalidHandshake):
            self.finish()

    def test_old_reply_rejected_after_reconnect(self):
        self.client.cancel()
        self.client.begin()
        with self.assertRaises(InvalidHandshake):
            self.finish()

    def test_unauthenticated_peer(self):
        with self.assertRaises(InvalidHandshake):
            self.finish(peer=None)

    def test_same_role_rejected(self):
        with self.assertRaises(InvalidHandshake):
            self.finish(peer="android")

    def test_version_rejected(self):
        data = decode(self.reply)
        for version in (2, True, 1.0):
            with self.subTest(version=version):
                data["v"] = version
                with self.assertRaises(InvalidHandshake):
                    accept(encode(data), expected_nonce=self.client.pending,
                           local_role="android", authenticated_peer_role="termux")

    def test_secret_and_memory_fields_rejected(self):
        data = decode(self.reply)
        for field in ("token", "history", "memory", "password"):
            with self.subTest(field=field):
                with self.assertRaises(InvalidHandshake):
                    accept(encode(dict(data, **{field: "synthetic"})),
                           expected_nonce=self.client.pending, local_role="android",
                           authenticated_peer_role="termux")

    def test_unknown_action_rejected(self):
        data = decode(self.reply)
        data["capabilities"].append("execute")
        with self.assertRaises(InvalidHandshake):
            self.finish(encode(data))

    def test_duplicate_fields_rejected(self):
        with self.assertRaises(InvalidHandshake):
            self.finish(self.reply[:-1] + b',"v":1}')

    def test_oversize_malformed_rejected(self):
        for raw in (b"x" * (MAX_BYTES + 1), b"\xff", b"[]", b"{"):
            with self.subTest(raw=raw[:12]):
                with self.assertRaises(InvalidHandshake):
                    decode(raw)

    def test_failed_response_consumes_challenge(self):
        with self.assertRaises(InvalidHandshake):
            self.finish(b"{}")
        with self.assertRaises(InvalidHandshake):
            self.finish()

    def test_cancel_does_not_accept_late_response(self):
        self.client.cancel()
        with self.assertRaises(InvalidHandshake):
            self.finish()

    def test_two_pending_challenges_rejected(self):
        with self.assertRaises(InvalidHandshake):
            self.client.begin()
        self.assertEqual(self.finish(), {"health.read"})

    def test_request_rejects_mismatched_identity(self):
        with self.assertRaises(InvalidHandshake):
            respond(self.hello, local_role="termux", authenticated_peer_role="termux")

    def test_reverse_direction(self):
        client = Exchange("termux")
        hello = client.begin()
        reply = respond(hello, local_role="android", authenticated_peer_role="termux")
        self.assertEqual(client.finish(reply, authenticated_peer_role="android"),
                         {"health.read"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
