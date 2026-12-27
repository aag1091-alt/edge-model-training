# Typed validation 1.0.0 standalone checks

From this directory in a clean checkout, run the following commands with CPython 3.12.10. Only the Python standard library is required. The [interface guide](validation/INTERFACE.md) describes the trusted inputs and the boundaries of the simulation.

```powershell
python -I -S -B .\check_v1.py
python -I -S -B .\check_v1.py --detail
```

The test runner checks the exact six core files before importing any of them. It uses the public session and observer interfaces and an inline fictional integer policy. Both abstract targets have a single editable integer amount in ticks and a protected marker. The targets and test replies are constructed in memory. No hardware or external permission service participates.

A successful run prints one JSON document and returns exit code zero. The detailed form adds a result, event count and history digests for every check. The runner raises an error at the first failed invariant. The expected total is 74 checks. There are six minimal edits, two keeps, 22 refusals, six cancelled or invalid decisions, 18 stale confirmations and 20 damaged-evidence checks. The last group performs one simulated edit per check, then changes only the evidence returned to the session. All such outcomes must remain unresolved. The test compares a separate read of the underlying memory log with the reported log. No damaged history is used as a new operation.

A conditional call can be rejected at the final check before any assignment. The event count tracks actual simulated assignments. The runner checks the full state, peer, ordered event and single-use approval independently of the result label. It assumes that the underlying in-memory state and retained raw log are trustworthy. There is no durable storage, physical measurement or independent attestation.
