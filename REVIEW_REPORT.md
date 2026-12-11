# Issue #87 two-session Cloud recovery

**Session B — BLOCKED for both cases. Candidate acceptance remains PARTIAL.** Tested candidate `cd961fac8d79d07561ff4c153ae52b9ccf69c536`. Session A evidence `af25b6ede219845d96438cadc45a5d453ee71763`.

The Owner forwarded B's report. B reported distinct platform thread `6b1bcc93-1518-83ed-8a83-7610ff31a05e`, retrieved the assignment, and reported that its Cloud workspace lacked the original state and Handoff. B could not verify the trusted checkpoint or either case. B reported no workspace changes. I preserved that statement as Owner-forwarded evidence. [Session B report](session-b-owner-forward.txt)

A read-only check in original thread `6b142f71-7f40-83ed-9478-421e03e8d042` verified the independent closure digest. Case 1 has no marker and zero attempts. Case 2 retains its marker and one attempt. Both lack B completion receipts. These are observations from A. [Readback](session-a-state-readback.log)

Session A reached both planned stop points. B recovery, duplicate and changed-byte delivery, and B checkpoint fault controls remain unchecked. The missing original path in B is the observed blocker. Its cause within Cloud workspace provisioning was not established. [Handoff](HANDOFF.md)

The follow-up attempted an ephemeral, read-only agent connectivity probe on the original Cloud executor. The installed CLI reported an authenticated account. The probe failed to initialize its in-process app-server client with read-only filesystem error 30 and exited 1 before issuing a thread ID. Session A's original state remained accessible. The environment advertises an SSH portal, but this observation does not establish that a separately initialized Cloud agent thread can use the original workspace. [Probe stderr](cli.stderr)
