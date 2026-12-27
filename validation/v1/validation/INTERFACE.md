# Typed validation 1.0.0

Standard CPython 3.12. Only the standard library is used. There are no device records, embedded policies, hardware clients or discovery mechanisms here. Use with trusted mock bindings only.

## Host responsibilities

Select a policy and a port independently of any request. Supply a trusted, already resolved intent separately from the proposed change. The proposal must never supply the independent intent or the trusted snapshot. A user's choice is required after review. The core does not parse language, authenticate actors or provision permissions.

`Session(port).preview(intent, draft)` validates under the port lock. Retain the session. The intent has exactly `target`, `capability`, `unit` and `value`. The independently supplied draft repeats those four fields and includes `identity`, `actor`, `session`, `revision` and `authority`. An approval is issued only on `preview`. Present the full review. Never let the submitter confirm its own proposal automatically. A new review replaces the old one. An already satisfied request returns `keep` without a write or approval.

`session.commit(displayed, response)` consumes the outstanding review, including on a bad answer. Supply the unchanged review and a separately entered exact approval phrase, or `CANCEL`. A verified change has a single assignment and independent complete state and event comparison. A conflict or refusal prevents a new write. Unverified effects return `unresolved` without retry or rollback. The session is in memory. The host must terminate it on operator handoff or timeout. No durable recovery or wall-clock expiry is provided.

`validate(policy, state, intent, draft)` performs the pure checks. `observe(before, after, edit, events)` compares the expected single transition against all retained data. These APIs confer no execution authority.

## Binding contract

A policy implements `fields()` and `permits(record, field, value)`. The first returns the trusted set of supported fields and bounds. The second can only veto. Each live rule has exactly `type` set to `int`, an explicit `unit` and inclusive integer `min` and `max`. Live bounds may narrow the trusted range. Booleans are invalid integers. Unknown fields are refused even if the snapshot lists a grant. Every value outside the approved assignment remains protected.

A port has a reentrant `lock`, `policy`, `read()`, `history()` and `conditional(expected, edit)`. A complete snapshot contains `actor`, `session`, `revision`, `authority` and `targets`. Each target maps to `identity`, `capabilities`, `grants` and `values`. Identities must be unique. History is append-only and records `target`, `identity`, `capability`, full `before` and full `after` for every assignment. A successful write increments the revision exactly once. Reads and events must be fresh, complete, correctly typed and independent of caller data.

`Memory` implements the port for simulations. The host must serialize authority changes under the same lock and advance generations even when restoring a grant. The boundary hook allows disposable tests to interleave a change immediately before compare-and-swap. A real implementation would need its own atomic conditional write and trusted readback. Any snapshot change can invalidate the review. Do not expose the port directly to an untrusted caller. A hidden or dishonest log cannot be detected by this interface.
