"""门禁的故障注入与集成测试，仅使用开发集。"""
import copy
import unittest
from unittest.mock import patch

import ci
from run import agent, check, gate, read


class FormalTests(unittest.TestCase):
    def test_provider(self):
        for provider in ci.PROVIDERS:
            with patch.object(ci, "read", return_value={"provider": provider}):
                self.assertEqual(ci.formal_provider(), provider)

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
        binding, _, changed = agent.inputs(self.binding["target"], "codex")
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
            self.assertEqual(receipt["binding"], old["binding"])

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
