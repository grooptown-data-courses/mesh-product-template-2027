"""Propose the lines of CONTRIBUTIONS.md and AI_LOG.md from the work already in git (BRIEF §9, §11).

You do not type the logs: this script reads the merged pull requests and the commits of `main`, writes one line per
piece of work, and one AI_LOG line per pull request whose description fills the field `AI used:` of the pull request
template. You **check** each line (right person, right words, the link works), fix what is wrong, then commit. Both
students sign the summary of CONTRIBUTIONS.md before the hand-in: by signing you confirm the lines of your partner.

    python tools/propose_logs.py                 # print the proposed lines, change nothing
    python tools/propose_logs.py --write         # add them to CONTRIBUTIONS.md and AI_LOG.md (lines already there are skipped)
    python tools/propose_logs.py --gh --write    # also read the merged pull requests with the GitHub CLI (authors, descriptions)
    python tools/propose_logs.py --event "$GITHUB_EVENT_PATH"   # in CI: the lines this pull request will give, or a warning

Run it once a week (`make logs`): each line keeps the week of its merge, so the file grows week by week.

Where the facts come from (no network unless --gh):
- git history of the current branch, first parent only: a GitHub merge commit `Merge pull request #N from ...` = one
  line for the pull request, credited to the authors of its commits; a squash commit `Title (#N)` = one line credited
  to its author and its `Co-authored-by:` trailers; any other commit pushed to `main` = one line with its sha;
- the first commit of a repository made with GitHub's 'Use this template' (`Initial commit`, written by whoever clicked
  the button: the template, not your work) gives no line; a first commit with any other message counts as usual;
- `--gh` (or `--prs-json FILE`, the output of `gh pr list --state merged --json number,title,body,author,mergedAt,url`):
  the title, the author login and the description of each merged pull request;
- the field `AI used: <tool> | <what for> | <what we kept> | <how we checked it>` in a pull request description or in a
  commit message (`AI used: none` = no line). A field left half empty gives `TO CHECK` in the missing columns.

A GitHub login is shown when git knows it (`<id>+<login>@users.noreply.github.com`) or when you give it:
`--alias "Alice Martin=alice-m"` (repeat it), or a file `.github/logins.txt` with one `git name or e-mail = login` per line.
Standard library only, Python >= 3.9.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

SEP, END = "\x1f", "\x1e"
MERGE_RE = re.compile(r"^Merge pull request #(\d+) from \S+")
SQUASH_RE = re.compile(r"^(.*\S)\s+\(#(\d+)\)$")
COAUTHOR_RE = re.compile(r"^Co-authored-by:\s*(.+?)\s*<([^>]+)>\s*$", re.M | re.I)
AI_RE = re.compile(r"^\s*(?:[-*]\s*)?\**AI[ _-]?used\**\s*:\s*(.*)$", re.M | re.I)
NOREPLY_RE = re.compile(r"^(?:\d+\+)?([A-Za-z0-9-]+)@users\.noreply\.github\.com$", re.I)
INITIAL_RE = re.compile(r"^initial commit\.?$", re.I)   # GitHub's message for 'Use this template' / a new repository
NONE_WORDS = {"", "none", "no", "non", "aucun", "aucune", "nothing", "-", "—", "n/a", "na"}
TODO = "TO CHECK"


# ---------------------------------------------------------------------------------------------------------- facts
def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout


def load_aliases(repo: Path, pairs: list[str]) -> dict[str, str]:
    lines = list(pairs)
    f = repo / ".github" / "logins.txt"
    if f.exists():
        lines += [x for x in f.read_text(encoding="utf-8").splitlines() if x.strip() and not x.lstrip().startswith("#")]
    out = {}
    for line in lines:
        if "=" not in line:
            raise SystemExit(f"alias without '=': {line!r} (write: git name or e-mail = login)")
        k, v = (s.strip() for s in line.split("=", 1))
        out[k.lower()] = v.lstrip("@")
    return out


def login_of(name: str, email: str, aliases: dict[str, str]) -> str | None:
    """The GitHub login of a git author, when git or the aliases know it."""
    for key in (email.lower(), name.lower()):
        if key in aliases:
            return aliases[key]
    m = NOREPLY_RE.match(email)
    return m.group(1) if m else None


def who(name: str, email: str, aliases: dict[str, str]) -> str:
    return login_of(name, email, aliases) or name


def commits(repo: Path, rev_range: str, first_parent: bool) -> list[dict]:
    fmt = SEP.join(["%H", "%P", "%an", "%ae", "%cs", "%s", "%b"]) + END
    args = ["log", "--no-color", f"--format={fmt}"] + (["--first-parent"] if first_parent else []) + [rev_range]
    out = []
    for rec in git(repo, *args).split(END):
        rec = rec.strip("\n")
        if not rec:
            continue
        h, parents, an, ae, day, subj, body = rec.split(SEP)
        out.append({"sha": h, "parents": parents.split(), "name": an, "email": ae, "day": day,
                    "subject": subj.strip(), "body": body})
    return out


def remote_url(repo: Path) -> str:
    r = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"], capture_output=True, text=True)
    url = r.stdout.strip()
    m = re.match(r"^(?:git@github\.com:|https://github\.com/)([^/]+/[^/]+?)(?:\.git)?/?$", url)
    return f"https://github.com/{m.group(1)}" if m else ""


def read_prs(args) -> dict[int, dict]:
    if args.prs_json:
        data = json.loads(Path(args.prs_json).read_text(encoding="utf-8"))
    elif args.gh:
        r = subprocess.run(["gh", "pr", "list", "--state", "merged", "--limit", "500", "--json",
                            "number,title,body,author,mergedAt,url"], capture_output=True, text=True, cwd=args.repo)
        if r.returncode:
            raise SystemExit(f"gh pr list failed (is the GitHub CLI installed and logged in?): {r.stderr.strip()}")
        data = json.loads(r.stdout)
    else:
        return {}
    return {int(p["number"]): p for p in data}


def ai_field(text: str) -> str | None:
    """The value of `AI used:`, or None when the field is absent. HTML comments of the template are ignored."""
    text = re.sub(r"<!--.*?-->", "", text or "", flags=re.S)
    m = AI_RE.search(text)
    return m.group(1).strip() if m else None


def ai_row(value: str) -> list[str] | None:
    if value is None or value.strip().strip(".").lower() in NONE_WORDS:
        return None
    parts = [p.strip() for p in value.split("|")]
    parts = (parts + [""] * 4)[:4] if len(parts) <= 4 else parts[:3] + [" | ".join(parts[3:])]
    return [p or TODO for p in parts]


def monday(day: str) -> str:
    d = dt.date.fromisoformat(day[:10])
    return (d - dt.timedelta(days=d.weekday())).strftime("%d/%m")


def cell(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("|", "/")).strip()


def is_template_start(c: dict) -> bool:
    """The root commit GitHub writes for 'Use this template': the copy of the template, nobody's work."""
    return not c["parents"] and INITIAL_RE.match(c["subject"]) is not None


