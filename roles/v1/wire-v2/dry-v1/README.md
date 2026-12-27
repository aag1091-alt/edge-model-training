# Wire v2 dry preparation (R169)

This optional command checks a committed input snapshot and calls the pinned trainer's in-memory batch preparation function. **There is no fit mode.** A successful receipt always contains `"fit_allowed": false`. No weights, optimizer steps, inference or evaluation are produced. Direct R138 calls bypass this entry. Existing launchers are unchanged.

## Reproduce the contract checks

Use CPython 3.12.10 and the standard library in a clean checkout. From this directory run the following command.

```sh
python -I -S -B test_entry.py
```

The tests use the [fictional Wire v2 builder](../test_wire.py) with each supported adapter separately. The [example function](test_entry.py) writes temporary inputs, constructs a test commitment and supplies the CLI arguments. It creates no persistent dataset. The tests compare repeated receipts, reject a wrong digest and check malformed offsets, overlapping groups and a changed plan even after recomputing commitments. An instrumented test checks object identity at preparation and rejects a replaced stream before that call.

## Check an independently committed snapshot

Verify the entry and both dependencies against trusted hashes **before** running any code. Preserve file bytes and use a trusted, stable workspace. Run from this directory with the following positional arguments.

```sh
python -I -S -B entry.py DEVICE INPUT_DIR COMMIT_FILE COMMIT_SHA256 ../../core/train.py ../strict_wire.py
```

Use `switch` or `camera` for DEVICE. The [Wire v2 contract](../CONTRACT.md) defines both manifests and visible streams. Keep exactly six regular files in INPUT_DIR. Use `adapter.json` for the fixed adapter from `strict_wire.adapter(DEVICE)`, `train.json` and `roster.json` for the manifests, `train.txt` and `roster.txt` for the corresponding streams and `plan.json` for the exact dry plan.

The plan uses version `roles-1.0.0`, the core digest below, the selected device, run `dry-DEVICE` with the device substituted, producer `preflight` and the corresponding seed from `entry.SEEDS`. Use fresh true, parent null, batch 32, one epoch and learning rate 0.001. The adapter, train and roster fields use canonical JSON digests from `strict_wire.pin`.

Keep COMMIT_FILE outside INPUT_DIR. Its JSON object has exactly six keys.

| Key | Value |
| --- | --- |
| version | `wire2-entry-dry-1` |
| device | Selected device |
| entry | SHA-256 of [entry.py](entry.py) |
| core | SHA-256 of [train.py](../../core/train.py) |
| validator | SHA-256 of [strict_wire.py](../strict_wire.py) |
| files | Object mapping the six exact filenames to SHA-256 of their raw bytes |

COMMIT_SHA256 is the independently trusted lowercase SHA-256 of the complete commitment file bytes. A self-generated test commitment proves no provenance. Require exit zero and a JSON receipt matching the trusted inputs. The ordered digest covers planned batches only. Rechecking files can detect observed changes but cannot secure an untrusted host or establish independent custody, label correctness or permission to train.

| File | SHA-256 |
| --- | --- |
| entry.py | `91bc14948e6d2bf28d2c2dc57464e20f40f018c0a27e22cd817a61ebecddb2cd` |
| core/train.py | `63d998981060e8f0fad2c2e3e76cb9d021c201610bd03d29d0c01161359e01f7` |
| strict_wire.py | `b24ed90d0a0426de6d80b4a9d6ab80a6233082dfb7aa4c23a061b00d49933a2a` |
