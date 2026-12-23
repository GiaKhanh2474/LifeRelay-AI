# Engineering verification for LifeRelay AI 2.0.0

Release 22 December 2026. Source bcd50ad29ef3ac2559a29e7b325af2b4e960ddab. Python 3.12.16, SQLite 3.55.0, Linux x86_64, Node v24.24.0 for development checks.

The application was exercised locally on isolated SQLite files with synthetic data. The shipped Python suite includes 27 earlier checks and 20 v2 checks. All 47 passed. See tests.log and the executable test specifications under tests/. The cases directory includes individual traces for the earlier 27 tests. The follow-up checks are listed by name in tests.log and implemented in tests/test_v2.py.

| Feedback | Checks and evidence |
| --- | --- |
| 1. Road disruptions | test_feedback1_* covers seeded incidents, pre-pickup changes, continuity at node 11, blocked edge 11–12, crew change, suspended unit, handoff and new approval. |
| 2. Resource directory | test_feedback2_* verifies all five new-record types, persistence, version conflict, duplicate and invalid entries, actual route use and changes while Automatic is paused. |
| 3. Inter-province flight | test_feedback3_* covers night codes at both airports, expiry, refusal, late replies, overnight shifts, weather, authorization, landing and handover by the last team. |
| 4. Manual review | test_feedback4_* checks a single binary decision, denied roles, missing fields, rejection, escalation and mandatory flight review. |
| 5. Send and receive | test_feedback5_* links messages using the request ID. Refusal and timeout use the tests for airport replies as well as AT05. |
| 6. Four views | tests/check_templates.js constructs all four views for 50 saved states and 1,040 dialog variants. tests/check_client.js runs the client command functions against the Python HTTP service. The reset test prevents old decisions entering a new epoch. |

## Recorded exercises

The file waves.json aggregates 250 steps per seed, seeds 42 through 91 inclusive. The 12,500 steps produced 496 journey incidents and 126 completed simulated crew exchanges. Send and receive volumes can differ when requests expire, are cancelled, or remain pending at the measurement boundary. The script checks capacity, approvals, handover and escalation invariants after every step.

The legacy benchmark covers four single-pair policies, 30 common seeds and 12, 100 or 1,000 tasks per seed. The 133,440 rows in bench/paired_cases.csv.gz describe case-policy observations in that benchmark. It uses planner.solve for consistency with the prior release and does not measure multi-leg performance, clinical effectiveness or real-world savings.

## Verification boundary

Node tests run view functions with a stub document plus a real HTTP service for command checks. They do not measure browser layout, keyboard interaction or rendering performance. Map illustrations in the guide are rasterizations of the application's own route drawings. Windows, ARM64 and a full graphical browser session have not been tested. Independent human, clinical, security and production acceptance remain open. The exercise sends no real-world commands.

To repeat, use the commands in README.md with a writable copy. Event IDs and measured latencies vary. The manifest covers all payload files other than itself.
