# Training small offline models from device specifications

Can a developer add a new device task with less engineering work by training on carefully paired examples? This research project compares that method with a deterministic grammar and conventional sampling at matched budgets.

[Working paper](PAPER.md) · [Eight-task research plan](RESEARCH_PLAN.md) · [Prior work](prior-art-r15.md)

## Reusable evaluation tools

Run with Python 3.11 or later from this directory. The scripts require only the standard library and use hypothetical totals. No model training or device access occurs.

```sh
python qualification-check.py
python effort-check.py
```

The [qualification matrix](qualification-r18.md) defines the required evidence. The [effort protocol](effort-protocol-r16.md) and [blank ledger](effort-ledger-blank.csv) keep reusable infrastructure, device setup, human corrections and failed attempts separate. The scripts test eligibility rules and demonstrate how startup costs can reverse a comparison. They do not measure actual device performance.

## Device repositories

The links identify separate release locations. A repository may be empty while its artifacts are being prepared. The framework shares methods. Device training data and weights stay separate. Independent evaluation material is excluded.

| Device tasks | Model repository | Training data |
|---|---|---|
| Switch configuration | [Model](https://huggingface.co/aag1091/edge-switch-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-switch-data) |
| Photo management and camera settings | [Model](https://huggingface.co/aag1091/edge-camera-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-camera-data) |
| Smart lighting | [Model](https://huggingface.co/aag1091/edge-lighting-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-lighting-data) |
| Audio recorder settings | [Model](https://huggingface.co/aag1091/edge-recorder-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-recorder-data) |
| Phone display settings | [Model](https://huggingface.co/aag1091/edge-phone-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-phone-data) |
| Printer status and queued printing | [Model](https://huggingface.co/aag1091/edge-printer-model) | [Dataset](https://huggingface.co/datasets/aag1091/edge-printer-data) |