def items(repo: Path, branch: str, prs: dict[int, dict], aliases: dict[str, str], url: str,
          skipped: list[str] | None = None) -> list[dict]:
    """One item per piece of work on the first-parent history of `branch`, oldest first. The template's root
    commit (`Initial commit`) gives no item; its short sha goes to `skipped`."""
    out = []
    for c in reversed(commits(repo, branch, first_parent=True)):
        if is_template_start(c):
            if skipped is not None:
                skipped.append(c["sha"][:7])
            continue
        m, s = MERGE_RE.match(c["subject"]), SQUASH_RE.match(c["subject"])
        if m and len(c["parents"]) == 2:
            n = int(m.group(1))
            inner = commits(repo, f"{c['parents'][0]}..{c['parents'][1]}", first_parent=False)
            authors = [(i["name"], i["email"]) for i in reversed(inner)] or [(c["name"], c["email"])]
            title = (c["body"].strip().splitlines() or [c["subject"]])[0]
            ai_texts = [c["body"]] + [i["subject"] + "\n" + i["body"] for i in inner]
        elif s:
            n, title = int(s.group(2)), s.group(1)
            authors = [(c["name"], c["email"])] + COAUTHOR_RE.findall(c["body"])
            ai_texts = [c["body"]]
        elif len(c["parents"]) <= 1:
            n, title, authors, ai_texts = None, c["subject"], [(c["name"], c["email"])], [c["body"]]
        else:
            continue                                   # a merge that is not a pull request (e.g. main into main): nothing new
        pr = prs.get(n) if n else None
        login = ((pr or {}).get("author") or {}).get("login")
        if login and login_of(*authors[0], aliases) is None:
            authors = authors[1:]                      # the PR author is the first git author: show the login, not the git name
        names = ([login] if login else []) + [who(a, e, aliases) for a, e in authors]
        names = list(dict.fromkeys(names))
        if pr:
            title = pr.get("title") or title
            ai_texts = [pr.get("body") or ""] + ai_texts
        day = (pr or {}).get("mergedAt") or c["day"]
        if n:
            link = (pr or {}).get("url") or (f"{url}/pull/{n}" if url else "")
            evidence, key = (f"[PR #{n}]({link})" if link else f"PR #{n}"), f"PR #{n}"
        else:
            short = c["sha"][:7]
            evidence, key = (f"[commit {short}]({url}/commit/{c['sha']})" if url else f"commit {short}"), short
        ai = next((v for v in (ai_field(t) for t in ai_texts) if v is not None), None)
        out.append({"key": key, "week": monday(day), "day": day[:10], "who": ", ".join(names), "what": cell(title),
                    "evidence": evidence, "ai": ai_row(ai) if ai is not None else None, "ai_missing": ai is None and n,
                    "ai_who": names[0]})
    return out


