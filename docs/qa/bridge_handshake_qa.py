"""Contract prototype for the optional Luna bridge (no transport, no production).
The caller must authenticate the peer and use an encrypted channel BEFORE decoding.
This prototype only checks a read-only health handshake; no actions or user data.
Run: python3 bridge_handshake_qa.py
"""
import json
from pathlib import Path
import re
import secrets
from threading import Barrier, Lock
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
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


def reject_non_json_number(_):
    raise InvalidHandshake("non-JSON number")


def decode(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise InvalidHandshake("invalid size")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                           parse_constant=reject_non_json_number)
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


def has_role(value):
    return isinstance(value, str) and value in ROLES


def respond(raw, *, local_role, authenticated_peer_role):
    data = decode(raw)
    check_fields(data, {"v", "kind", "role", "nonce"}, "hello")
    if (not has_role(local_role) or not has_role(authenticated_peer_role)
            or local_role == authenticated_peer_role
            or data["role"] != authenticated_peer_role):
        raise InvalidHandshake("peer identity mismatch")
    return encode(dict(v=VERSION, kind="health", role=local_role,
                       nonce=data["nonce"], capabilities=["health.read"]))


def accept(raw, *, expected_nonce, authenticated_peer_role, local_role):
    data = decode(raw)
    check_fields(data, {"v", "kind", "role", "nonce", "capabilities"}, "health")
    if (not has_role(local_role) or not has_role(authenticated_peer_role)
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
    """One challenge per connection, consumed atomically and bounded by local time."""
    def __init__(self, role, *, clock=monotonic):
        self.role = role
        self.pending = None
        self.deadline = None
        self._clock = clock
        self._lock = Lock()

    def begin(self):
        with self._lock:
            now = self._clock()
            if self.pending is not None and now < self.deadline:
                raise InvalidHandshake("challenge already outstanding")
            self.pending, raw = request(self.role)
            self.deadline = now + 10
            return self.pending, raw

    def cancel(self, challenge):
        with self._lock:
            if self.pending is not None and challenge == self.pending:
                self.pending = self.deadline = None

    def finish(self, raw, *, challenge, authenticated_peer_role):
        with self._lock:
            nonce, deadline = self.pending, self.deadline
            if nonce is None or challenge != nonce:
                raise InvalidHandshake("no outstanding challenge for this callback")
            self.pending = self.deadline = None
            if self._clock() >= deadline:
                raise InvalidHandshake("challenge expired")
            return accept(raw, expected_nonce=nonce, local_role=self.role,
                          authenticated_peer_role=authenticated_peer_role)


class BridgeContractTests(unittest.TestCase):
    def setUp(self):
        self.client = Exchange("android")
        self.challenge, self.hello = self.client.begin()
        self.reply = respond(self.hello, local_role="termux",
                             authenticated_peer_role="android")

    def finish(self, raw=None, peer="termux"):
        return self.client.finish(self.reply if raw is None else raw,
                                  challenge=self.challenge, authenticated_peer_role=peer)

    def test_expired_response_rejected_at_deadline(self):
        now = [0]
        client = Exchange("android", clock=lambda: now[0])
        challenge, hello = client.begin()
        reply = respond(hello, local_role="termux", authenticated_peer_role="android")
        now[0] = 10
        with self.assertRaisesRegex(InvalidHandshake, "expired"):
            client.finish(reply, challenge=challenge, authenticated_peer_role="termux")
        client.begin()

    def test_expired_attempt_cannot_consume_replacement(self):
        now = [0]
        client = Exchange("android", clock=lambda: now[0])
        expired, old_hello = client.begin()
        now[0] = 10
        current, new_hello = client.begin()
        client.cancel(expired)
        old_reply = respond(old_hello, local_role="termux", authenticated_peer_role="android")
        with self.assertRaises(InvalidHandshake):
            client.finish(old_reply, challenge=expired, authenticated_peer_role="termux")
        new_reply = respond(new_hello, local_role="termux", authenticated_peer_role="android")
        self.assertEqual(client.finish(new_reply, challenge=current, authenticated_peer_role="termux"),
                         {"health.read"})

    def test_concurrent_response_consumed_once(self):
        ready = Barrier(2)

        def consumer():
            ready.wait(timeout=2)
            try:
                self.finish()
            except InvalidHandshake:
                return False
            return True

        with ThreadPoolExecutor(2) as pool:
            results = [pool.submit(consumer) for _ in range(2)]
            self.assertCountEqual([r.result(timeout=3) for r in results], [True, False])

    def test_shared_interoperability_vectors(self):
        path = Path(__file__).with_name("bridge_handshake_v1_vectors.json")
        vectors = json.loads(path.read_text(encoding="utf-8"))
        self.assertCountEqual([v["initiator"] for v in vectors], ["android", "termux"])
        for vector in vectors:
            with self.subTest(initiator=vector["initiator"]):
                initiator, responder = vector["initiator"], vector["responder"]
                self.assertEqual(decode(respond(encode(vector["hello"]), local_role=responder,
                                                authenticated_peer_role=initiator)), vector["reply"])
                self.assertEqual(accept(encode(vector["reply"]), expected_nonce=vector["hello"]["nonce"],
                                        local_role=initiator, authenticated_peer_role=responder),
                                 {"health.read"})

    def test_shared_interoperability_rejections(self):
        path = Path(__file__).with_name("bridge_handshake_v1_vectors.json")
        vectors = json.loads(path.read_text(encoding="utf-8"))
        for vector in vectors:
            initiator = vector["initiator"]
            nonce = vector["hello"]["nonce"]
            for peer in vector["rejected_peer_roles"]:
                with self.subTest(initiator=initiator, peer=peer), self.assertRaises(InvalidHandshake):
                    accept(encode(vector["reply"]), expected_nonce=nonce,
                           local_role=initiator, authenticated_peer_role=peer)
            for index, reply in enumerate(vector["rejected_replies"]):
                with self.subTest(initiator=initiator, reply=index), self.assertRaises(InvalidHandshake):
                    accept(encode(reply), expected_nonce=nonce, local_role=initiator,
                           authenticated_peer_role=vector["responder"])

    def test_roundtrip(self):
        self.assertEqual(self.finish(), {"health.read"})

    def test_replay_rejected_after_accept(self):
        self.finish()
        with self.assertRaises(InvalidHandshake):
            self.finish()

    def test_old_reply_rejected_after_reconnect(self):
        self.client.cancel(self.challenge)
        challenge, hello = self.client.begin()
        self.client.cancel(self.challenge)
        with self.assertRaises(InvalidHandshake):
            self.finish()
        reply = respond(hello, local_role="termux", authenticated_peer_role="android")
        self.assertEqual(self.client.finish(reply, challenge=challenge, authenticated_peer_role="termux"),
                         {"health.read"})

    def test_unauthenticated_peer(self):
        with self.assertRaises(InvalidHandshake):
            self.finish(peer=None)

    def test_malformed_authenticated_identity_is_protocol_error(self):
        for role in ([], {}, True):
            with self.subTest(role=role):
                with self.assertRaises(InvalidHandshake):
                    respond(self.hello, local_role="termux", authenticated_peer_role=role)
                with self.assertRaises(InvalidHandshake):
                    accept(self.reply, expected_nonce=self.challenge, local_role="android",
                           authenticated_peer_role=role)

    def test_non_json_numeric_constants_rejected(self):
        for value in (b"NaN", b"Infinity", b"-Infinity"):
            with self.subTest(value=value), self.assertRaises(InvalidHandshake):
                decode(b'{"v":' + value + b"}")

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

    def test_wire_byte_limit_includes_json_whitespace(self):
        padded = self.reply.ljust(MAX_BYTES, b" ")
        with self.assertRaises(InvalidHandshake):
            decode(padded + b" ")
        self.assertEqual(self.finish(padded), frozenset({"health.read"}))

    def test_responder_enforces_same_wire_byte_limit(self):
        padded = self.hello.ljust(MAX_BYTES, b" ")
        with self.assertRaises(InvalidHandshake):
            respond(padded + b" ", local_role="termux", authenticated_peer_role="android")
        reply = respond(padded, local_role="termux", authenticated_peer_role="android")
        self.assertEqual(self.finish(reply), {"health.read"})

    def test_failed_response_consumes_challenge(self):
        with self.assertRaises(InvalidHandshake):
            self.finish(b"{}")
        with self.assertRaises(InvalidHandshake):
            self.finish()

    def test_cancel_does_not_accept_late_response(self):
        self.client.cancel(self.challenge)
        with self.assertRaises(InvalidHandshake):
            self.finish()

    def test_late_cancellation_leaves_replacement_pending(self):
        self.client.cancel(self.challenge)
        replacement, hello = self.client.begin()
        reply = respond(hello, local_role="termux", authenticated_peer_role="android")
        self.client.cancel(self.challenge)
        self.assertEqual(
            self.client.finish(reply, challenge=replacement, authenticated_peer_role="termux"),
            {"health.read"},
        )

    def test_two_pending_challenges_rejected(self):
        with self.assertRaises(InvalidHandshake):
            self.client.begin()
        self.assertEqual(self.finish(), {"health.read"})

    def test_request_rejects_mismatched_identity(self):
        with self.assertRaises(InvalidHandshake):
            respond(self.hello, local_role="termux", authenticated_peer_role="termux")

    def test_reverse_direction(self):
        client = Exchange("termux")
        challenge, hello = client.begin()
        reply = respond(hello, local_role="android", authenticated_peer_role="termux")
        self.assertEqual(client.finish(reply, challenge=challenge, authenticated_peer_role="android"),
                         {"health.read"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
