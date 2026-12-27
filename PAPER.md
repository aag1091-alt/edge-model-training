# How much work does it take to add a device to a small offline language model?

Working paper · Study design · Results pending

## Abstract

A developer who has a device specification can enumerate valid commands. The harder question is which command a person intended, whether it is permitted, and whether anything needs to change. We propose comparing two ways to sample training examples while keeping the model and available information constant. The main outcome is the engineering effort required to meet independently specified quality and resource requirements. We describe eight tasks across six categories and a rules baseline that can win the comparison. The study has yet to establish a cost or accuracy advantage.

## What can be reused?

A shared procedure takes a schema, permitted operations, an inventory and a local policy. A task-specific adapter defines the effect of an operation and how to verify it. The learned component assigns roles to objects and values. Local code compares the proposal with current state and checks authority. This distinction allows a developer to measure how much of a result came from deterministic processing.

[Genie](https://arxiv.org/html/1904.09020v1) already generates training material from developer-supplied descriptions. [APIGen](https://arxiv.org/html/2406.18518v1) checks generated calls by execution. [TinyAgent](https://arxiv.org/html/2409.00608v1) demonstrates function calling on a laptop. The question here is whether the way we sample state and permission changes lowers the incremental cost of adding another task.

## Comparison

One training condition draws independently validated examples. The other groups requests around a single change in state, permission or target identity. Both receive the same schema, training budget and permitted inputs. We will fit models independently for each device. A deterministic grammar receives the same information. The [study plan](RESEARCH_PLAN.md) specifies task differences and separates new wording from new layouts.

A correct response may be a minimal change, an authorized answer, a clarification or a refusal. Each task needs an independent definition of success. Invalid or missing responses remain in the denominator. A safety record must cover the entire simulated operation. We will report action selection separately from argument accuracy and measure the full local pipeline on the intended target.

## Interpretation and limits

A method that fails qualification cannot establish savings. Startup costs may also reverse a marginal advantage. We will report labor, compute, corrections and failed attempts separately. A qualified alternative that matches or beats the proposed method on cost for even one task rules out a universal savings claim. The [prior-art comparison](prior-art-r15.md) describes the narrower evidence gap. No hardware deployment claim or eight-task model result is established here.
