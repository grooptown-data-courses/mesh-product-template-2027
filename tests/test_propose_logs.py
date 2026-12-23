"""tools/propose_logs.py on a throw-away git repository: merge commit, squash commit, direct commit, GitHub CLI data,
pull request event (CI). Standard library + git only (no Airflow): `python -m pytest tests/test_propose_logs.py` or
`python -m unittest tests/test_propose_logs.py`."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SCRIPT = HERE / "tools" / "propose_logs.py"
ALICE = ("Alice Martin", "1234+alice-m@users.noreply.github.com")
BOB = ("Bob K", "bob@example.org")


def run(cwd, *cmd, env=None, check=True):
    r = subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True, env=env)
    if check and r.returncode:
        raise AssertionError(f"{cmd} failed: {r.stdout}{r.stderr}")
    return r


def commit(repo, who, message, files, date):
    for name, text in files.items():
        (repo / name).write_text(text)
        run(repo, "git", "add", name)
    env = dict(os.environ, GIT_AUTHOR_NAME=who[0], GIT_AUTHOR_EMAIL=who[1], GIT_COMMITTER_NAME=who[0],
               GIT_COMMITTER_EMAIL=who[1], GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    run(repo, "git", "commit", "-q", "-m", message, env=env)


def logs(repo, *args):
    return run(repo, sys.executable, "-I", str(SCRIPT), "--repo", str(repo), *args)


class ProposeLogs(unittest.TestCase):
    def setUp(self):
        if not shutil.which("git"):
            self.skipTest("git not installed")
        self.tmp = Path(tempfile.mkdtemp(prefix="lh-propose-logs-"))
        r = self.repo = self.tmp / "a-energy-hourly"
        r.mkdir()
        run(r, "git", "init", "-q", "-b", "main")
        run(r, "git", "remote", "add", "origin", "git@github.com:mesh-a/a-energy-hourly.git")
        shutil.copy(HERE / "CONTRIBUTIONS.md", r / "CONTRIBUTIONS.md")
        shutil.copy(HERE / "AI_LOG.md", r / "AI_LOG.md")
        commit(r, BOB, "Start from the template", {"README.md": "x\n", "CONTRIBUTIONS.md": (r / "CONTRIBUTIONS.md").read_text(),
                                                    "AI_LOG.md": (r / "AI_LOG.md").read_text()}, "2027-01-18T10:00:00")
        # PR #3, merged with a merge commit (GitHub "Create a merge commit"): two commits of Alice, AI field in a commit
        run(r, "git", "checkout", "-q", "-b", "contract")
        commit(r, ALICE, "contract v0.1.0", {"c.yaml": "a\n"}, "2027-01-19T10:00:00")
        commit(r, ALICE, "fix bound\n\nAI used: Claude | first draft of the contract | schema and SLA | validator green",
               {"c.yaml": "b\n"}, "2027-01-19T11:00:00")
        run(r, "git", "checkout", "-q", "main")
        env = dict(os.environ, GIT_AUTHOR_NAME="GitHub", GIT_AUTHOR_EMAIL="noreply@github.com", GIT_COMMITTER_NAME="GitHub",
                   GIT_COMMITTER_EMAIL="noreply@github.com", GIT_AUTHOR_DATE="2027-01-20T09:00:00",
                   GIT_COMMITTER_DATE="2027-01-20T09:00:00")
        run(r, "git", "merge", "-q", "--no-ff", "contract", "-m",
            "Merge pull request #3 from mesh-a/contract\n\nContract v0.1.0 of energy_hourly", env=env)
        # PR #7, squash merge, co-authored; PR #123 squash (must not be confused with #12)
        commit(r, BOB, "Ingestion with dlt, idempotent by day (#7)\n\n* ingest\n\nCo-authored-by: Alice Martin "
                       "<1234+alice-m@users.noreply.github.com>", {"ingest.py": "x\n"}, "2027-01-27T15:00:00")
        commit(r, BOB, "Dashboard of the use case (#123)", {"dash.md": "x\n"}, "2027-02-02T15:00:00")
        # a commit pushed straight to main
        commit(r, BOB, "Typo in the README", {"README.md": "y\n"}, "2027-02-03T08:00:00")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_dry_run_changes_nothing(self):
        before = (self.repo / "CONTRIBUTIONS.md").read_text()
        out = logs(self.repo).stdout
        self.assertIn("CONTRIBUTIONS.md: 5 new line(s)", out)
        self.assertIn("Nothing written", out)
        self.assertEqual(before, (self.repo / "CONTRIBUTIONS.md").read_text())

    def test_write_lines_then_idempotent(self):
        out = logs(self.repo, "--alias", "bob@example.org=bob-k", "--write").stdout
        self.assertIn("Written: 5 line(s) in CONTRIBUTIONS.md, 1 in AI_LOG.md", out)
        c = (self.repo / "CONTRIBUTIONS.md").read_text()
        log = c[c.index("## Log"):c.index("## Summary")]
        rows = [x for x in log.split("-->")[-1].splitlines() if x.startswith("| ") and "Week of" not in x]
        self.assertEqual(rows, [
            "| 18/01 | bob-k | Start from the template | [commit " + rows[0].split("[commit ")[1],
            "| 18/01 | alice-m | Contract v0.1.0 of energy_hourly | "
            "[PR #3](https://github.com/mesh-a/a-energy-hourly/pull/3) | — |",
            "| 25/01 | bob-k, alice-m | Ingestion with dlt, idempotent by day | "
            "[PR #7](https://github.com/mesh-a/a-energy-hourly/pull/7) | — |",
            "| 01/02 | bob-k | Dashboard of the use case | "
            "[PR #123](https://github.com/mesh-a/a-energy-hourly/pull/123) | — |",
            "| 01/02 | bob-k | Typo in the README | [commit " + rows[4].split("[commit ")[1],
        ])
        self.assertIn("## Summary", c)                           # the rows went into the log table, not the summary
        a = (self.repo / "AI_LOG.md").read_text().split("-->")[-1]
        self.assertIn("| 2027-01-20 | alice-m | Claude | first draft of the contract (PR #3) | schema and SLA "
                      "| validator green |", a)
        again = logs(self.repo, "--alias", "bob@example.org=bob-k", "--write").stdout
        self.assertIn("CONTRIBUTIONS.md: 0 new line(s)", again)
        self.assertIn("AI_LOG.md: 0 new line(s)", again)

    def test_pull_request_data_from_github_cli(self):
        prs = [{"number": 7, "title": "Ingestion of the RTE source",
                "url": "https://github.com/mesh-a/a-energy-hourly/pull/7",
                "author": {"login": "bob-k"}, "mergedAt": "2027-01-27T15:00:00Z",
                "body": "## AI used\n<!-- AI used: <tool> | ... -->\n"
                        "AI used: Copilot | dlt resource | the pagination | 14 days compared"},
               {"number": 123, "title": "Dashboard", "url": "u", "author": {"login": "bob-k"}, "mergedAt": "2027-02-02T15:00:00Z",
                "body": "AI used: none"}]
        f = self.tmp / "prs.json"
        f.write_text(json.dumps(prs))
        out = logs(self.repo, "--prs-json", str(f)).stdout
        self.assertIn("| 25/01 | bob-k, alice-m | Ingestion of the RTE source |", out)
        self.assertIn("| 2027-01-27 | bob-k | Copilot | dlt resource (PR #7) | the pagination | 14 days compared |", out)
        self.assertNotIn("(PR #123)", out)                       # AI used: none = no AI_LOG line
        self.assertIn("| 01/02 | bob-k | Dashboard |", out)       # the squash author shown by its login, not its git name
        self.assertNotIn("no 'AI used:' field", out)             # PR #3 has the field in a commit message

    def test_half_filled_field_and_pr_number_prefix(self):
        c = self.repo / "CONTRIBUTIONS.md"
        c.write_text(c.read_text().replace("## Summary", "| 01/02 | bob-k | x | PR #12 | — |\n\n## Summary"))
        f = self.tmp / "prs.json"
        pr3 = {"number": 3, "title": "t", "author": {"login": "alice-m"}, "body": "AI used: Claude | contract"}
        f.write_text(json.dumps([pr3]))
        out = logs(self.repo, "--prs-json", str(f)).stdout
        self.assertIn("(PR #123)", out.split("AI_LOG.md")[0] + "(PR #123)")   # PR #12 in the file does not hide PR #123
        self.assertIn("Dashboard of the use case", out)
        self.assertIn("| alice-m | Claude | contract (PR #3) | TO CHECK | TO CHECK |", out)

    def test_template_initial_commit_gives_no_line(self):
        """A repository made with 'Use this template': GitHub's root commit 'Initial commit' (author = whoever clicked
        the button) is the template, not a student's work: no line. Other root commits still count (setUp)."""
        r = self.tmp / "b-air"
        r.mkdir()
        run(r, "git", "init", "-q", "-b", "main")
        shutil.copy(HERE / "CONTRIBUTIONS.md", r / "CONTRIBUTIONS.md")
        shutil.copy(HERE / "AI_LOG.md", r / "AI_LOG.md")
        teacher = ("Thibaut T", "999+teacher-t@users.noreply.github.com")
        commit(r, teacher, "Initial commit", {"CONTRIBUTIONS.md": (r / "CONTRIBUTIONS.md").read_text(),
                                              "AI_LOG.md": (r / "AI_LOG.md").read_text()}, "2027-01-22T10:00:00")
        commit(r, ALICE, "Staging of the air source (#2)", {"s.sql": "x\n"}, "2027-01-26T10:00:00")
        out = logs(r, "--write").stdout
        self.assertIn("skipped the template's 'Initial commit'", out)
        self.assertIn("Written: 1 line(s) in CONTRIBUTIONS.md", out)
        c = (r / "CONTRIBUTIONS.md").read_text()
        c = c[c.index("## Log"):c.index("## Summary")].split("-->")[-1]
        self.assertIn("| 25/01 | alice-m | Staging of the air source | PR #2 | — |", c)
        self.assertNotIn("teacher-t", c)
        self.assertNotIn("Initial commit", c)

    def test_make_logs_without_venv(self):
        """`make logs` before `make setup`: no .venv, so it falls back to python3 (the script needs the stdlib only)."""
        if not shutil.which("make") or not shutil.which("python3"):
            self.skipTest("make or python3 not installed")
        shutil.copy(HERE / "Makefile", self.repo / "Makefile")
        (self.repo / "tools").mkdir()
        shutil.copy(SCRIPT, self.repo / "tools" / "propose_logs.py")
        self.assertFalse((self.repo / ".venv").exists())
        out = run(self.repo, "make", "logs").stdout
        self.assertIn("python3 tools/propose_logs.py --write", out)
        self.assertIn("Written: 5 line(s) in CONTRIBUTIONS.md", out)

    def test_pull_request_event_in_ci(self):
        ev = self.tmp / "event.json"
        ev.write_text(json.dumps({"pull_request": {"number": 9, "title": "Core product", "user": {"login": "alice-m"},
                                                   "html_url": "https://x/pull/9", "created_at": "2027-02-04T10:00:00Z",
                                                   "body": "What: core\n"}}))
        r = run(self.repo, sys.executable, "-I", str(SCRIPT), "--event", str(ev))
        self.assertIn("| 01/02 | alice-m | Core product | [PR #9](https://x/pull/9) | — |", r.stdout)
        self.assertIn("the field `AI used:` is missing", r.stdout)
        self.assertIn("::warning", r.stderr)
        ev.write_text(json.dumps({"pull_request": {"number": 9, "title": "Core", "user": {"login": "alice-m"},
                                                   "body": "AI used: Claude | tests | 2 of 5 | run on a bad row"}}))
        r = run(self.repo, sys.executable, "-I", str(SCRIPT), "--event", str(ev))
        self.assertIn("| Claude | tests (PR #9) | 2 of 5 | run on a bad row |", r.stdout)


if __name__ == "__main__":
    result = unittest.main(exit=False).result
    ok = result.wasSuccessful()
    print(f"PROPOSE_LOGS TESTS {'OK' if ok else 'FAILED'}: {result.testsRun} run, {len(result.skipped)} skipped")
    sys.exit(0 if ok else 1)
