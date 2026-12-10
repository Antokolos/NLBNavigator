# Handoff for the NLB Reviewer

Issue #28, local candidate 1bb09eae84159944b37fc343814ee5ba89fe36a9, based on 6320d47c3ba55ffb7250af7ae80efd2c15a99871. The patch reconstructs the exact commit with the committer metadata in REVIEW_REPORT.md. The source changes cover the opt-in SDL script diagnostic and the isolated INSTEAD adapter only.

Review the successful event-to-snapshot pairs at SDL index 124 and INSTEAD seq 355, the SDL nested click at index 98, and the two rollback controls. The archive contains unchanged primary text streams, the verifier and the isolated fixture recipes. The marker establishes write order within the producer, and the verifier rejects missing or mismatched main snapshots. Historical traces still parse without the diagnostic stream. The intentionally unchecked branches are listed in REVIEW_REPORT.md.

The Reviewer can now review this candidate and issue the independent Tester assignment. If the Owner later authorizes publication, transfer the independent primary evidence in a dedicated evidence branch under AGENTS.md. Issue #87 remains outside this candidate.
