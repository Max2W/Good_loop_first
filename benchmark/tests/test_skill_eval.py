"""Tests for the skill-eval scripts. Run: python3 -m unittest discover -s benchmark/tests

`claude` is replaced by a stub, so no model is called.
"""
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "loop-first/skills/skill-eval/scripts"
PYRAMID = Path(__file__).resolve().parents[2] / "loop-first/skills/push-checks-up/scripts/pyramid_audit.py"


def ablation(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "ablation.py"), *map(str, args)],
                          capture_output=True, text=True)


class Decide(unittest.TestCase):
    def verdict(self, full, lean, full_failed=0, lean_failed=0, extra=()):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.tsv"
            rows = ["arm\ttask\trun\tscore\tfailed_checks"]
            for arm, scores, bad in (("full", full, full_failed), ("lean", lean, lean_failed)):
                rows += [f"{arm}\tt1\t{i}\t{s}\t{bad}" for i, s in enumerate(scores)]
            p.write_text("\n".join(rows) + "\n")
            r = ablation("decide", p, "--big", "full", "--small", "lean", *extra)
            return r.returncode, r.stdout.splitlines()[-1] if r.stdout else r.stderr

    def test_keep_at_exactly_the_margin(self):
        self.assertIn("KEEP", self.verdict([92, 92, 92], [90, 90, 90])[1])

    def test_prune_just_below_the_margin(self):
        self.assertIn("PRUNE", self.verdict([91.9] * 3, [90] * 3)[1])

    def test_median_ignores_one_lucky_run(self):
        self.assertIn("PRUNE", self.verdict([90, 90, 100], [90, 90, 90])[1])

    def test_too_few_runs(self):
        self.assertEqual(self.verdict([99, 99], [10, 10])[0], 3)

    def test_never_prune_when_lean_fails_more_checks(self):
        code, line = self.verdict([90] * 3, [90] * 3, lean_failed=1)
        self.assertEqual(code, 3)
        self.assertIn("INCONCLUSIVE", line)

    def test_higher_score_does_not_excuse_failed_checks(self):
        self.assertIn("PRUNE", self.verdict([99] * 3, [90] * 3, full_failed=1)[1])

    def test_unknown_arm(self):
        self.assertEqual(self.verdict([1] * 3, [1] * 3, extra=("--small", "nope"))[0], 2)


class RunAndBlind(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "bin").mkdir()
            stub = d / "bin/claude"
            stub.write_text("#!/bin/sh\nls -A > seen.txt\ncat CLAUDE.md > used.txt\nln -s /bin/sh abs\n[ ! -e fail.flag ]\n")
            stub.chmod(0o755)
            for name in ("good", "bad"):
                (d / "tasks" / name).mkdir(parents=True)
                (d / "tasks" / name / "task.md").write_text("do it")
                (d / "tasks" / name / "hidden_truth.tsv").write_text("answer")
            (d / "tasks/bad/fail.flag").touch()
            for arm in ("full", "bare"):
                (d / arm).mkdir()
                (d / arm / "CLAUDE.md").write_text(arm)
            env = dict(os.environ, PATH=f"{d / 'bin'}:{os.environ['PATH']}")
            r = subprocess.run(["bash", str(SCRIPTS / "ab_run.sh"), str(d / "tasks"), str(d / "res"), "--overlay",
                                f"full={d / 'full'}", "--overlay", f"bare={d / 'bare'}", "--runs", "1"],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Done, 2 failed", r.stdout)
            with tarfile.open(d / "res/good.full.1.final.tgz") as t:
                self.assertNotIn(b"hidden", t.extractfile("./seen.txt").read(), "the agent saw the answers")
                self.assertEqual(t.extractfile("./used.txt").read(), b"full")
                self.assertIn("./hidden_truth.tsv", t.getnames())

            inside = ablation("blind", d / "res", d / "b", "--key", d / "b/key.tsv")
            self.assertEqual(inside.returncode, 2, "the key must not sit beside the samples")
            r = ablation("blind", d / "res", d / "b", "--key", d / "key.tsv", "--seed", 1)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(list((d / "b").iterdir())), 4)
            self.assertEqual(list((d / "b").rglob("CLAUDE.md")), [])
            self.assertEqual(len((d / "key.tsv").read_text().splitlines()), 5)


class ManualSkillCost(unittest.TestCase):
    def test_manual_only_skill_is_free(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "SKILL.md"
            for flag, free in (("", False), ("disable-model-invocation: true\n", True)):
                p.write_text(f"---\nname: x\ndescription: {'word ' * 40}\n{flag}---\nbody\n")
                out = subprocess.run([sys.executable, str(PYRAMID), d], capture_output=True, text=True).stdout
                self.assertEqual("skill descriptions ~0)" in out, free)


if __name__ == "__main__":
    unittest.main()
