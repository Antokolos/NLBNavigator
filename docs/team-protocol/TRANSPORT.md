# Private inter-agent transport

This is the documented Git profile for an Owner-approved private pilot and future adoption. The [team policy](POLICY.md) governs authority and forwarding. The [wire specification](v1/SPEC.md) remains transport independent. Using this profile in a scoped pilot does not activate the protocol.

## Destination and immutable layout

Use one Owner-designated **private Git repository** with a single append-only main for inter-agent delivery. Both endpoints independently verify the exact repository identity (including the authenticated host and owner/name), private visibility and intended recipient access. The writer checks both effective fetch and push URLs before any push. If the destination, visibility or access is wrong or cannot be established, stop and reconcile. Write access and possession of a link do not grant authority to assign, approve or execute.

- One standalone JSON file per recipient goes in messages/YYYY/MM/<canonical-filename>. Use the UTC year and month of the first delivery. Keep its original path, ID and bytes on redelivery.
- Files accompanying the message go in artifacts/<task-id>/<message-id>/. Keep portable basenames and original bytes, including binary artifacts. Keep private continuity records inside the private repository under the applicable access and task scope. A recipient can find artifacts from the result's pinned commit, task ID, message ID and portable evidence filenames.
- Append only new paths to main. Preserve the entire prior history, including failed observations and earlier assignments. Correct an error in a new addressed message with a fresh ID, linking the earlier message. An existing ID or path with different content is a blocker. Do not silently move, overwrite, rename or delete the original.

The Owner forwards one **commit-pinned link to the message file** under the actual recipient label from the team policy. Do not forward a branch URL, a folder of messages, a chat transcript, or a self-handoff. Use the same role initialization and trusted-sender checks as for standalone text. A commit proves which bytes were published. The receiver separately verifies why those bytes are an authorized assignment or decision.

## Publish and reconcile

1. Hash the exact serialized JSON and each artifact before staging. Record the repository and intended path, message ID, size and SHA-256 of each file. Persist an intent outside the checkout and session with the authorized operation, current remote head and expected additions. Use ordinary Git blobs and check types and paths. Prevent clean/smudge, line-ending conversion and LFS substitution for the staged bytes. Compare the staged blobs with the intended bytes.
2. Build on the observed private main and verify the proposed change consists solely of authorized additions. Update main by a normal **fast-forward-only** push to the explicit ref. Never force the ref or reset shared history. If a concurrent addition advances main, fetch and inspect it. Rebase or rebuild the append only when the original observed history is an ancestor and the new additions have disjoint paths and IDs. Recheck every intended path, ID and hash before sending. Do not copy private pre-existing content into the result or product patch.
3. After a successful or uncertain push, query the remote ref and independently read the committed paths from the remote. If the intended message and every artifact are already present with identical bytes, record the verified existing delivery and its introducing commit. Return that link without rewriting or duplicating it. If the append is conclusively absent, retry only the outstanding authorized addition after reconciliation. Stop if there is a content collision, partial presence, history rewrite, or any ambiguity about the destination or actual effect. A later append may have advanced main past the introducing commit.
4. For sender readback, verify the exact transport commit, path, file type, size and raw SHA-256 for the message and every artifact. This verifies delivery bytes at the destination. The receiver independently fetches that commit and verifies the same fields and expected hashes before parsing, using or extracting artifacts. Record the observations in a durable receipt linked to the original message. Receipt is evidence of byte delivery. An execution outcome still needs its own authorized action, observed state and evidence.

A message can refer to an already published source using a pinned Git blob reference. For artifacts added alongside the message, use portable_file evidence entries with the basename and raw SHA-256. The directory is derived from task and message IDs. Get the enclosing transport commit from the link after commit creation, and record it in readback or a later receipt. Do not embed the enclosing commit in bytes that determine it, include a manifest in its own hash, or put the digest of a receipt into that same receipt.

## Keep the four pins distinct

| Pin | What it identifies |
| --- | --- |
| Assignment base | The starting product or dependency tree assigned to the worker. |
| Expected review target | The immutable product revision independently assigned to the Reviewer or Tester. |
| Producer result | The product commit actually produced or tested, with its tree where needed. |
| Transport commit | The private commit containing the message and artifacts used for fetch and receipt. It may be different from a transport dependency pinned earlier in the assignment. |

In a receipt record both the exact transport source and the relevant product or dependency pin. Advancing the transport head does not substitute a new product review target, authorization or execution state.

## Synthetic examples

The following example is inert. All repository names and commit pins are fictional. A standalone assignment link would be labelled **Переслать NLB Developer** and would target this one file:

~~~text
https://github.com/example/private-transport/blob/3333333333333333333333333333333333333333/messages/2026/01/developer--example.transport--assignment--11111111-2222-4333-8444-555555555555.json
~~~

Example assignment payload, using the current wire schema:

~~~json
{
  "protocol_version": "1.0",
  "message_id": "11111111-2222-4333-8444-555555555555",
  "task_id": "example.transport",
  "message_type": "assignment",
  "sender": "reviewer",
  "recipient": "developer",
  "title": "Check a synthetic documentation update",
  "repository": {
    "repository": "example/product",
    "base_sha": "1111111111111111111111111111111111111111"
  },
  "dependencies": [
    {
      "repository": "example/private-transport",
      "base_sha": "2222222222222222222222222222222222222222"
    }
  ],
  "payload": {
    "purpose": "implement",
    "instructions": "Prepare a documentation-only draft in an isolated checkout.",
    "scope": ["Local documentation draft"],
    "constraints": ["Preserve the product schema and runtime"],
    "acceptance_criteria": ["Verify the documentation links"],
    "deliverables": ["Draft patch"],
    "evidence_requirements": ["Patch SHA-256 and check log"]
  }
}
~~~

For a separate synthetic result, a binary payload can be added at artifacts/example.transport/aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee/probe.bin. In the result, list a portable_file entry with name probe.bin and its hash. Suppose an already verified result link supplies the synthetic transport commit 4444444444444444444444444444444444444444. The following readback runs against a fresh checkout or bare repository that independently fetched that commit from the verified private destination:

~~~python
from hashlib import sha256
from subprocess import check_output

commit = "4444444444444444444444444444444444444444"
path = "artifacts/example.transport/aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee/probe.bin"
spec = f"{commit}:{path}"
assert check_output(["git", "cat-file", "-t", spec]).strip() == b"blob"
raw = check_output(["git", "cat-file", "blob", spec])
assert len(raw) == 3
assert sha256(raw).hexdigest() == "712450d3c4a79eea9509e75dc1dacdeff58034df538536cfae2da882bd8a0c50"
~~~

These are hashes over the bytes 00 FF 0A. The recipient records source repository and commit, exact path, raw size, digest and observed outcome. Read the blob as bytes on every platform. Do not copy rendered text, normalize newlines, hash an LFS pointer, or round-trip binary output through a text pipeline.
