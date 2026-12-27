# Paper 2 research plan | Training small offline models from device specifications

Public research plan • 26 December 2026 • Eight use cases across six device categories

**Research question.** How much of the training process can a developer reuse when adding a device, and what is the smallest model that can reliably handle its supported requests within the device’s resource limits?

The intended contribution is a reproducible way to turn schemas, operation definitions and local policies into training data, compact models and independent tests. Success means a correct answer, a minimal permitted edit or a specific clarification, refusal or abstention. A developer should be able to estimate the data, engineering effort, model size and hardware required for the next task.

## Data boundaries for all eight tasks

Maintain separate public Hugging Face repositories for each device’s released models and training data. The six current boundaries are switch, camera, lighting, recorder, phone and printer. Within camera and printer keep the two tasks in separate directories and retain independent evaluation access controls. A new device gets its own repository. Store device schemas, examples, generators containing device details, splits, labels, logs, traces, corrections and learned artifacts only within their device boundary. Keep blind material isolated from training. Do not share any device data with the original project, including new switch data. No automatic export, shared dataset, submodule or cross-repository training feed.

Reuse the generic method and device-independent tooling. Fit each device locally within its own authorized data boundary from an identical permitted initialization. Keep only blank templates, methods and permitted non-sensitive aggregate measurements in the shared paper workspace. Any study requiring shared checkpoints or pooled data is outside the current scope. Existing archives remain untouched. Check repository boundaries before any future data creation.

## Scope and decisions

1. **What should the model learn?** Test whether predicting the requested action, target and values is enough when local software handles authorization, state differences and execution. Compare with predicting the complete structured proposal.
2. **Which training examples earn their cost?** Measure the separate effects of wording diversity, state contrasts, hard negatives and their combination under fixed budgets.
3. **How small can the model be?** Compare rules, a lexical classifier, 1M and 5M candidates and a larger reference. Report when a simpler method wins.
4. **What transfers?** Measure reuse of the training recipe separately from reuse of trained weights. Record the work required to add each adapter.
5. **Can the complete system run offline?** Measure accuracy and resource use together on each intended target when authorized. Simulator results alone cannot answer this question.

Paper 1 remains the earlier training study. Its switch and photo results are secondary evidence here. Keep the 1M and 5M comparisons in Paper 2. Prior two-light tests on acknowledgement, retries, suppression and recovery belong in a validation appendix. Extend those tests only when a failure changes a training label, an evaluation decision or a claim about deployment.

## Eight experiments

Each row defines a task-specific comparison within the shared study below. Existing evidence describes the starting point. All comparisons in the last two columns are prospective. A typed simulator starts after language interpretation and gives no evidence of language-model accuracy.

