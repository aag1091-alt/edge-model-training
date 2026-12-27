# Role trainer v1

This CPU reference implementation predicts one role at each specified candidate position. A single invocation trains from scratch for one device. The trainer cannot operate a device. No device records, pretrained weights or hidden evaluation cases are included.

## Check the input contract

From this directory run `python -I -S -B test_contract.py` with Python 3.12. The test uses artificial character sequences. It checks both token formats, padding, final partial batches, isolation between training and prediction, and rejection of invalid source, label and position records. It performs no training.

## Reproduce the CPU smoke test

Use a clean copy on Linux with Python 3.12, NumPy and PyTorch. The original test used Python 3.12.3 and PyTorch 2.14.1+cu130 with the GPU hidden. No download is needed after dependencies are installed.

```sh
export CUDA_VISIBLE_DEVICES=-1 HF_HUB_OFFLINE=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export NETCONFIG_RUN_DIR="$PWD"
export NETCONFIG_OUTPUT_DIR="$PWD/out"
mkdir "$NETCONFIG_OUTPUT_DIR"
nice -n 10 python -I -B probe.py
```

The probe creates a new `inputs/` directory, generates five training sequences and three unlabeled sequences, and checks six optimizer steps across two epochs. It checks the checkpoint digest and requires scores to match after a reload. The final line starts with `toy verified`. Use a new directory for each run. See `out/proof.json` for the step and batch hashes. File hashes can vary with the environment.

## Optional Wire v2 preflight

Use the [Wire v2 contract and tests](wire-v2/CONTRACT.md) to verify exact entry positions and independently pinned visible bytes. Direct R138 calls do not enforce this preflight. The optional [dry preparation entry](wire-v2/dry-v1/README.md) checks a committed snapshot and prepares batches without training.

## Use with a separate adapter

The four inputs are `adapter.json`, `plan.json`, `train.json` and `roster.json`. See [probe.py](probe.py) for the complete input builder and [core/train.py](core/train.py) for validation. Positions are distinct zero-based indices into unpadded input. Labels follow that order and are present only in training. Groups cannot span the training and prediction sets. The caller is responsible for provenance and the semantic meaning of the group IDs.

For a real comparison, precommit the plan and cold-start digest independently, then invoke `core/train.py DEVICE PLAN_SHA256 INITIAL_STATE_SHA256` under the same CPU restrictions. Each task needs a fresh model and optimizer. Keep the prediction roster, scoring and oversight separate from training. The toy producer checks internal consistency only. It cannot demonstrate independent replication or task accuracy.

Pinned trainer SHA-256 `63d998981060e8f0fad2c2e3e76cb9d021c201610bd03d29d0c01161359e01f7`.
