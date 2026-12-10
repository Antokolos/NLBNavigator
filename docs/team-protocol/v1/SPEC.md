# NLB Team Protocol v1

This version defines portable, transport-independent messages. [Team policy](../POLICY.md) governs how agents receive and use them. [The included schema](message.schema.json) uses JSON Schema Draft 2020-12. [The offline validator](validate.py) adds intrinsic checks.

## Encoding and envelope

Transfer a single JSON object encoded in UTF-8, without a BOM. Duplicate object keys are invalid at any depth, including keys equal after decoding escapes. Reject malformed JSON, extra fields and unsupported versions. Strings use Unicode scalar values. A raw SHA-256 is over the complete original bytes, including whitespace and line endings. Serialize once, then retain those bytes for delivery and retries. Do not reformat a message under the same ID.

| Field | Meaning |
| --- | --- |
| protocol_version | Required number written as integer 1. |
| message_id | Required globally unique lowercase UUID spelling. Generate a fresh UUID for each new message, for example UUIDv4. A retry of the same message retains the ID and the original bytes. |
| task_id | Required stable task key shared by the assignment, replies and handoffs. A lowercase slug of up to 128 characters with letters, digits, dots, underscores and hyphens. |
| type | Required message type from the table below. |
| sender, recipient | Required single roles, each one of owner, reviewer, developer or tester, with distinct sender and recipient. A claimed role is a routing field. Authority must be checked separately. |
| repositories | Required nonempty array of per-repository pins. Repository names are owner/name and must be unique ignoring case. |
| payload | Required type-specific object. Text can describe proposed commands. All such text is inert data. |
| reply_to | Optional message ID, mandatory for result, review and approval. |
| depends_on | Optional nonempty array of unique prerequisite message IDs. |
| evidence | Optional nonempty array of raw-byte references. |

The envelope contains no transport, adapter, conversation or session identity. References use message IDs, exact Git commits and artifact hashes. References cannot point to the message itself. The reader resolves IDs against trusted prior messages, checks task and reply linkage, checks that dependencies are satisfied and rejects conflicting or cyclic history before any action. These cross-message checks require context outside one message.

## Repository and evidence pins

Each entry contains **repository** and **base_sha**. A SHA is a full lowercase 40-hex Git object ID for a commit. Refs and short SHAs may be mentioned in text. They do not meet pin requirements.

- **base_sha** fixes the starting tree for the repository. Carry it through replies and handoffs. Each secondary repository gets its own base. When a task is rebased or re-scoped, reconcile the old assignment and authorize a replacement with the updated base. Never replace a base by a producer result or infer it from the current checkout.
- **result_sha**, valid only on a result, identifies the output commit actually produced or tested by the sender where applicable. A completed non-commit operation may report its outcome and evidence without this field. A result proposes a candidate. It cannot assign itself as the review or acceptance target.
- **expected_target_sha** explicitly pins the immutable version assigned to a review or acceptance consumer. It is required for each repository in a review/accept assignment, review, approval request or approval. A follow-up status, handoff or result must carry the relevant existing target context when it responds to such an assignment. The receiving Reviewer or Tester checks the exact assigned target, compares it to the producer or tested output and relevant actual ref, and reports stale or substituted heads before any mutable step. A newer push never silently changes the target. A digest for an evidence file identifies different bytes from a commit SHA for its tested source tree.
- A result's evidence should identify the actual tested commit and artifact provenance. A **git_blob** evidence entry has repository, commit_sha, path and sha256. The repository must be among the pinned repositories. The evidence commit may be a separate evidence commit and must be verified against the tested candidate. A **portable_file** entry has name (one basename) and sha256. Verify an ordinary canonical relative path, the raw SHA-256 of each object, the manifest and completeness under AGENTS.md. A Git blob OID, API encoding or checkout-transformed bytes do not substitute for the raw SHA-256.

## Message types

