# Notes for coding agents

Project rules are in [`.claude/CLAUDE.md`](.claude/CLAUDE.md), and contribution rules are in
[`CONTRIBUTING.md`](CONTRIBUTING.md).

## Code Review Rules

### Rule files must agree

- Most of this repository is prompt text that a model follows literally. Flag a change that leaves
  another file with the old rule, or that makes two files give different instructions.
  Safe path: change every copy, or keep one source and point to it.

### Content locks

- Some checks store the SHA-256 of a file, for example `BIBLIOGRAPHY_AGENT_SHA256` in
  `scripts/check_v3_9_4_temporal_verification.py`. Flag a change to a locked file when the stored
  hash stays the same.

### Failures must stay visible

- Flag code or a prompt that reports a failed, skipped or partial check as a pass.

### Claims must match the change

- Flag a changelog entry or a document that says more than the change does.

### Public boundary

- Flag private data, internal URLs, credentials or local file paths in added text.
