# Wire v2 preflight 1.0.0

This optional check compares a role manifest with an independently committed stream of visible requests. Use CPython 3.12 (tested with 3.12.10). Only the standard library is required. It performs no training or inference.

**Direct calls to the R138 trainer (`core/train.py` or its `prepare` function) do not enforce this preflight.** The trainer checks distinct in-range positions. This wrapper also requires the precise starting offsets of both inventory entries. Running the CLI separately cannot prevent later file replacement.

## Check the implementation

From this directory in a clean checkout, run the following command.

```sh
python -I -S -B test_wire.py
```

The four tests generate fictional strings in memory for each supported adapter separately. They exercise framing, integrity, the 128-byte boundary, rejection before core preparation and group isolation. One control demonstrates that the same misplaced offset passes direct R138 preparation and fails through the wrapper.

## Verify one split

```sh
python -I -S -B strict_wire.py DEVICE SPLIT DOCUMENT VISIBLE EXPECTED_SHA256
```

Choose one adapter (`switch` or `camera`) and one split (`train` or `roster`). Keep roster custody separate. DOCUMENT and VISIBLE are file names. Obtain EXPECTED_SHA256 independently before the manifest is created. Use lowercase SHA-256 of the ordered visible bytes including line endings. Computing this value from the submitted file at check time defeats the commitment.

Require exit 0 and a JSON receipt containing version, device, split, count, manifest, visible and adapter. Compare the receipt to trusted commitments. The manifest digest covers the parsed object serialized as sorted compact ASCII JSON. Record the raw document digest separately for exact file identity. Reject the entire split on failure.

## Contract

- DOCUMENT is UTF-8 JSON with exactly `device`, `split`, `adapter` and a nonempty `records` array. Use `strict_wire.pin(strict_wire.adapter(device))` for the adapter. Duplicate keys fail.
- Each record contains `device`, `group`, `id`, `input` and `positions`. IDs and payloads must be unique within a split. IDs and groups use 1 to 96 ASCII letters, digits, dots, underscores or hyphens. Exclude `.` and `..`.
- Training rows also require two ordered `labels` drawn from `target`, `protected` and `neutral`, with at most one target. Roster rows must omit labels.
- VISIBLE contains one line per record in order, terminated by LF or CRLF. Each payload must match the input exactly and contain 1 to 128 printable ASCII bytes. Preserve case and whitespace.
- Two pipes separate two inventory entries and a request. Each entry starts with an ID and may include comma-separated aliases. See [positions and syntax](strict_wire.py) for the accepted names, references and clauses. Positions are JSON integers in order, zero and the byte index immediately after the first pipe.

## In-memory use

`validate(device, split, document_bytes, visible_bytes, commitment)` returns the checked document. For trusted preparation, pass two such byte triples to `prepare(core, device, train_args, roster_args, plan)`. Independently verify the core before importing it in a clean process. The wrapper validates both inputs before passing the parsed objects to R138, which checks plan commitments and split isolation. A launcher must retain that binding through execution.

This check cannot establish label correctness, inventory completeness, legitimate aliases, absence of hidden cues, ancestry or eligibility for training.

| Source | SHA-256 |
| --- | --- |
| [strict_wire.py](strict_wire.py) | `b24ed90d0a0426de6d80b4a9d6ab80a6233082dfb7aa4c23a061b00d49933a2a` |
| [R138 trainer](../core/train.py) | `63d998981060e8f0fad2c2e3e76cb9d021c201610bd03d29d0c01161359e01f7` |
