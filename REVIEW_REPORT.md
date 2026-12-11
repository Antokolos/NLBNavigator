# Issue #87 protocol v1 evidence

I prepared this root-only evidence tree from the existing Developer delivery for Antokolos/NLBNavigator. I read AGENTS.md and CLAUDE.md at the assigned base and confirmed that main still resolved to that SHA. The implementation base is 6320d47c3ba55ffb7250af7ae80efd2c15a99871. The candidate and proposed immutable Tester target is 14a42ad61f56e48814b57d16439af1b91fb4977b, tree 12c196a90e8e92cc6ad73c9b5300744ff16f2acf. The separate NLB master baseline is c81a500a96c0389486ac9abe301297d44c676975.

- [Original Developer result](REVIEW_RESULT.txt) records the candidate, changed scope, observed results and limitations.
- [Exact patch](issue-87-protocol-v1.patch) and [reconstruction procedure](RECONSTRUCT.md) carry the original bytes and committer metadata. [Candidate provenance](candidate.txt) records the earlier successful replay.
- [Changed paths](changed-paths.txt), [Cloud checks](checks.log) and [reconstructed-tree checks](replay-tests.log) preserve the original commands and outputs. I did not rerun the implementation tests for this packaging task.
- [Metadata](metadata.json) identifies the tested pins, environment and test categories. [SHA256SUMS.txt](SHA256SUMS.txt) covers every other file at the root.

The existing Cloud Linux results recorded 16 passing tests in each suite run, exit 0. Nine valid fixtures exited 0, nine invalid fixtures exited 1 and a missing file exited 2. These are prior Developer results. The authority, stale-head, forged approval, conflicting delivery, interrupted action, clean-session and mixed forwarding exercises use simulated context or effects. Native Windows, WSL, a separate Linux environment, and independent live role initialization, forwarding, recovery, clean-session handoff, RAW evidence transfer and cross-project pilot remain unchecked as applicable.

Publication and independent acceptance require their existing approvals. See [HANDOFF.md](HANDOFF.md).
