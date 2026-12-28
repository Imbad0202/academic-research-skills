# Notes for coding agents

[`.claude/CLAUDE.md`](.claude/CLAUDE.md) describes the skills and how they route a user's request.
When you change or review this repository, read it as background. Its routing and writing rules are
for sessions that use the skills. Contribution rules are in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Code Review Rules

### Rule files must agree

- Most of this repository is prompt text that a model follows literally. Flag a change that leaves
  another active file with the old rule, or that makes two active files contradict each other about
  the same task under the same conditions. Safe path: update every active copy. Some copies must
  stay identical, for example the ones that `scripts/check_routing_core_sync.py` compares, so do not
  suggest replacing those with a link.

### Content locks

- Some checks store the SHA-256 of a file to protect a rule, for example
  `BIBLIOGRAPHY_AGENT_SHA256` in `scripts/check_v3_9_4_temporal_verification.py`. CI already catches
  a hash that was not updated. Flag a change that updates the hash but breaks the rule that the
  check describes.

### Failures must stay visible

- Flag code or a prompt that reports a failed, skipped or partial check as a pass.

### Claims must match the change

- Flag a changelog entry or a document that claims more than the code or the changes it refers to.
  A release pull request describes changes that are already merged. Compare it with those changes,
  not only with its own diff.

### Public boundary

- Flag private data, internal URLs, credentials or paths from a personal computer in added text.
  Paths relative to this repository are fine.
