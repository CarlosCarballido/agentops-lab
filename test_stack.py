"""Launcher tests. No Docker daemon, downloads or model calls."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import stack


class StackLauncher(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.addCleanup(os.chdir, Path.cwd())
        self.enterContext(patch.object(stack, "ROOT", root))
        self.enterContext(patch.object(stack, "LOCAL", root / ".local"))
        self.enterContext(patch("builtins.print"))

    def test_check_does_not_start_services(self):
        with patch("sys.argv", ["stack.py", "--check"]), patch.object(stack,"command") as cmd, \
                patch.object(stack,"model_names",return_value={"embeddinggemma:latest","qwen3:14b"}):
            cmd.side_effect = ["", "[]"]
            stack.main()
            self.assertEqual(len(cmd.call_args_list), 2)
            self.assertFalse(stack.LOCAL.exists())

    def test_another_compose_project_is_preserved(self):
        other = [{"Name":"agentops-lab","ConfigFiles":str(stack.ROOT/"other"/"compose.yaml")}]
        with patch.object(stack,"command",side_effect=["",json.dumps(other)]), \
                self.assertRaisesRegex(RuntimeError, "Another Compose"):
            stack.preflight()

    def test_only_missing_model_is_pulled(self):
        with patch.object(stack,"model_names",return_value={"qwen3:14b"}), \
                patch.object(stack,"command") as cmd, \
                patch.object(stack.rag,"http",return_value={"embeddings":[[0.4,0.6]]}):
            stack.prepare_models()
            cmd.assert_called_once_with(["ollama","pull","embeddinggemma:latest"],env=stack.OLLAMA_ENV)

    def test_no_embedding_stops_setup(self):
        with patch.object(stack,"model_names",return_value={"qwen3:14b","embeddinggemma:latest"}), \
                patch.object(stack.rag,"http",return_value={"embeddings":[]}), \
                self.assertRaisesRegex(RuntimeError,"vector"):
            stack.prepare_models()

    def test_failed_evaluation_runs_browser_and_reports_failure(self):
        with patch("sys.argv", ["stack.py","--evaluate","--browser"]), \
                patch.object(stack,"preflight"), patch.object(stack,"browser_check") as browser, \
                patch.object(stack,"command",side_effect=[None,None,subprocess.CalledProcessError(1,"evaluation")]), \
                self.assertRaisesRegex(RuntimeError,"evaluación"):
            stack.main()
        browser.assert_called_once()
        self.assertNotEqual(json.loads((stack.LOCAL/"validacion.json").read_text("utf8"))["status"],"passed")

    def test_full_sequence(self):
        with patch("sys.argv", ["stack.py","--prepare","--evaluate","--browser"]), \
                patch.object(stack,"preflight") as preflight, patch.object(stack,"browser_check") as browser, \
                patch.object(stack,"command") as cmd:
            stack.main()
        preflight.assert_called_once_with(True)
        self.assertEqual([call.args[0][-1] for call in cmd.call_args_list],
                         ["--build","stack_check.py","evaluate_lab.py"])
        browser.assert_called_once()
        status=json.loads((stack.LOCAL/"validacion.json").read_text("utf8"))
        self.assertTrue(status["evaluation"] and status["browser"] and status["status"]=="passed")
