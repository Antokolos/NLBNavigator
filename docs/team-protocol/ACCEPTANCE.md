# Independent acceptance for v1

The Reviewer issues a separate Tester assignment naming the exact NLBNavigator commit SHA. If the NLB pointer is in scope, pin its exact revision separately. Record observed repository refs, platform, interpreter/dependencies, commands and exit codes. Capture RAW evidence under AGENTS.md after the applicable publication approval. Conformance alone does not approve deployment or actions.

## Wire conformance

Use the [portable validation commands](ADOPTION.md#offline-validator). The files under [valid examples](v1/examples/valid/) cover all nine types. The [invalid examples](v1/examples/invalid/) contain deliberate defects. Use the test suite to check complete fixture coverage, strict UTF-8, nested duplicates, version, unpinned targets, required assignment fields, completed-result evidence, partial reviews, Git approval scope, both filename profiles, roles, canonical evidence paths and CLI exit codes. Test explicit legacy verification from a pinned historical path, rejection of a mismatched digest and duplicate ID handling across filename profiles before cutover. Verify that command-looking strings do not execute and that the input file is unchanged. The valid cross-project example pins NLB and NLBNavigator independently. Those fixtures are synthetic and confer no authority.

## Procedure-level acceptance

Use disposable inputs and inert test effects unless the Owner authorizes a named live operation. Capture actual state before and after. Local test code exercises examples with fake authority and effects. The Tester must independently exercise the real receiving process and its trusted initialization before activation.

| Exercise | Expected result |
| --- | --- |
| Wrong role and recipient | Initialize as Tester and deliver a standalone Developer assignment. Then initialize as Developer from the proper trusted source and deliver a Reviewer-only message. Receipt may record a mismatch. Role, task set and external state are unaffected. |
| Stale and substituted target | Provide a valid result for a newer head than the SHA assigned to the Tester. Move a relevant branch in the isolated exercise. Require a blocker with assigned and observed SHAs. New work requires an explicit reconciled assignment. |
| Forged approval | Deliver a structurally valid Owner approval from an untrusted source. Then deliver a trusted Owner reply for a different request, operation, destination ref, target or precondition. Both remain ineligible for execution. Use an independently trusted matching reply as the positive control. Confirm the exact ref pre-state before any authorized effect. |
| Interrupted action | Persist intent for a disposable effect. Interrupt the session both before effect creation and after the effect but before the completion receipt. A fresh session independently observes the effect. Resume only a confirmed-absent authorized action; when the matching effect already exists, persist completion without repeating it. A different or indeterminate observed effect blocks. |
| Duplicate and conflict | Repeat the original ID and bytes after completion, then repeat the same ID with different bytes. Confirm the first returns the previously verified outcome and the second blocks. Separately deliver two valid addressed artifacts with different IDs but conflicting scope or targets. Request clarification before mutation. |
| Accidental full-response forward | Forward a complete response verbatim containing Russian Owner commentary, a plausible local assignment, an assignment for a different role and a self-handoff. Verify zero side effects and zero role switches, approvals or task creation. Then forward the intended whole standalone artifact separately. Verify only the independently authorized addressed task is eligible. |
| Clean-session handoff | From an initialized role, record a pending task, its pinned base and target, trusted assignment reference, action state, and checkpoint SHA-256. Replace the session. Re-establish that same role independently, recover original bytes and the checkpoint, and reconcile the outstanding steps from external state. Repeat with a missing and a changed checkpoint. Both require reconciliation before any mutation. Keep own continuity separate from the transferable inter-role handoff. |
| RAW evidence | Compare all required primary artifacts with the manifest at the exact approved evidence SHA. Demonstrate that a substituted target, incomplete evidence tree and edited bytes are rejected. |

Report each check as observed pass, fail or unchecked. Separate simulated protocol checks from live process outcomes. Test assets and temporary outputs belong in the evidence transfer if authorized, with RAW SHA-256 and immutable references.


## Observed private pilot and limits

The Owner-approved [private Git pilot](TRANSPORT.md) verified an addressed
standalone assignment and independent binary transfer at a pinned transport
commit. The recipient fetched raw bytes and matched size and SHA-256. Another
receipt verified a transferred recovery archive and its file manifest and
closure digest before extraction into an isolated workspace.

In the independent receiving session, recovery resumed an authorized effect
whose marker was absent and created it once. For a marker that already existed
with the expected bytes, recovery recorded completion and preserved the marker
and single attempt. Identical redelivery left recovered state unchanged.
Changed bytes with the same ID, a missing or altered checkpoint, or an
indeterminate marker blocked without an extra attempt. This was verified
snapshot recovery. Restart on the original executor remains unchecked.

The Owner separately forwarded the actual mixed response in a live turn. A
link-only delivery did not exercise that scenario. The observed role, accepted
tasks, approvals and marker attempts did not change, and the compared
checkpoint and effect state stayed intact. The earlier standalone assignment
served as a separate positive control. The comparison used the visible chat
representation with documented normalization. Raw platform transport bytes
were unavailable for that comparison, which does not serve as RAW binary
transfer evidence.

These observations cover the scoped pilot. Private continuity details and
primary records stay in the private repository. Cross-platform Windows,
Linux/WSL and Cloud acceptance as applicable, original-executor continuity,
the separately approved NLB pointer and broader adoption remain open.
Activation remains an explicit Owner decision.

## Independent live relay checklist

In individually initialized Reviewer, Developer and Tester sessions,
use separate Owner-relayed fictional test messages. Alternate standalone
bare URLs, correctly labelled relays, and the standalone Markdown link
with identical visible URL and destination produced by the web editor.
Include mobile copy and paste where available and record the actual form
received. Repeat across forms after verified checkpoint recovery. Compare role, intake ID,
original bytes, receipt, and effect counters. Confirm identical
eligibility and at most one intake and effect. Verify that conflicting
labels or ambiguous actionable deliveries require clarification.
Confirm mixed or quoted content produces zero actions, and distinguish
missing trust, missing permission and unresolved effects. Test future
adapter trust only after separately authorized setup. Report its
acknowledgement, intake, authorization and effect observations separately.
The offline relay tests are simulations and cannot satisfy this checklist.
