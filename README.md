# Training small offline models from device specifications

Can a developer add a new device task with less engineering work by training on carefully paired examples? This research project compares that method with a deterministic grammar and conventional sampling at matched budgets.

[Working paper](PAPER.md) · [Eight-task research plan](RESEARCH_PLAN.md) · [Prior work](prior-art-r15.md)

## Reusable evaluation tools

[Typed validation v1](validation/v1/README.md) checks proposed integer changes, one-use approvals and event histories with 74 standalone in-memory tests.

[Role trainer v1](roles/v1/README.md) includes the training loop, a CPU smoke test and a dependency-free check of how inputs become batches. It accepts one device specification at a time. The smoke test uses random symbols. Evidence of useful predictions on two real device tasks is still outstanding.

Run with Python 3.11 or later from this directory. The scripts require only the standard library and use hypothetical totals. No model training or device access occurs.

```sh
python qualification-check.py
python effort-check.py
```

The [qualification matrix](qualification-r18.md) defines the required evidence. The [effort protocol](effort-protocol-r16.md) and [blank ledger](effort-ledger-blank.csv) keep reusable infrastructure, device setup, human corrections and failed attempts separate. The scripts test eligibility rules and demonstrate how startup costs can reverse a comparison. They do not measure actual device performance.

## Device repositories

The links identify separate release locations. A repository may be empty while its artifacts are being prepared. The framework shares methods. Device training data and weights stay separate. Independent evaluation material is excluded.

| Device tasks | Model repository | Training data | Current release |
|---|---|---|---|
| Switch configuration | [Model](https://huggingface.co/aag1091/edge-switch-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-switch-data) | Classifier heads and 192 training records |
| Photo management and camera settings | [Model](https://huggingface.co/aag1091/edge-camera-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-camera-data) | Library only · classifier heads and 96 training records |
| Smart lighting | [Model](https://huggingface.co/aag1091/edge-lighting-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-lighting-data) | No artifact released |
| Audio recorder settings | [Model](https://huggingface.co/aag1091/edge-recorder-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-recorder-data) | No artifact released |
| Phone display settings | [Model](https://huggingface.co/aag1091/edge-phone-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-phone-data) | No artifact released |
| Printer status and queued printing | [Model](https://huggingface.co/aag1091/edge-printer-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-printer-data) | No artifact released |

The two historical releases contain fitted NumPy classifiers for frozen SmolLM2 135M features. They are separate from the proposed 1M and 5M experiments. Each model card describes its input features, output roles and archive checksum.
