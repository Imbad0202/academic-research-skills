# Claude maintenance brief for ARS maintainers

[Claude maintenance brief](workflows/claude-maintenance.yml) asks Claude for notes on one
public pull request: what changed, what it affects, and what to test next. It helps the
maintainer prepare the work.

| Role | Who |
|---|---|
| Upstream maintenance, with this brief as one input | Claude |
| Review of the same head commit, run separately | Codex and Gemini |
| Merge decision | The maintainer |

The brief is not a review and does not count as either of the two reviews. A successful run
only means that the run completed. The workflow has no step that comments, approves, changes
a branch or merges. It is not part of the ARS plugin, and installing ARS does not turn it on.

## One-time setup

1. After the workflow reaches `main`, open **Settings → Environments** and create
   `ars-maintenance`. Under deployment branches, allow only the branch `main` and add no tag
   rule. The preflight needs no model credential. GitHub creates a missing environment
   without this restriction, so do this step before the first run.
2. For live briefs, add exactly one environment secret: `ANTHROPIC_API_KEY`, with its own
   budget, or `CLAUDE_CODE_OAUTH_TOKEN`, with a supported subscription. Do not create
   repository or organization secrets with these names, because the job would inherit them.
   Do not reuse the credential of another repository. See
   [Claude authentication](https://code.claude.com/docs/en/github-actions).
3. Leave the workflow token at `pull-requests: read`. The pinned
   [Action](https://github.com/anthropics/claude-code-action/releases/tag/v1.0.298) receives
   that token explicitly, so no personal access token, Claude GitHub App or OIDC grant is
   needed. Do not pin a version below v1.0.298
   ([GHSA-3p87-cmgv-85j2](https://github.com/anthropics/claude-code-action/security/advisories/GHSA-3p87-cmgv-85j2)).

## Get a brief for one revision

Only the repository owner can start or rerun the job, and only from `main`. Pull requests from
forks work when they target this repository's `main`. The job reads the diff through GitHub's
API. It never checks out or runs the pull request.

1. Choose an open pull request that is not a draft. Open **Actions → Claude maintenance
   brief → Run workflow**. Select `main`, enter the pull request number and its full head
   commit, and leave **Send this public diff…** unchecked. This preflight checks the scope
   and shows both commits, the file count, the size, a SHA-256 of the exact text and a link to
   the diff. It makes no model call.
2. Read the diff through that link, not on the pull request page. The link stays on the two
   commits that the preflight checked, even if the author changes the pull request. Nothing
   is redacted automatically. Do not send a diff that contains credentials, personal data, manuscript text
   or a private security report.
3. To get the brief, run it again with the same inputs, check the box and enter that SHA-256.
   The run compares the diff and both commits with the preflight before it calls Claude. If
   they differ, it stops and sends nothing. Otherwise it sends the public diff and both commit
   SHAs to Anthropic. A change after that point can stop the brief from being published, but
   the diff is already sent and may be charged. The run's logs and summary are public.
4. Read the run summary. It is in Traditional Chinese and has up to three items plus the
   limits of what was covered. Check each item yourself.
5. Get the Codex and Gemini reviews of the same head commit separately. If the head or the
   base changes, the brief is out of date.

The same preflight from the command line, with an open pull request number in place of `123`
and its full head commit in place of the zeros:

```sh
repo=Imbad0202/academic-research-skills
pr=123
head=0000000000000000000000000000000000000000
gh workflow run claude-maintenance.yml --repo "$repo" --ref main \
  -f pr="$pr" -f head="$head" -f send_to_claude=false
```

After you read the diff through the link in the preflight summary, run the last command again with
`-f send_to_claude=true -f preflight_sha256=<the SHA-256 it shows>` and the same `head`. If the
run stops because the pull request differs from the preflight, start again from step 1: the
diff may contain text that you have not read.

## Limits

- At most 30 changed files and 80,000 bytes of JSON, the size that the preflight shows. A
  Chinese character takes six bytes there. A diff with very many quotation marks or
  backslashes can be refused below that size. Binary and non-UTF-8 diffs are refused. Handle
  larger pull requests outside this workflow.
- Claude can only return its structured answer and has no other tools. It gets three turns,
  and the job stops after eight minutes. The USD 1 budget is checked against an estimate, so
  the actual charge can be higher. See
  [CLI limits](https://code.claude.com/docs/en/cli-reference).
- GitHub's pull request API does not tie a diff to a commit. If the author replaces the head
  and puts it back during the few seconds in which the preflight reads it, the summary could
  name the wrong commit for that diff.

## When a run fails

- `NOT_RUN`: there is no brief. The message names the check that failed. If the Claude step
  failed, read its log. That attempt may still be charged.
- `STALE`: the pull request changed before the brief was published. Look at the current
  version before you ask again.
- `INVALID`, a failed job or a missing summary: there is no brief. Do not read it as "nothing
  to follow up".

## Local checks

Use actionlint, and Python with pytest and PyYAML. The tests run the workflow's two Python
steps on synthetic GitHub responses. They call no model and start no hosted runner. CI runs
them through `scripts/_ci_pytest_manifest.toml`.

```sh
actionlint .github/workflows/claude-maintenance.yml
python3 -m pytest -q .github/tests/test_claude_maintenance.py
```
