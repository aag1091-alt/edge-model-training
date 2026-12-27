# Typed planning 1.0.0

Offline planning over typed data. The only inputs are a typed intent, trusted capability definitions, authoritative state and one explicit permission. The function derives the delta or answer itself. There is no draft input, language parser, policy callback, adapter dependency, approval, action or storage API. This isolated source does not import or edit validation/v1.

Use `plan(intent, capabilities, state, permission)` with four plain JSON data structures in Python. For strict JSON input, run `python -I -S -B .\planning.py` with one UTF-8 JSON object per line. A request has exactly the four keys above. Every response is a single JSON line. Duplicate keys, floating-point literals, malformed UTF-8 and missing line endings are withheld. Use a trusted local caller with bounded input sizes.

## Data contract

| Input | Fields |
| --- | --- |
| intent | `op` equal to `set` or `read`, exact `target` label and `capability`. A set includes integer `value` and exact `unit`. A read includes `scope` equal to `mine`. A caller cannot supply an owner, draft, actor, old value or alternate scope. |
| state | Authenticated `actor`, `session`, nonnegative integer `revision` and `authority` generation, `complete` equal to true and a complete `targets` array. Every target has a `target` label, unique stable `identity` and `values` object keyed by capability. |
| capabilities | Same state `revision` and `items` array. Each definition is keyed by `identity` and `capability`. An `op=set` definition has `type=int`, `unit`, integer `min`, `max` and positive `step`. A read has `op=read`, `type=ordered_ids` and `scope=mine`. |
| permission | `actor`, `session`, `revision`, `authority`, `identity`, `op`, `capability` and boolean `allowed`. An affirmative grant covers only its operation and field within the declared domain. It supplies no desired value. |

Labels and units are nonempty visible ASCII without spaces and use exact case. Both current and desired scalar values must be integers on the grid starting at min, within inclusive bounds. There is no unit conversion, rounding or implicit field creation. For a read, the selected value has integer `count` and ordered `rows`. Every row contains exactly a unique `id` and `owner`. An explicit null owner means unowned. A missing owner withholds the entire result. All rows, including foreign rows, must be structurally valid. Only caller-owned IDs are returned in original order. No sorting, inferred privileges or fallback to the first target is allowed.

## Results

- `edit` contains one `changes` entry with target label, capability, unit, old and new value, plus `binding` with the chosen identity, actor, session, state revision and authority generation. This binding records input facts. It conveys no authority to execute.
- `keep` has an empty changes array. The selected value was already equal after authorization and validation.
- `answer` has revision and `ids`, including an explicit empty array on an authorized empty answer.
- `denied`, `clarify`, `unsupported` and `unverified` contain only status. Denial includes an absent or mismatched grant. Clarification covers incomplete intent or a non-unique label. Unsupported includes unsupported operations, unknown labels, fields or units and invalid requested values. Unverified covers incomplete, contradictory or invalid evidence.

Only one operation, one scalar field or a complete single-snapshot ID list is supported. The caller is trusted to supply authenticated, fresh, consistent, unfiltered data, permissions and capability facts. Matching generation numbers and row counts alone cannot detect a coherent stale snapshot, omitted records with adjusted count, falsified ownership or an inconsistent authority service. No live revalidation, pagination, multi-step changes, persistence or concurrency guarantees are provided.

## Local verification

Use CPython 3.12.10 and the standard library. Run from this directory. Verify the source digest before use.

    python -I -S -B -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('planning.py').read_bytes()).hexdigest())"

Expected SHA-256 for the repository bytes is `2fc568aa19e819f783508049248d51fc16926b7e1ff16d040ee5f82347e8279b`. Preserve LF line endings when checking out the source.

For a local consistency check, serialize the four inputs as one object with the keys above, followed by LF. Compare the complete decoded response with the return value of the Python function on the same inputs. Check each status explicitly. A successful process exit alone says nothing about the returned status. Supply only trusted plain data. The caller remains responsible for verifying the source and freshness of those inputs.
