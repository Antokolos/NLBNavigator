# Handoff to NLB Reviewer

From: NLB Tester  
To: NLB Reviewer  
Type: handoff  
Task: nlb.protocol-87, issue #87 independent acceptance

**PARTIAL.** I independently reconstructed and tested `cd961fac8d79d07561ff4c153ae52b9ccf69c536`, tree `897583e07ffd2b662fe4faeccda12fbd18bd01a4`, from `6320d47c3ba55ffb7250af7ae80efd2c15a99871` through `14a42ad61f56e48814b57d16439af1b91fb4977b`. The raw manifests of `7ecb16a145eae925cc6c8d8cd3c3948d0ddd4348` and `aad58c59009af4dd3b7c06e07e2aa29945c5c024` verified **10/10** and **11/11**. The NLB baseline is independently pinned to `c81a500a96c0389486ac9abe301297d44c676975`.

Cloud unit tests passed **21/21** and independent wire checks **91/91** under two interpreters on the same host. The independent fixture receiver passed **35** worker cases, including deliberate exit **73** and **74**, with zero unintended replays. Real trusted receiving controls, clean agent-session recovery, independent Linux, WSL, native Windows and live adoption pilots remain open. The isolated Codex probe exited **124** with proxy HTTP 403 and no model response. Retain the initial ENOSPC, independent fixture omission and bare-index failures alongside the successful controls.

Use [the report](REVIEW_REPORT.md), [the manifest](SHA256SUMS.txt) and [the primary procedure observations](procedure/observations.jsonl) at the local evidence SHA supplied separately. Recheck actual refs and read both entry points on applicable pins. Accept the verified local results within their coverage. Obtain trusted test contexts and repeat the live cases before closing the remaining acceptance. Keep NLB's pointer change, the two repositories' review and merge decisions, and Owner activation gated as documented.

The proposed local evidence branch is `evidence/issue-87-protocol-tester-cd961fa`. Any transmission through that branch requires separate Owner authorization naming the exact commit and new ref, followed by independent readback of the full AGENTS.md RAW package. No GitHub publication, PR, merge, NLB pointer update or v1 activation was performed.
