"""门禁的故障注入与集成测试，仅使用开发集。"""
import copy
from contextlib import redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import ci
from run import agent, check, gate, main, read


class FormalTests(unittest.TestCase):
    def test_provider(self):
        for provider in ci.PROVIDERS:
            record = {"provider": provider, "binding": {"cli": agent.CLI}}
            with patch.object(ci, "read", return_value=record):
                self.assertEqual(ci.formal_provider(), provider)

    def test_formal_cli(self):
        current = {"provider": "codex", "binding": {"cli": agent.CLI}}
        for version in (None, agent.LEGACY_CLI, "codex-cli 0.180.0-alpha.5.1"):
            rows = [current] * (len(ci.FORMAL) - 1) + [{"provider": "codex", "binding": {"cli": version}}]
            with patch.object(ci, "read", side_effect=rows), self.assertRaises(SystemExit):
                ci.formal_provider()

    def test_mixed_or_missing(self):
        for last in [{"provider": "deepseek"}, {}]:
            rows = [{"provider": "codex"}] * (len(ci.FORMAL) - 1) + [last]
            with patch.object(ci, "read", side_effect=rows), self.assertRaises(SystemExit):
                ci.formal_provider()


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sha = check.load_json("dev/index.json")[0]["target"]
        cls.binding, cls.prompt, cls.changed = agent.inputs(sha)
        cls.reports = {s: gate.tests(sha, s) for s in ("upstream", "regression")}
        cls.good = read(agent.ROOT / "deepseek/D01.json")

    def setUp(self):
        self.receipt = copy.deepcopy(self.good)
        self.tests = copy.deepcopy(self.reports)

    def decide(self, human=None):
        return gate.decide(self.binding, self.changed, self.tests, self.receipt, human)

    def test_pass(self):
        self.assertEqual(self.decide()["raw"], "PASS")

    def test_backend_isolation(self):
        codex = read(agent.ROOT / "D01.json")
        binding, _, changed = agent.inputs(self.binding["target"], "codex", replay_cli=agent.LEGACY_CLI)
        agent.validate(codex, binding, changed)
        self.receipt = codex
        self.assertEqual(self.decide()["final"], "REVIEW")
        with self.assertRaises(ValueError):
            agent.validate(self.good, binding, changed)

    def test_wrong_response_model(self):
        self.receipt["response_model"] = "other"
        self.assertEqual(self.decide()["raw"], "REVIEW")

    def test_missing_key(self):
        with self.assertRaises(ValueError):
            agent.review(self.binding, self.prompt, self.changed, "")

    def test_codex_dispatch(self):
        old = read(agent.ROOT / "D01.json")
        with patch.object(agent, "codex", return_value={"review": old["review"]}) as call:
            receipt = agent.review(*agent.inputs(self.binding["target"], "codex"), "")
            call.assert_called_once()
            self.assertEqual(receipt["binding"], dict(old["binding"], cli="codex-cli 0.180.0"))

    def test_legacy_receipt_cannot_be_used_as_live(self):
        old = read(agent.ROOT / "D01.json")
        current, prompt, changed = agent.inputs(self.binding["target"], "codex")
        with self.assertRaises(ValueError):
            agent.validate(old, current, changed)
        with patch.object(agent, "codex") as call, self.assertRaises(ValueError):
            agent.review(old["binding"], prompt, changed, "")
        call.assert_not_called()

    def test_replay_version(self):
        for version in (agent.LEGACY_CLI, agent.CLI):
            self.assertEqual(agent.replay_version([version]*2), version)
        for versions in ([], [None], ["0.180.0"], ["codex-cli 0.180.0-alpha.5.1"],
                         [agent.CLI, agent.LEGACY_CLI]):
            with self.assertRaises(ValueError):
                agent.replay_version(versions)

    def test_mixed_batch_stops_before_tests(self):
        with TemporaryDirectory() as folder:
            for name, version in (("D01", agent.LEGACY_CLI), ("D02", agent.CLI)):
                path = Path(folder, name + ".json")
                path.write_text(json.dumps({"binding": {"cli": version}}), encoding="utf8")
            errors = StringIO()
            out = Path(folder, "out")
            with redirect_stderr(errors), self.assertRaises(SystemExit) as error:
                main(["D01", "D02", "--provider", "codex", "--replay", folder, "--out", str(out)])
            self.assertEqual(error.exception.code, 2)
            self.assertIn("混用", errors.getvalue())
            self.assertFalse(out.exists())

    def test_wrong_installed_version(self):
        with patch.dict(os.environ, COURSE_CODEX_BIN=__file__), patch.object(
                agent.subprocess, "check_output", return_value=b"codex-cli 0.155.1\n"), patch.object(
                agent.subprocess, "run") as execute:
            with self.assertRaisesRegex(ValueError, "0.180.0"):
                agent.codex("test")
            execute.assert_not_called()

    def test_codex_event_binding(self):
        review = {"summary": "测试", "findings": []}

        def respond(cmd, **kwargs):
            Path(kwargs["cwd"],"result.json").write_text(json.dumps(review), encoding="utf8")
            message = dict(type="agent_message", text=json.dumps({"summary": "内容不匹配"}))
            events = [dict(type="item.completed",item=message),dict(type="turn.completed")]
            return Mock(returncode=0, stdout=b"\n".join(json.dumps(e).encode() for e in events))

        with patch.object(agent, "codex_command", return_value=["codex"]), patch.object(
                agent.subprocess,"run",side_effect=respond), self.assertRaisesRegex(ValueError,"最终消息"):
            agent.codex("test")

    def test_inconsistent_execution_record(self):
        old = read(agent.ROOT / "D01.json")
        old["execution"] = dict(cli=agent.CLI,returncode=0,event_matches_output=True)
        with self.assertRaisesRegex(ValueError,"CLI"):
            agent.validate(old,old["binding"],self.changed)

    def test_blind(self):
        for word in ["D01", "labels.json", "results.json", "samples/", "R06", "holdout"]:
            self.assertNotIn(word, self.prompt)

    def test_stale_or_missing(self):
        for field in ["target", "prompt_sha256", "model", "schema_sha256"]:
            self.receipt = copy.deepcopy(self.good)
            self.receipt["binding"][field] = "旧版本"
            self.assertEqual(self.decide()["final"], "REVIEW")
        self.receipt = {}
        self.assertEqual(self.decide()["final"], "REVIEW")

    def test_invalid_tests(self):
        for key, value in [("target", "old"), ("cases", []), ("passed", 0), ("source", "snapshot")]:
            self.tests["regression"] = dict(self.reports["regression"], **{key: value})
            with self.assertRaises(ValueError):
                self.decide()

    def test_human(self):
        self.receipt["review"]["findings"] = [dict(file=agent.FILE, line=min(self.changed),
            kind="NR01", severity="uncertain", evidence="模拟歧义", verify="人工复算")]
        self.assertEqual(self.decide()["raw"], "REVIEW")
        human = dict(reviewer="测试", reason="模拟已复算", at="2026-12-26T00:00:00Z",
                     target=self.binding["target"], decision="PASS", review_sha256=gate.fingerprint(self.receipt))
        self.assertEqual(self.decide(human)["final"], "PASS")
        self.tests["upstream"].update(passed=18, failures={"case": "模拟失败"}, status="FAIL")
        self.assertEqual(self.decide(human)["final"], "BLOCK")
        human["target"] = "过期"
        with self.assertRaises(ValueError):
            self.decide(human)

    def test_bad_line(self):
        self.receipt["review"]["findings"] = [dict(line=1)]
        self.assertEqual(self.decide()["final"], "REVIEW")


if __name__ == "__main__":
    unittest.main(verbosity=2)
