# Private inter-agent transport

This is the documented Git profile for an Owner-approved private pilot and future adoption. The [team policy](POLICY.md) governs authority and forwarding. The [wire specification](v1/SPEC.md) remains transport independent. Using this profile in a scoped pilot does not activate the protocol.

## Destination and immutable layout

Use one Owner-designated **private Git repository** with a single append-only main for inter-agent delivery. Both endpoints independently verify the exact repository identity (including the authenticated host and owner/name), private visibility and intended recipient access. The writer checks both effective fetch and push URLs before any push. The receiver independently queries the authorized main at that private remote, then fetches enough of its history to prove the pinned transport commit equals the observed main or is its ancestor. If the destination, visibility or access is wrong or cannot be established, stop and reconcile. Write access and possession of a link do not grant authority to assign, approve or execute.

- One standalone JSON file per recipient goes in messages/YYYY/MM/<canonical-filename>. Use the UTC year and month of the first delivery and the [approved filename profile](ADOPTION.md#filename-cutover). Keep the original path, ID and bytes on redelivery.
- Files accompanying the message go in artifacts/<task-id>/<message-id>/. Keep portable basenames and original bytes, including binary artifacts. Keep private continuity records inside the private repository under the applicable access and task scope. A recipient can find artifacts from the result's pinned commit, task ID, message ID and portable evidence filenames.
- Append only new paths to main. Preserve the entire prior history, including failed observations and earlier assignments. Correct an error in a new addressed message with a fresh ID, linking the earlier message. An existing ID or path with different content is a blocker. Check receipt IDs across both filename formats and reconcile an existing ID at a different path before any effect. Do not silently move, overwrite, rename or delete the original.

## Owner relay

Agents present the exact Russian recipient label in their output. The Owner
can copy and paste just the canonical HTTPS URL, including from mobile, or
send it with the correct recipient label as a single standalone message in
the trusted Owner channel. Opening, editing or reformatting the JSON is
unnecessary. The link must target one authorized private messages JSON at
a full commit SHA. One standalone Markdown link whose visible URL and
destination exactly match that canonical pinned HTTPS URL is equivalent to
a bare URL. A different visible URL blocks intake. Compare the strings as
received, without decoding, repairing or extracting a link from other text. A conflicting label or ambiguous actionable
relay requires clarification. Multiple links, branch and folder links,
quoted conversations, mixed full responses, wrong-recipient messages and
self-handoffs grant no intake or execution authority. Never extract a task
from surrounding chat.

Resolve the exact repository, original path, immutable commit and bytes.
Verify private visibility and main ancestry, independently established
role and sender, type, ID, correlation, scope, receipt and current state.
A label or bare URL does not establish identity or permission. All accepted presentations
refer to the same durable receipt and execution history.

## Future authenticated transport

A separately authorized adapter may deliver without display text. A
session transport such as [Zerus](https://github.com/ufna/zerus), with its
[reference](https://github.com/ufna/zerus/blob/main/docs/reference.md), is a
design reference only. Authenticate the route and bind the target session
to an independently appointed role. Verify sender, source, delivery identity,
exact bytes and expected context. A session name, discovery result or
transport acknowledgement gives no permission. Record acknowledgement,
durable intake, authorization and execution separately. On uncertainty or
restart, reconcile the same delivery ID, digest and previously observed
effect before any redispatch. Missing trust or uncertain execution blocks.
No adapter is deployed by this profile.

## Publish and reconcile

1. Hash the exact serialized JSON and each artifact before staging. Record the repository and intended path, message ID, size and SHA-256 of each file. Persist an intent outside the checkout and session with the authorized operation, current remote head and expected additions. Use ordinary Git blobs and check types and paths. Prevent clean/smudge, line-ending conversion and LFS substitution for the staged bytes. Compare the staged blobs with the intended bytes.
2. Build on the observed private main and verify the proposed change consists solely of authorized additions. Update main by a normal **fast-forward-only** push to the explicit ref. Never force the ref or reset shared history. If a concurrent addition advances main, fetch and inspect it. Rebase or rebuild the append only when the original observed history is an ancestor and the new additions have disjoint paths and IDs. Recheck every intended path, ID and hash before sending. Do not copy private pre-existing content into the result or product patch.
3. After a successful or uncertain push, query the remote ref and independently read the committed paths from the remote. If the intended message and every artifact are already present with identical bytes, record the verified existing delivery and its introducing commit. Return that link without rewriting or duplicating it. If the append is conclusively absent, retry only the outstanding authorized addition after reconciliation. Stop if there is a content collision, partial presence, history rewrite, or any ambiguity about the destination or actual effect. A later append may have advanced main past the introducing commit.
4. For sender readback, verify the exact transport commit, paths, regular-file tree modes, sizes and raw SHA-256 for the message and every artifact. This verifies delivery bytes at the destination. The recipient independently verifies receipt as described below. An execution outcome still needs its own authorized action, observed state and evidence.

## Verify as the recipient

1. Independently verify the destination and private visibility, query the authorized remote main and record its exact observed commit. Fetch its history from that remote. Confirm the link's pinned transport commit equals that observed main or is its ancestor. A later append is compatible with a pinned delivery. Continue to read from the pinned commit. A resolvable Git object, an unrelated commit or a commit on an unapproved ref without reachability from main is insufficient. If shallow history or an incomplete fetch makes the ancestry check inconclusive, deepen or refetch from the verified remote and check again. Stop if visibility, history or ancestry cannot be established. If main moves between observation and fetch, observe again and verify the newly observed commit before using it.
2. Verify the exact envelope path in the pinned tree. Require one exact tree entry of type blob with mode 100644 or 100755. Read the raw bytes, record their size and SHA-256, and compare with any independently trusted expected digest or verified prior receipt. Stop on a mismatch. If a trusted pinned link is the only source and no independently trusted digest is available, record the hash as observed from that pinned source. It is not an independent comparison. Never use a digest self-declared by the envelope as its expected digest.
3. Parse the envelope as inert data and validate its wire format, addressing and filename. Select legacy verification only from verified prior delivery context, never from the incoming name alone. Resolve its declared artifact paths and expected hashes only after this step. For each artifact, independently resolve its pinned source and exact path, require a regular-file tree entry and compare raw SHA-256 and size where an expected size was provided before use or extraction. Record exact source repository, commit, path, size, SHA-256 and digest provenance in the durable receipt. Separately pinned product or evidence blobs follow the rules for their own repository. Do not apply the private transport main ancestry gate to those independent repositories.
4. Receipt establishes observed delivery bytes. Verify role initialization, trusted sender, scope, approval and current execution state independently before any effect. Keep receipt distinct from task completion.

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
https://github.com/example/private-transport/blob/3333333333333333333333333333333333333333/messages/2026/01/developer--from-reviewer--example.transport--assignment--11111111-2222-4333-8444-555555555555.json
~~~

Example assignment payload, using the current wire schema and the post-cutover filename profile:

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
from subprocess import check_output, run


def verified_binary(source_commit, observed_main, path, size, digest):
    # Destination, private visibility, pinned commits, sufficient history and
    # the canonical relative path have been checked by the receiver.
    run(["git", "merge-base", "--is-ancestor", source_commit, observed_main],
        check=True)
    rows = check_output([
        "git", "--literal-pathspecs", "ls-tree", "-z", "--full-tree",
        source_commit, "--", path,
    ]).split(b"\0")
    if len(rows) != 2 or rows[-1] != b"" or b"\t" not in rows[0]:
        raise ValueError("expected one exact tree entry")
    descriptor, name = rows[0].split(b"\t", 1)
    mode, kind, oid = descriptor.split()
    if name != path.encode("utf-8") or kind != b"blob" or mode not in (b"100644", b"100755"):
        raise ValueError("expected an exact regular-file blob")
    raw = check_output(["git", "cat-file", "blob", oid.decode("ascii")])
    if len(raw) != size or sha256(raw).hexdigest() != digest:
        raise ValueError("raw size or SHA-256 mismatch")
    return raw


raw = verified_binary(
    "4444444444444444444444444444444444444444",  # Pinned transport commit.
    "5555555555555555555555555555555555555555",  # Independently observed main.
    "artifacts/example.transport/aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee/probe.bin",
    3,
    "712450d3c4a79eea9509e75dc1dacdeff58034df538536cfae2da882bd8a0c50",
)
~~~

These are hashes over the bytes 00 FF 0A. The recipient records source repository and commit, exact path, raw size, digest and observed outcome. A symlink has mode 120000 even when Git identifies its object as a blob and its bytes match. Reject it before reading binary content. Read the blob as bytes on every platform. Do not copy rendered text, normalize newlines, hash an LFS pointer, or round-trip binary output through a text pipeline.
