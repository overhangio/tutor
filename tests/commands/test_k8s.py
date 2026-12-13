import typing as t
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from tests.helpers import PluginsTestCase, caddy_output, fixture, temporary_root
from tutor import config as tutor_config
from tutor import serialize
from tutor.commands import k8s
from tutor.commands.k8s import K8sTaskRunner
from tutor.exceptions import TutorError

from .base import TestCommandMixin


class K8sTests(unittest.TestCase, TestCommandMixin):
    def test_k8s_help(self) -> None:
        result = self.invoke(["k8s", "--help"])
        self.assertIsNone(result.exception)
        self.assertEqual(0, result.exit_code)

    @patch("tutor.utils.check_kubectl")
    def test_https_certificates(self, _check_kubectl: object) -> None:
        with temporary_root() as root:
            self.invoke_in_root(root, ["config", "save", "--set=ENABLE_HTTPS=true"])
            output = caddy_output(fixture("caddy/adapted-tutor.json"))
            with patch("tutor.utils.check_output", return_value=output.encode()) as run:
                result = self.invoke_in_root(root, ["k8s", "https-certificates"])
            self.assertIsNone(result.exception)
            self.assertEqual(0, result.exit_code)
            self.assertIn("missing (will be requested)", result.output)
            self.assertEqual(
                (
                    "kubectl",
                    "exec",
                    "--namespace",
                    "openedx",
                    "deployment/caddy",
                    "--container=caddy",
                    "--",
                    "sh",
                    "-c",
                ),
                run.call_args.args[:-1],
            )
            self.assertEqual({"hidden": run.call_args.args[-1]}, run.call_args.kwargs)

            # Caddy is not running
            with patch("tutor.utils.check_output", side_effect=TutorError("failed")):
                result = self.invoke_in_root(root, ["k8s", "https-certificates"])
            self.assertEqual(1, result.exit_code)
            self.assertIn("tutor k8s start caddy", str(result.exception))

    def test_run_task_escapes_dollar_signs(self) -> None:
        jobs = serialize.dumps(
            {
                "kind": "Job",
                "metadata": {"name": "lms-job"},
                "spec": {"template": {"spec": {"containers": [{"name": "lms"}]}}},
            }
        )
        applied: list[t.Any] = []

        def kubectl(*args: str) -> None:
            with open(args[-1], encoding="utf-8") as job_file:
                applied.append(serialize.load(job_file.read()))

        k8s_clients = MagicMock()
        k8s_clients.batch_api.list_namespaced_job.return_value.items = [
            MagicMock(status=MagicMock(active=0, succeeded=1))
        ]
        with temporary_root() as root:
            self.invoke_in_root(root, ["config", "save"])
            runner = K8sTaskRunner(root, tutor_config.load(root))
            with (
                patch.object(runner, "active_job_names", return_value=[]),
                patch("tutor.utils.check_output", return_value=jobs.encode()),
                patch("tutor.utils.kubectl", side_effect=kubectl),
                patch(
                    "tutor.commands.k8s.K8sClients.instance", return_value=k8s_clients
                ),
            ):
                runner.run_task("lms", "echo '$(HOME) $$ $1'")

        # Kubernetes turns "$$" into "$" and leaves "$(HOME)" unexpanded
        self.assertEqual(
            ["sh", "-e", "-c", "echo '$$(HOME) $$$$ $$1'"],
            applied[0]["spec"]["template"]["spec"]["containers"][0]["args"],
        )


class WaitForPodRunningTests(unittest.TestCase):
    @staticmethod
    def pod(phase: str, deleting: bool = False) -> SimpleNamespace:
        return SimpleNamespace(
            status=SimpleNamespace(phase=phase),
            metadata=SimpleNamespace(deletion_timestamp="now" if deleting else None),
        )

    def wait(self, *pod_lists: list[SimpleNamespace], timeout: int = 600) -> Mock:
        core_api = Mock()
        core_api.list_namespaced_pod.side_effect = [
            SimpleNamespace(items=pods) for pods in pod_lists
        ]
        with (
            patch.object(
                k8s.K8sClients, "instance", return_value=Mock(core_api=core_api)
            ),
            patch.object(k8s, "sleep"),
        ):
            k8s.wait_for_pod_running({"K8S_NAMESPACE": "openedx"}, "lms", timeout)
        return core_api

    def test_returns_once_a_pod_is_running(self) -> None:
        core_api = self.wait([], [self.pod("Pending")], [self.pod("Running")])
        self.assertEqual(3, core_api.list_namespaced_pod.call_count)
        core_api.list_namespaced_pod.assert_called_with(
            namespace="openedx", label_selector="app.kubernetes.io/name=lms"
        )

    def test_ignores_terminating_pods(self) -> None:
        core_api = self.wait(
            [self.pod("Running", deleting=True)],
            [self.pod("Running", deleting=True), self.pod("Running")],
        )
        self.assertEqual(2, core_api.list_namespaced_pod.call_count)

    def test_times_out(self) -> None:
        with self.assertRaises(TutorError):
            self.wait([self.pod("Pending")], [self.pod("Pending")], timeout=4)


class DoJobWaitTests(PluginsTestCase, TestCommandMixin):
    def waited_deployments(self, *job: str) -> dict[str, int]:
        """
        Run `tutor k8s do JOB` and return the timeout of each deployment it waited for.
        """
        with temporary_root() as root:
            self.invoke_in_root(root, ["config", "save"])
            with (
                patch.object(k8s, "wait_for_deployment_ready") as wait,
                patch.object(k8s.K8sTaskRunner, "run_task", return_value=0),
            ):
                result = self.invoke_in_root(
                    root, ["--ignore-plugin-errors", "k8s", "do", *job]
                )
        self.assertIsNone(result.exception, result.output)
        return {
            call.args[1]: call.kwargs.get("timeout", 600)
            for call in wait.call_args_list
        }

    def test_init_does_not_wait_for_lms_and_cms(self) -> None:
        # Their readiness probe needs the database user created by init
        waited = self.waited_deployments("init")
        self.assertEqual(["caddy", "meilisearch", "mysql", "mongodb"], list(waited))
        self.assertEqual(600, waited["caddy"])
        for name in ["meilisearch", "mysql", "mongodb"]:
            self.assertEqual(k8s.DATABASE_STARTUP_TIMEOUT, waited[name])

    def test_other_jobs_wait_for_lms_and_cms(self) -> None:
        waited = self.waited_deployments("print-edx-platform-setting", "SECRET_KEY")
        self.assertEqual(
            ["caddy", "meilisearch", "mysql", "mongodb", "lms", "cms"], list(waited)
        )
        self.assertEqual(600, waited["lms"])
        self.assertEqual(600, waited["cms"])
