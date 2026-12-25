"""Synthetic public catalog snapshots; no provider call or credentials."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

import openrouter_held_candidate_metadata_qa as q

NOW = 1_798_000_000


def snapshots():
    row = {"model_id": q.MODEL_ID, "provider_name": q.PROVIDER, "tag": q.TAG,
           "name": q.ENDPOINT_NAME, "pricing": {"prompt": "0", "completion": "0", "discount": 0},
           "native_tools": {}, "status": 0, "context_length": 1048576,
           "max_completion_tokens": 943718}
    model = {"data": {"id": q.MODEL_ID, "architecture": {
        "modality": "text->text", "input_modalities": ["text"], "output_modalities": ["text"]},
        "endpoints": [row]}}
    other = {"model_id": "unrelated/model", "provider_name": "Unrelated", "tag": "unrelated/other"}
    strict = copy.deepcopy(row)
    strict["safety_retention"] = False
    return model, {"data": [other, strict]}


def serial(value):
    return json.dumps(value, separators=(",", ":")).encode()


class MetadataQA(unittest.TestCase):
    def setUp(self):
        self.model, self.zdr = snapshots()

    def evaluate(self, model=None, zdr=None, **times):
        return q.qualify(serial(self.model) if model is None else model,
                         serial(self.zdr) if zdr is None else zdr,
                         **({"model_capture": NOW - 5, "zdr_capture": NOW - 10,
                             "now": NOW} | times))

    def test_exact_metadata_never_authorizes_generation(self):
        result = self.evaluate()
        self.assertEqual(result["metadata"], "catalog_match_only")
        self.assertEqual(result["public_token_prices"], "zero_observed")
        self.assertIs(result["public_strict_zdr_listing"], True)
        self.assertIs(result["generation_allowed"], False)
        for key in ("account_authorization", "account_balance", "account_privacy",
                    "byok_and_plugins", "request_cost", "capture_authenticity"):
            self.assertEqual(result[key], "not_verified")

    def test_invalid_freshness_or_skew(self):
        for kwargs in ({"model_capture": NOW - 301}, {"zdr_capture": NOW - 301},
                       {"model_capture": NOW + 1}, {"zdr_capture": NOW + 1},
                       {"zdr_capture": NOW - 100}, {"model_capture": True},
                       {"now": float("nan")}, {"now": float("inf")}, {"now": 10**1000}):
            with self.subTest(kwargs=str(kwargs)[:80]), self.assertRaises(q.MetadataRejected):
                self.evaluate(**kwargs)

    def test_wrong_model_provider_tag_name_or_alias_on_either_list(self):
        for field, value in (("model_id", "openrouter/free"), ("tag", "decart/other"),
                             ("provider_name", "Other"), ("name", "Decart | new revision")):
            for catalog in ("model", "zdr"):
                model, zdr = snapshots()
                row = model["data"]["endpoints"][0] if catalog == "model" else zdr["data"][1]
                row[field] = value
                with self.subTest(field=field, catalog=catalog), self.assertRaises(q.MetadataRejected):
                    self.evaluate(serial(model), serial(zdr))
        self.model["data"]["id"] = "openrouter/free"
        with self.assertRaises(q.MetadataRejected):
            self.evaluate()

    def test_wrong_modality_or_duplicate_endpoint(self):
        self.model["data"]["architecture"]["input_modalities"].append("image")
        with self.assertRaises(q.MetadataRejected):
            self.evaluate()
        self.model, self.zdr = snapshots()
        self.model["data"]["endpoints"].append(copy.deepcopy(self.model["data"]["endpoints"][0]))
        with self.assertRaises(q.MetadataRejected):
            self.evaluate()

    def test_strict_price_shape_both_lists(self):
        for bad in ({"prompt": "0.001", "completion": "0", "discount": 0},
                    {"prompt": "0", "completion": "0.00001", "discount": 0},
                    {"prompt": "dynamic", "completion": "0", "discount": 0},
                    {"prompt": "0", "completion": "0", "discount": 1},
                    {"prompt": "0", "completion": "0", "discount": False},
                    {"prompt": 0, "completion": "0", "discount": 0},
                    {"prompt": "0", "discount": 0},
                    {"prompt": "0", "completion": "0", "discount": 0, "request": "0.005"},
                    {"prompt": "0", "completion": "0", "discount": 0, "request": "0"},
                    {"prompt": "0", "completion": "0", "discount": 0, "dynamic": True}):
            for catalog in ("model", "zdr"):
                model, zdr = snapshots()
                row = model["data"]["endpoints"][0] if catalog == "model" else zdr["data"][1]
                row["pricing"] = bad
                with self.subTest(bad=bad,catalog=catalog), self.assertRaises(q.MetadataRejected):
                    self.evaluate(serial(model), serial(zdr))

    def test_strict_zdr_missing_duplicate_safety_retention(self):
        for val in (True, None, 0, "false"):
            model, zdr = snapshots()
            zdr["data"][1]["safety_retention"] = val
            with self.subTest(val=val), self.assertRaises(q.MetadataRejected):
                self.evaluate(serial(model), serial(zdr))
        del self.zdr["data"][1]["safety_retention"]
        with self.assertRaises(q.MetadataRejected):
            self.evaluate()
        self.model, self.zdr = snapshots()
        self.zdr["data"].pop()
        with self.assertRaises(q.MetadataRejected):
            self.evaluate()
        self.model, self.zdr = snapshots()
        self.zdr["data"].append(copy.deepcopy(self.zdr["data"][1]))
        with self.assertRaises(q.MetadataRejected):
            self.evaluate()
        self.model, self.zdr = snapshots()
        self.model["data"]["endpoints"][0]["safety_retention"] = True
        with self.assertRaises(q.MetadataRejected):
            self.evaluate()

    def test_native_tools_and_status_unknown_on_either_list(self):
        for field, value in (("native_tools", {"web_search": {}}), ("native_tools", []),
                             ("native_tools", None), ("status", False), ("status", 1),
                             ("status", None)):
            for catalog in ("model", "zdr"):
                model, zdr = snapshots()
                row = model["data"]["endpoints"][0] if catalog == "model" else zdr["data"][1]
                row[field] = value
                with self.subTest(field=field, catalog=catalog), self.assertRaises(q.MetadataRejected):
                    self.evaluate(serial(model), serial(zdr))

    def test_malformed_duplicate_nonfinite_or_oversize_payload(self):
        for bad in (b"", b"not-json", b'{"data":[],"data":[]}', b'{"data":{"x":NaN}}',
                    b'{"data":{"x":Infinity}}', b'{"data":{"x":1e999}}', b'{"data":"\xff"}',
                    b'{"data":{"x":{"a":1,"a":2}}}', b'{"data":{}}extra',
                    b'{"data":' + b"["*1200 + b"0" + b"]"*1200 + b"}",
                    b" "*(q.MODEL_MAX+1)):
            with self.subTest(prefix=bad[:40]), self.assertRaises(q.MetadataRejected):
                self.evaluate(model=bad)
        with self.assertRaises(q.MetadataRejected):
            self.evaluate(zdr=b" "*(q.ZDR_MAX+1))
        with self.assertRaises(q.MetadataRejected):
            self.evaluate(zdr=serial({"data": [{}]*(q.ZDR_ROWS_MAX+1)}))
        with self.assertRaises(q.MetadataRejected):
            self.evaluate(zdr=serial({"data": [None]}))

    def test_cli_no_auth_and_bounded_regular_files_only(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            model, zdr = root/"model.json", root/"zdr.json"
            model.write_bytes(serial(self.model)); zdr.write_bytes(serial(self.zdr))
            stamp = str(time.time())
            args = [sys.executable, "-B", "-I", q.__file__, "--model-snapshot", str(model),
                    "--zdr-snapshot", str(zdr), "--model-capture", stamp, "--zdr-capture", stamp]
            def run():
                p = subprocess.run(args, capture_output=True, check=False, timeout=10)
                return p, json.loads(p.stdout)
            p, data = run()
            self.assertEqual(p.returncode, 0)
            self.assertIs(data["generation_allowed"], False)
            self.assertEqual(data["account_authorization"], "not_verified")
            model.write_bytes(b'{"data":{"ignored":"private-string-not-to-print"}}')
            p, data = run()
            self.assertEqual(p.returncode, 2)
            self.assertIs(data["generation_allowed"], False)
            self.assertNotIn(b"private-string-not-to-print", p.stdout+p.stderr)
            model.unlink(); model.symlink_to(zdr)
            p, data = run()
            self.assertEqual(p.returncode, 2)
            model.unlink(); model.mkdir()
            p, data = run()
            self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
