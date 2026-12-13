# Adoption and local checks

NLBNavigator is the canonical source. The reviewable v1 candidate starts at NLBNavigator main 6320d47c3ba55ffb7250af7ae80efd2c15a99871. The NLB pointer change uses Antokolos/NLB master baseline c81a500a96c0389486ac9abe301297d44c676975. Recheck both actual refs for every separately assigned step. A moved branch requires reconciliation before changing the assigned base.

1. Review the local canonical change first. The Owner separately authorizes publication and any PR. The Reviewer independently checks the exact candidate and assigns the Tester an immutable acceptance target. Preserve all outstanding approval and RAW evidence requirements. The Owner alone decides ready and merge.
2. After the canonical merge, obtain a separate assignment for NLB. Pin the approved **merged, immutable NLBNavigator revision** in the NLB entry point. Use a full-SHA link to the canonical policy and protocol entry index. Check NLB AGENTS.md and applicable role instructions in that assignment. Open and review the pointer change separately with Owner permission. Do not copy a mutable parallel policy to NLB or pin an unmerged candidate.
3. Verify both entry points and complete independent [acceptance](ACCEPTANCE.md) on Windows, Linux, WSL and Cloud as applicable. Pilot a real result transfer and an independently pinned cross-project assignment. Preserve the raw message bytes, canonical/secondary refs, exact target and journal checkpoint through a clean-session handoff. Report unsupported platforms or missing evidence.
4. Continue standalone, recipient-labelled English text during migration. For a scoped trial, the Owner may approve the [private Git delivery profile](TRANSPORT.md), with independently verified receipt and pinned links. The Owner explicitly activates v1 after the review, pointer and acceptance gates. Publication or merge does not activate the protocol. An authenticated shared inbox, orchestrator and Zerus adapter are outside v1.

## Filename cutover

1. Deploy readers first for both NLBNavigator and NLB. Keep their existing
   producer naming profile until the Owner authorizes the cutover. Test the
   next-profile reader with strict new examples and explicit verification
   of historical deliveries from pinned prior context. Existing transports
   keep using the currently approved profile before cutover.
2. After review and reader acceptance, the Owner records the explicit
   cutover boundary, including the applicable transport, last pre-cutover
   delivery context and the reader and producer revisions. Apply the new
   name only to first deliveries after that boundary. Activation and the
   filename cutover are separate decisions.
3. Verify NLB's canonical pointer update separately against the approved
   merged NLBNavigator revision. Keep historical paths, IDs and bytes on
   redelivery in both projects. Use the same ID-based receipts across
   profiles. An alternate filename never creates another delivery or effect.
   If reader compatibility or boundary verification fails, stop and
   reconcile the rollout before any affected delivery.

The default CLI in this candidate targets the new profile. Generate a new
basename with `validate.py --print-filename <input.json>`. To check a
historical file, first verify its original path and raw SHA-256 against
the pinned prior delivery, then pass that digest explicitly. This
synthetic fixture illustrates legacy validation:

~~~sh
python3 -B docs/team-protocol/v1/validate.py --legacy-sha256 b895a86cfeabb57b8a058c04f1c5a493950bab161e0572fb37bb2c53608656ea docs/team-protocol/v1/examples/legacy/reviewer--fixture.nlb.protocol-87--status--f67ef1d8-f523-4dc6-a6c3-000000000003.json
~~~

## Offline validator

Use Python 3.9 or newer with the release's bundled Draft 2020-12 schema and jsonschema 4.18 or newer, below 5. No other validator package is required directly. Use a pre-provisioned environment, or prepare a wheelhouse for each target platform and Python version. Install from local wheels if network access is unavailable.

From the repository root on Linux, WSL and Cloud:

~~~sh
python3 -m pip install --no-index --find-links /path/to/wheelhouse -r docs/team-protocol/v1/requirements.txt
python3 -B docs/team-protocol/v1/validate.py docs/team-protocol/v1/examples/valid/developer--from-owner--fixture.nlb.protocol-87--assignment--f67ef1d8-f523-4dc6-a6c3-000000000001.json
python3 -B docs/team-protocol/v1/validate.py docs/team-protocol/v1/examples/invalid/duplicate-key.json
python3 -B -m unittest discover -s docs/team-protocol/v1/tests -v
~~~

From the repository root on Windows PowerShell:

~~~powershell
py -3 -m pip install --no-index --find-links C:\path\to\wheelhouse -r docs/team-protocol/v1/requirements.txt
py -3 -B docs/team-protocol/v1/validate.py docs/team-protocol/v1/examples/valid/developer--from-owner--fixture.nlb.protocol-87--assignment--f67ef1d8-f523-4dc6-a6c3-000000000001.json
py -3 -B docs/team-protocol/v1/validate.py docs/team-protocol/v1/examples/invalid/duplicate-key.json
py -3 -B -m unittest discover -s docs/team-protocol/v1/tests -v
~~~

Use an already provisioned interpreter or an isolated environment for installation. Validation and tests use only local files, with no fetching of remote schemas. A dependency or setup failure is a blocker for that check.

| CLI exit | Meaning |
| --- | --- |
| 0 | Message conformance passed. Output includes the message ID and SHA-256 of the original bytes. |
| 1 | Input bytes fail UTF-8, JSON, version, schema or intrinsic invariants, or the selected filename or expected legacy digest does not match. |
| 2 | Invocation, file read or validator setup failed. |

Exit 0 is evidence of conformance only. Preserve the standalone wire artifact's bytes through transfer. On Windows, prefix manual digest checks with Get-FileHash -Algorithm SHA256 and pass the file path, or read the file in binary mode. Avoid PowerShell text pipelines for raw hashing.
