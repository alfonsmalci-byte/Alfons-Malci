"""Run the IAM-only workflow step with a synthetic OCI client."""

import io
import os
import sys
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch


class ServiceError(Exception):
    status = 404


class IamTests(unittest.TestCase):
    def ejecutar(self, policies):
        workflow = Path(__file__).with_name(".github") / "workflows" / "luna-oracle-check.yml"
        step = workflow.read_text().split("      - name: Check OCI IAM visibility for capacity report", 1)[1]
        script = textwrap.dedent(step.split("          python - <<'PY'\n", 1)[1].split("\n          PY", 1)[0])
        membership = Mock(return_value=NS(data=[NS(group_id="group-fixture")]))
        clientes = NS(list_user_group_memberships=membership, list_policies=policies)
        no_retry = object()
        oci = NS(
            identity=NS(IdentityClient=Mock(return_value=clientes)),
            config=NS(validate_config=Mock()),
            pagination=NS(list_call_get_all_results=lambda fn, *a, **kw: fn(*a, **kw)),
            retry=NS(NoneRetryStrategy=lambda: no_retry),
            exceptions=NS(ServiceError=ServiceError),
        )
        env = {
            "OCI_CONFIG": "[DEFAULT]\ntenancy = tenancy-fixture\nuser = user-fixture\n",
            "OCI_PRIVATE_KEY": "fixture-privado",
        }
        stdout = io.StringIO()
        error = None
        with patch.dict(os.environ, env, clear=True), patch.dict(sys.modules, {"oci": oci}), redirect_stdout(stdout):
            try:
                exec(compile(script, str(workflow), "exec"), {})
            except SystemExit as exc:
                error = exc.code
        membership.assert_called_once_with(
            compartment_id="tenancy-fixture", user_id="user-fixture", retry_strategy=no_retry
        )
        policies.assert_called_once_with(compartment_id="tenancy-fixture", retry_strategy=no_retry)
        output = stdout.getvalue() + str(error or "")
        for privado in ("fixture-privado", "tenancy-fixture", "user-fixture", "group-fixture", "grupo-interno"):
            self.assertNotIn(privado, output)
        return error, output

    def test_politica_visible_no_confirma_permiso_ni_capacidad(self):
        error, output = self.ejecutar(Mock(return_value=NS(data=[
            NS(lifecycle_state="ACTIVE", statements=["Allow group grupo-interno to use compute-capacity-reports"]),
            NS(lifecycle_state="DELETED", statements=["Allow group grupo-interno to manage all-resources"]),
        ])))
        self.assertIsNone(error)
        self.assertIn("POLÍTICAS CON TÉRMINOS RELEVANTES 1", output)
        self.assertIn("NO DETERMINADOS", output)

    def test_404_no_muestra_el_mensaje_del_servicio(self):
        error, output = self.ejecutar(Mock(side_effect=ServiceError("grupo-interno")))
        self.assertEqual(error, "Visibilidad de IAM parcial")
        self.assertIn("POLÍTICAS RAÍZ HTTP 404", output)
        self.assertIn("NO DETERMINADOS", output)