# ---------------------------------------------------------------------------------------------------------- rows
def contribution_row(it: dict) -> str:
    return f"| {it['week']} | {cell(it['who'])} | {it['what']} | {it['evidence']} | — |"


def ai_log_row(it: dict) -> str:
    tool, what, kept, checked = (cell(x) for x in it["ai"])
    return f"| {it['day']} | {cell(it.get('ai_who', it['who']))} | {tool} | {what} ({it['key']}) | {kept} | {checked} |"


def strip_comments(text: str) -> str:
    """The text without its HTML comments (the templates keep their filled examples there), same number of lines."""
    return re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)


def already(text: str, key: str) -> bool:
    """Is this piece of work already in the file (outside the examples in comments)? PR #12 must not match PR #123."""
    text = strip_comments(text)
    if key.startswith("PR #"):
        return re.search(rf"(?:PR\s*#|/pull/){re.escape(key[4:])}(?!\d)", text) is not None
    return re.search(rf"\b{re.escape(key)}", text) is not None


def insert_rows(text: str, rows: list[str], before: str | None) -> str:
    """Add rows after the last table row of the log table (the one that ends before `before`, or the last table).
    Rows inside an HTML comment (the filled example of the template) do not count."""
    lines, visible = text.splitlines(), strip_comments(text).splitlines()
    stop = next((i for i, x in enumerate(visible) if before and x.startswith(before)), len(lines))
    last = max((i for i, x in enumerate(visible[:stop]) if x.lstrip().startswith("|")), default=None)
    if last is None:
        raise SystemExit("no table found: copy the template file first (BRIEF §9)")
    lines[last + 1:last + 1] = rows
    return "\n".join(lines) + "\n"


AI_LOG_HEADER = """# AI_LOG.md: significant uses of an AI assistant (BRIEF §11)

One line per significant use. `python tools/propose_logs.py --write` adds a line for every merged pull request whose
description fills `AI used:`; check it, complete the cells marked TO CHECK, then commit.

| Date | Who | Tool | What for | What we kept | How we checked it |
|---|---|---|---|---|---|
"""