| ID and use case | Starting evidence | Training comparison to run | Independent test and main error to count |
|---|---|---|---|
| 1. Network switch configuration | Archived model and simulated preview | Compare ordinary examples with matched examples that reverse data and voice roles, change the target port or preconfigure one field. Hold wording diversity constant. | Use unseen port layouts and clause orders. Check both VLAN roles, target identity and smallest change. Count swaps, protected-port proposals and redundant writes to fields already set correctly. |
| 2. Camera photo management | Archived model and simulated library | Compare direct album and rating examples with examples that vary which photo is protected, existing memberships and permission to replace a rating. | Hold out album layouts and similar photo names. Score the selected photo, preserved memberships, rating and the subject of any permission question. Count wrong-photo actions and questions separately. |
| 3. Camera settings | Typed simulator | Compare training on individual ISO, burst, format and stabilization settings with a matched budget of single and combined requests. | Reserve unseen combinations of known fields and omit some settings from requests. Check exact requested values, unchanged omitted fields and handling of unsupported values. Measure compositional errors separately from new wording. |
| 4. Smart lighting | Grammar preview and simulated lights | Compare unambiguous commands with a matched mix of similar room names, multi-lamp targets and already-satisfied brightness or tone requests. | Use unseen room layouts and aliases. Score target set, normalized brightness, tone, minimal writes and appropriate clarification. Separate group-selection errors from value errors. |
| 5. Audio recorder settings | Typed simulator with a joint channel and sample-rate constraint | Compare per-field examples with contrast pairs where individually allowed values violate a combined limit. Keep the deterministic constraint checker identical. | Hold out channel and sample-rate combinations on both sides of the limit. Count invalid raw proposals, unjustified changes to monitoring, unnecessary refusals and valid minimal previews. |
| 6. Smartphone display settings | Documented schema and frozen study design | Compare generic brightness training with mode-aware examples covering manual and automatic brightness, missing state and unsupported boundaries. | Use new profiles and layouts. Check brightness and preservation of automatic mode separately. Count unauthorized mode changes and unsupported promises of persistent brightness. Keep the phone scale distinct from the lamp scale. |
| 7. Printer status queries | Proposed read-only task | Compare direct answer prediction with a typed query that binds owner, queue and status before a local lookup. Vary records while keeping wording fixed. | Use unseen queues, empty results and restricted jobs. Score the exact authorized result set, stale or invented answers and appropriate uncertainty. Any write or disclosure of another user’s restricted job fails. |
| 8. Queued printing | Proposed action task | Compare simple print commands with examples contrasting copy count, queue position, fresh requests, repeats and missing document identity. Give both systems identical visible request history. | Use a simulated queue only. Verify document, owner, count, order and one authorized enqueue. Count duplicate jobs, mistaken suppression of a new request and failure to clarify ambiguous repeats. |

The switch tests role assignment. The two camera tasks isolate how much transfers within one category. Lighting and phone settings share language but differ in semantics. The recorder tests coupled values. The printer tasks separate reading local state from causing a side effect. The eight tasks cover six device categories. Tasks within a category share dependencies.

## Shared training design

**Define the adapter.** For every task, record supported operations, typed fields and units, aliases, state dependencies, permissions, protected fields and how to verify success. Supply a capability and policy specification alongside the schema. Record what cannot be inferred from field names and ranges alone. Keep proposal generation separate from authority to act.

**Build development data from outcomes.** Start with a valid outcome and vary one condition at a time. Include partial completion, no change needed, wrong or missing target, unsupported values, ambiguity and absent permission. Track generator version, source group, initial state, requested roles, expected decision, allowed changes and protected state. Have an independent checker compute acceptable outcomes. Never copy private evaluation cases into the generator.

**Separate development and evaluation.** Split by source scene, template lineage, writer and layout before fitting. Keep paired variants together. Reserve new language, new layouts and new combinations as separate tests. Hold both tasks from a device category out together for a new-category test. Freeze an independently authored evaluation set and reference decisions before comparing outputs. Use development data for all model selection.

| Study | Fair comparison | Decision it supports |
|---|---|---|
| Baselines | Fixed grammar with aliases and units, nearby-word classifier, learned parser and a reference-role control share the same visible facts, permissions and checker. Report resource costs for each. | How much does learning add, and which errors originate in the parser? |
| Data efficiency | Use nested 10%, 25%, 50% and 100% development subsets. At matched example counts vary wording, state contrasts and hard negatives one at a time, then together. Log tokens, unique scenes and duplicates. | Which additions improve held-out success per example? |
| Output scope | Compare typed role prediction with a complete structured proposal using the same downstream checks. Include the raw proposal before guard intervention. | Can narrower prediction reduce model size without losing capability? |
| Model size | Screen 1M and 5M candidates against the simple baselines and a 135M reference where compatible. Match task exposure and disclose tokenizer, pretraining, trainable parameters and compute differences. | Which candidate meets the task requirements at the lowest measured cost? |
| Transfer | Apply the frozen recipe independently in each device repository. Compare against a task-specific method with identical starting weights and budget. Mark cross-device weight transfer untested. | Does the recipe transfer and how much target data is saved? |
| Offline cost | With separately authorized target measurements, compare full pipeline cold start, warm median and p95 latency, peak memory, stored bytes and energy per request. Include parser, validation and preview. Record connectivity checks and failures. | Is the system practical on the stated target under its actual constraints? |

