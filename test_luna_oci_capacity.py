"""Exercise the actual capacity-only workflow code with no OCI access."""
import contextlib
import io
from pathlib import Path
import sys
import textwrap
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch


class ServiceError(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code


def check_capacity(micro, a1):
    yml = Path(__file__).with_name(".github") / "workflows" / "luna-oracle-check.yml"
    step = yml.read_text(encoding="utf-8").split(
        "      - name: Query OCI physical capacity without launching or reserving", 1
    )[1]
    src = textwrap.dedent(step.split("          python - <<'PY'\n", 1)[1].split("\n          PY", 1)[0])
    calls = []

    def report(request, **_):
        calls.append(request)
        filt, = request.shape_availabilities
        is_a1 = filt.instance_shape == "VM.Standard.A1.Flex"
        value = a1 if is_a1 else micro
        if isinstance(value, Exception):
            raise value
        kind, count = value
        item = NS(instance_shape=filt.instance_shape,
                  instance_shape_config=getattr(filt, "instance_shape_config", None),
                  availability_status=kind, available_count=count)
        return NS(data=NS(shape_availabilities=[item]))

    fake_oci = NS(
        identity=NS(IdentityClient=lambda _: NS(
            list_region_subscriptions=lambda *a, **k: NS(data=[NS(is_home_region=True, region_name="eu-milan-1")]),
            list_availability_domains=lambda *a, **k: NS(data=[NS(name="TEST-MILAN-1")]))),
        core=NS(ComputeClient=lambda _: NS(create_compute_capacity_report=report),
                models=NS(CreateComputeCapacityReportDetails=NS,
                          CreateCapacityReportShapeAvailabilityDetails=NS, CapacityReportInstanceShapeConfig=NS)),
        retry=NS(NoneRetryStrategy=object), exceptions=NS(ServiceError=ServiceError))
    out = io.StringIO()
    env = {"__name__": "capacity_test"}
    stopped = None
    with patch.dict(sys.modules, {"oci": fake_oci}), contextlib.redirect_stdout(out):
        exec(compile(src, str(yml), "exec"), env)
        try:
            env["comprobar"]({"tenancy": "test-tenancy", "region": "eu-milan-1"})
        except SystemExit as exc:
            stopped = exc.code
    return out.getvalue(), stopped, calls


class CapacityProbeTest(unittest.TestCase):
    def test_require_positive_integer_capacity(self):
        for count in (None, 0, -1, True, "2", 1.5):
            with self.subTest(count=count):
                output, stopped, calls = check_capacity(("AVAILABLE", count), ("AVAILABLE", count))
                self.assertEqual(len(calls), 2)
                self.assertIn("CAPACIDAD 1 micro INCONCLUSIVE", output)
                self.assertIn("CAPACIDAD 1 a1 INCONCLUSIVE", output)
                self.assertIsNotNone(stopped)
        output, stopped, calls = check_capacity(("OUT_OF_HOST_CAPACITY", None), ("AVAILABLE", 1))
        self.assertIn("CAPACIDAD 1 micro OUT_OF_HOST_CAPACITY", output)
        self.assertIn("CAPACIDAD 1 a1 AVAILABLE", output)
        self.assertIsNone(stopped)
        cfg = calls[1].shape_availabilities[0].instance_shape_config
        self.assertEqual((cfg.ocpus, cfg.memory_in_gbs), (2, 12))

    def test_error_codes_do_not_leak_details_or_imply_capacity(self):
        output, stopped, calls = check_capacity(
            ServiceError(404, "NotAuthorizedOrNotFound"),
            ServiceError(404, "arbitrary provider text: do not log"),
        )
        self.assertEqual(len(calls), 2)
        self.assertIn("404 NotAuthorizedOrNotFound", output)
        self.assertIn("404 UNCLASSIFIED", output)
        self.assertNotIn("arbitrary provider text", output)
        self.assertNotIn("INCONCLUSIVE", output)
        self.assertIsNotNone(stopped)


if __name__ == "__main__":
    unittest.main()
