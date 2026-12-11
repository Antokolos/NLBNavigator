# Issue #87 revised evidence package

I prepared this evidence package from the existing NLB Developer delivery under AGENTS.md and CLAUDE.md at 6320d47c3ba55ffb7250af7ae80efd2c15a99871. The evidence root is the Git tree root. The revision applies to 14a42ad61f56e48814b57d16439af1b91fb4977b. The immutable review target is cd961fac8d79d07561ff4c153ae52b9ccf69c536, tree 897583e07ffd2b662fe4faeccda12fbd18bd01a4.

The original [four-finding resolution report](REVIEW_RESULT.txt) covers the wire contract, actionable payload fields, structured Git approvals and English agent-facing language. [Changed paths](changed-paths.txt) and [candidate provenance](candidate.txt) identify the exact scope and commit.

[Two-patch reconstruction](RECONSTRUCT.md) pins both patch SHA-256 values, all commit and tree IDs, and both committer timestamps. The [first patch](https://github.com/Antokolos/NLBNavigator/blob/7ecb16a145eae925cc6c8d8cd3c3948d0ddd4348/issue-87-protocol-v1.patch) is pinned to the prior immutable evidence commit. The revision patch is included as an ordinary Git blob.

I preserved the [original check log](checks.log), [two-patch replay log](replay-tests.log) and [initial failed check](initial-checks.log) byte for byte. The final suite passed 21 tests on the candidate and reconstructed tree. The initial check retained its stale fixture count assertion and temporary-disk failure. I reused these recorded results.

The authority, forwarding and restart checks simulate context and effects. Native Windows, WSL, separate Linux environments and real procedure-level independent acceptance remain outstanding. [Metadata](metadata.json), the [root manifest](SHA256SUMS.txt) and [reviewer handoff](HANDOFF.md) accompany the primary files.