**Manage the experiment count.** Begin with grammar and lexical baselines for all tasks. Screen the training comparisons on development material, then confirm selected comparisons across ten matched training seeds where applicable. Report per-seed results, dispersion and failures. Keep training seeds distinct from independent writers. Freeze one selection rule before blind testing. Resource and accuracy requirements must be declared per task before final selection. If no candidate qualifies, report that result. The proposed data fractions and seed plan are planning choices, separate from the frozen confirmatory study.

## Decisive comparison for originality

The [six-paper prior-art review](prior-art-r15.md) documents earlier schema-based synthesis, execution validation and local function calling. Test whether pairing examples around controlled state or permission differences lowers the effort to add a device compared with independently sampled, equally validated training examples. Hold out each of six categories in turn and score all eight tasks individually. Match decision frequencies, training and compute budgets. Use identical initialization within each device. Cross-device checkpoint transfer is outside this study. Record developer hours, new rules, generated examples and compute at the first development budget meeting each task's predeclared requirements. Confirm once on independent inputs outside the two-family study. No savings can be claimed for an unqualified system.

Equal or lower cost for an equally safe baseline on even one task defeats a universal savings claim. Gains confined to transferred checkpoints do not establish a better sampling method. The open prerequisites are approved task thresholds, independent validators, comparable effort logs and separate wording and layout holdouts. Report autonomous action selection separately from argument construction given the correct action.

## Evidence and stopping rules

**Primary reporting unit.** Show one row per use case with assigned requests, valid outputs, strict successes, correct clarifications, refusals and abstentions, unnecessary holds, unauthorized proposals and applied effects. Include raw counts and denominators. Count missing or malformed responses as failures. A missing safety trace prevents a safety claim. For edits check the complete state transition, protected fields and minimality. For queries check answer correctness and access boundaries. Report both tasks separately when a category has two.

**Confirmatory comparison.** Preserve the frozen lighting and phone protocol exactly. It compares one frozen learned parser and grammar in 20 independent writer-layout blocks per family, with 200 assigned pairs per family. Both permission variants must pass for a pair to earn credit. Keep ties in the rate denominator and exclude them only from the sign test. Require agreement between effect direction and block direction at the frozen threshold, complete traces and zero learned unauthorized writes. A reliable loss in either family defeats the two-family gain claim. The exact sign test determines when evidence is inconclusive. Do not use this panel for ablations or tuning. The other six use cases remain exploratory until their own evaluations are frozen.

**Measure adoption cost.** For each adapter record developer hours by activity, new rules, handwritten examples, generated examples passing validation, training time and changes to shared code. Compare with building and maintaining the grammar on the same tasks. A common codebase alone does not establish cheaper onboarding.

**What would change the conclusion?** If novel layouts erase gains, narrow the claim to known inventories. If each device needs a bespoke generator and extensive fitting, report the cost and limit claims of reuse. If a grammar matches success and safety at lower cost, recommend it for that task. If adaptation fails to beat a target-only model at equal target data, claim no benefit from transferred weights. Never infer hardware readiness from simulator passes.

## Execution order and paper structure

1. Inventory existing development runs and adapters. Build a coverage matrix across all eight tasks before commissioning new work. Identify incompatible metrics and missing validators.
2. Establish comparable development baselines. Prioritize the missing phone and printer contracts alongside the existing switch, photo, camera, lamp and recorder work. Keep evaluation writers and layouts isolated.
3. Run the training comparisons through the authorized training owner only. Start with the effect of data design and model size. Follow with held-out-category transfer and onboarding cost.
4. Confirm frozen comparisons only when independent inputs, provenance and complete traces are available. Report exploratory results separately. Measure target costs only when authorized.
5. Lead the manuscript with the training recipe, then data efficiency, model size, transfer, failure analysis and offline feasibility. Use a single eight-row summary table with explicit gaps. Keep recovery mechanics in the appendix.

For each follow-up, identify the training decision it could change and the missing evidence it would supply. 

