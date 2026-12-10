import io
import os
import sys
import textwrap
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


WORKFLOW = Path(__file__).parent / ".github" / "workflows" / "luna-oracle-launch.yml"
VOLUME = "ocid1.bootvolume.oc1.example.verified-fixture"
OTHER_VOLUME = "ocid1.bootvolume.oc1.example.other-fixture"


def response(*items):
    return SimpleNamespace(data=list(items))


class OracleLaunchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, block = WORKFLOW.read_text(encoding="utf-8").split("python - <<'PY'\n", 1)
        script, _ = block.rsplit("\n          PY", 1)
        cls.script = compile(textwrap.dedent(script), str(WORKFLOW), "exec")

    def setUp(self):
        domain = SimpleNamespace(name="fixture-domain")
        region = SimpleNamespace(is_home_region=True, region_name="fixture-region")
        volume = SimpleNamespace(
            id=VOLUME, lifecycle_state="AVAILABLE", size_in_gbs=47,
            availability_domain=domain.name, image_id="fixture-image",
            time_created=datetime(2026, 9, 18),
        )
        subnet = SimpleNamespace(
            id="fixture-subnet", lifecycle_state="AVAILABLE",
            prohibit_public_ip_on_vnic=False, availability_domain=None,
            route_table_id="fixture-route-table",
        )
        network = SimpleNamespace(id="fixture-vcn", lifecycle_state="AVAILABLE", display_name="Luna")
        route = SimpleNamespace(destination="0.0.0.0/0", network_entity_id="fixture-internetgateway")
        shape = SimpleNamespace(shape="VM.Standard.A1.Flex")
        self.launch = Mock(return_value=SimpleNamespace(data=SimpleNamespace(lifecycle_state="PROVISIONING")))
        self.identity = Mock(return_value=SimpleNamespace(
            list_region_subscriptions=Mock(return_value=response(region)),
            list_compartments=Mock(return_value=response()),
            list_availability_domains=Mock(return_value=response(domain)),
        ))
        self.oci = SimpleNamespace(
            identity=SimpleNamespace(IdentityClient=self.identity),
            core=SimpleNamespace(
                ComputeClient=Mock(return_value=SimpleNamespace(
                    list_instances=Mock(return_value=response()),
                    list_image_shape_compatibility_entries=Mock(return_value=response(shape)),
                    launch_instance=self.launch,
                )),
                BlockstorageClient=Mock(return_value=SimpleNamespace(
                    list_boot_volumes=Mock(return_value=response(volume)),
                    list_volumes=Mock(return_value=response()),
                )),
                VirtualNetworkClient=Mock(return_value=SimpleNamespace(
                    list_vcns=Mock(return_value=response(network)),
                    list_subnets=Mock(return_value=response(subnet)),
                    get_route_table=Mock(return_value=SimpleNamespace(data=SimpleNamespace(route_rules=[route]))),
                )),
                models=SimpleNamespace(
                    LaunchInstanceDetails=SimpleNamespace,
                    LaunchInstanceShapeConfigDetails=SimpleNamespace,
                    InstanceSourceViaBootVolumeDetails=SimpleNamespace,
                    CreateVnicDetails=SimpleNamespace,
                ),
            ),
            pagination=SimpleNamespace(list_call_get_all_results=lambda fn, *args, **kwargs: fn(*args, **kwargs)),
            limits=SimpleNamespace(LimitsClient=Mock(return_value=SimpleNamespace(
                get_resource_availability=Mock(return_value=SimpleNamespace(data=SimpleNamespace(available=12))),
            ))),
            retry=SimpleNamespace(NoneRetryStrategy=object),
            exceptions=SimpleNamespace(ServiceError=type("ServiceError", (Exception,), {})),
        )

    def run_workflow(self, launch, verified=""):
        env = {
            "OCI_CONFIG": "[DEFAULT]\ntenancy = fixture-tenancy\nregion = fixture-region\n",
            "OCI_PRIVATE_KEY": "fixture",
            "LUNA_LAUNCH": launch,
            "LUNA_VERIFIED_BOOT_VOLUME_OCID": verified,
        }
        output = io.StringIO()
        exit_code = 0
        with patch.dict(os.environ, env, clear=True), patch.dict(sys.modules, {"oci": self.oci}):
            with redirect_stdout(output):
                try:
                    exec(self.script, {})
                except SystemExit as exc:
                    exit_code = exc.code
        self.assertNotIn(VOLUME, output.getvalue())
        self.assertNotIn(OTHER_VOLUME, output.getvalue())
        return exit_code, output.getvalue()

    def test_missing_identity_stops_before_using_oci(self):
        exit_code, _ = self.run_workflow("true")
        self.assertIn("falta la identidad verificada", exit_code)
        self.identity.assert_not_called()
        self.launch.assert_not_called()

    def test_different_identity_stops_before_launch(self):
        exit_code, output = self.run_workflow("true", OTHER_VOLUME)
        self.assertEqual(exit_code, 1)
        self.assertIn("no coincide", output)
        self.launch.assert_not_called()

    def test_read_only_preflight_works_without_verified_identity(self):
        exit_code, output = self.run_workflow("false")
        self.assertEqual(exit_code, 0)
        self.assertIn("PREVIA COMPLETA", output)
        self.launch.assert_not_called()

    def test_real_mode_passes_only_the_verified_volume_to_mocked_launch(self):
        exit_code, _ = self.run_workflow("true", VOLUME)
        self.assertEqual(exit_code, 0)
        self.launch.assert_called_once()
        details = self.launch.call_args.args[0]
        self.assertEqual(details.source_details.boot_volume_id, VOLUME)