# ---------------------------------------------------------------------------------------------------------- main
def event_mode(path: str) -> int:
    """CI on a pull request: show the lines this pull request will give; warn when `AI used:` is missing."""
    ev = json.loads(Path(path).read_text(encoding="utf-8"))
    pr = ev.get("pull_request")
    if not pr:
        print("not a pull request event: nothing to propose")
        return 0
    login = (pr.get("user") or {}).get("login", "?")
    day = (pr.get("merged_at") or pr.get("created_at") or dt.date.today().isoformat())[:10]
    it = {"key": f"PR #{pr['number']}", "week": monday(day), "day": day, "who": login, "what": cell(pr.get("title", "")),
          "evidence": f"[PR #{pr['number']}]({pr.get('html_url', '')})"}
    value = ai_field(pr.get("body") or "")
    print("### Lines this pull request will give once merged (`make logs`)\n")
    print("CONTRIBUTIONS.md (add the partner if you worked together):\n\n```\n" + contribution_row(it) + "\n```\n")
    if value is None:
        print("AI_LOG.md: **the field `AI used:` is missing** from the description: write `AI used: none`, or "
              "`AI used: <tool> | <what for> | <what we kept> | <how we checked it>`.")
        print("::warning title=AI used::the pull request description has no 'AI used:' line (see the pull request template)",
              file=sys.stderr)
        return 0
    row = ai_row(value)
    print("AI_LOG.md: no line (`AI used: none`)." if row is None else
          "AI_LOG.md:\n\n```\n" + ai_log_row({**it, "ai": row}) + "\n```")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".", help="the product repository (default: here)")
    ap.add_argument("--branch", default="HEAD", help="history to read (default: the current branch, normally main)")
    ap.add_argument("--write", action="store_true", help="add the new lines to CONTRIBUTIONS.md and AI_LOG.md")
    ap.add_argument("--gh", action="store_true", help="read the merged pull requests with the GitHub CLI `gh`")
    ap.add_argument("--prs-json", help="a saved `gh pr list --state merged --json number,title,body,author,mergedAt,url`")
    ap.add_argument("--alias", action="append", default=[], help='"git name or e-mail=GitHub login" (repeatable)')
    ap.add_argument("--repo-url", help="https://github.com/<owner>/<repo> for the links (default: the origin remote)")
    ap.add_argument("--event", help="CI only: the GitHub event file of a pull request ($GITHUB_EVENT_PATH)")
    args = ap.parse_args(argv)
    if args.event:
        return event_mode(args.event)

    repo = Path(args.repo).resolve()
    skipped: list[str] = []
    its = items(repo, args.branch, read_prs(args), load_aliases(repo, args.alias), args.repo_url or remote_url(repo),
                skipped)
    contrib, ailog = repo / "CONTRIBUTIONS.md", repo / "AI_LOG.md"
    ctext = contrib.read_text(encoding="utf-8") if contrib.exists() else ""
    atext = ailog.read_text(encoding="utf-8") if ailog.exists() else ""
    new_c = [contribution_row(i) for i in its if not already(ctext, i["key"])]
    new_a = [ai_log_row(i) for i in its if i["ai"] and not already(atext, i["key"])]
    missing = [i["key"] for i in its if i["ai_missing"] and not already(atext, i["key"])]

    if skipped:
        print(f"skipped the template's 'Initial commit' ({', '.join(skipped)}): the copy of the template, not your work")
    print(f"CONTRIBUTIONS.md: {len(new_c)} new line(s)")
    print("\n".join(new_c) or "  (nothing new)")
    print(f"AI_LOG.md: {len(new_a)} new line(s)")
    print("\n".join(new_a) or "  (nothing new)")
    if missing and (args.gh or args.prs_json):
        print(f"no 'AI used:' field found for {', '.join(missing)}: add a line by hand if an AI helped")
    if not args.write:
        print("Nothing written. Check the lines, then run again with --write.")
        return 0
    if new_c:
        if not contrib.exists():
            raise SystemExit("CONTRIBUTIONS.md is missing: copy it from the template repository first")
        contrib.write_text(insert_rows(ctext, new_c, "## Summary"), encoding="utf-8")
    if new_a:
        ailog.write_text(insert_rows(atext or AI_LOG_HEADER, new_a, None), encoding="utf-8")
    print(f"Written: {len(new_c)} line(s) in CONTRIBUTIONS.md, {len(new_a)} in AI_LOG.md. "
          "Check them (who, words, links), fix what is wrong, then commit; both students sign before the hand-in.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