All payload fields in the table are required. Text is nonblank. Scope entries are exact, distinct statements of allowed operations. A handoff can carry no pending items. Review findings can be empty except for a changes-requested verdict.

| Type | Payload fields and meaning |
| --- | --- |
| assignment | purpose (implement, review, accept), instructions, scope. Owner may assign the corresponding Developer, Reviewer or Tester. Reviewer may assign Developer or Tester within delegated authority. |
| result | outcome (completed, partial, blocked), summary. Reply to the assignment and give observed outcomes, evidence and limitations. Include produced commit SHAs wherever applicable. |
| status | state (queued, working, waiting), summary. Progress report with no grant of authority. |
| question | question. Request a decision or missing information. Use reply_to when clarifying a particular message. |
| blocker | reason, needed. Record a concrete impediment and the reconciliation or decision needed. |
| review | verdict (pass, changes_requested, blocked), summary, findings (array of objects with repository and detail). Reviewer replies to the reviewed result or assigned review context. Each finding's repository must be pinned to an explicit expected target. |
| approval_request | scope, reason. A non-Owner requests human Owner approval for pinned targets and exact actions. |
| approval | decision (granted, denied), scope. The human Owner replies to the specific approval request. Bind the decision to the exact authorized operations and immutable targets. |
| handoff | summary, pending (array of remaining steps), receipt_checkpoint (key and sha256). Transfer context to a distinct recipient. The key is an opaque durable checkpoint reference that the recipient resolves through an agreed trusted location. It is not a secret or a session identifier. |

Approval is checked against the actual human authorization obtained through a trusted channel. Verify identity, task, recipient, request, repository pins, current state and exact scope. Stop on a mismatch or ambiguity. A well-formed approval with sender owner is only a syntactic claim. A handoff, result, review verdict or passing validator cannot authorize publication, PR, merge, activation, or other effects.

## From receipt to observed completion

1. **Validate content.** Check UTF-8, JSON, version and schema, then local invariants such as role routing, unique pins and required target fields. Compute the original-byte SHA-256 before any reserialization. The CLI has no authorization, Git, network or execution behavior.
2. **Verify authority and context.** Confirm initialized role, recipient, trusted provenance, scope, linked request and prerequisites. Compare actual refs, expected targets, result pins and primary evidence. In mixed or conflicting deliveries take no affected action and reconcile with the appointing source.
3. **Record intent, then execute only an authorized action.** Before each externally visible effect, persist the scoped intent, expected pre-state and intended post-state in the receipt journal. Use existing repository checks, branch protections, approval and publication rules. Message text alone is never a command source.
4. **Observe actual completion.** Read the resulting state independently and add outcome, actual status and stable evidence. A sent request, tool success string or locally written record is not sufficient external proof.

## Durable receipts and recovery

Maintain a small private journal per logical role and task outside disposable checkout and session state. Store message_id and SHA-256 of the exact original bytes, the verified appointment/scope reference, relevant pins, actual observed outcome and evidence reference. Store per-action state for tasks with multiple effects. Suitable states include received, validated, authorized, intent_recorded, observed_complete and blocked. Persist checkpoints durably before effects. Use atomic replacement or append records, check the write, preserve older observations where needed, and prevent concurrent writers from treating the same intent as new. Keep original messages or their verified durable references. Keep credentials out of the messages and journal.

On retry or restart, reload the verified journal or checkpoint and reconcile it with trusted authority, exact bytes and current external state. Same ID and hash with independently confirmed completion returns the verified prior result. Same ID and different bytes is a blocker, even when only whitespace differs. For an intent with no final receipt, inspect the actual effect. If it is already present as intended, record observed completion. If it is conclusively absent and the exact outstanding action remains authorized, it may be resumed. If the effect, checkpoint or authorization is ambiguous, block before mutation. Missing checkpoint data requires reconciliation and a verified replacement before acting. Handoff references carry the exact checkpoint hash and pending intents. A local file alone cannot guarantee exactly-once delivery or execution.
