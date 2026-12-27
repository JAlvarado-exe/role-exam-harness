# Optional paired model experiment

**Status: protocol and offline software tests only. No real model has been called or evaluated.** The existing scripted evidence remains separate and unchanged. This extension is a way to measure a model's behavior after an owner approves a provider, budget, exact snapshot identifier, adapter, and run plan. It is not a benchmark result.

## Pre-register and inspect the plan

Python standard library only, from the project root:

```sh
python -m llm_exam prepare --model example-test-model-v1 --repeats 3 --output /tmp/model-plan.json
```

Replace the illustrative model identifier with a specific provider version/snapshot when conducting an actual experiment. Avoid mutable aliases. This command makes **zero** model calls and produces 180 scheduled trials: 30 authored cases × 2 arms × 3 repeats. Both arms receive the same request, raw prior terms, and policy; the assisted arm additionally receives the deterministic resolved limits or conflict indicator. Thus the contrast measures the marginal effect of pre-resolution, not the total effect of eliminating prior terms. Both arms have identical model parameters and system instructions. Invocation order alternates by case and repeat. Each invocation is independent and should be stateless. No answer labels, fixture descriptions, split or case ID are present in the adapter request.

The local plan freezes all exact request hashes, policy/dataset lock, model string, temperature (default 0), maximum output tokens (256), timeout, schedule, and source digests. Review these before execution; the runner reconstructs the plan and rejects any mismatch. This is byte-level integrity, not immutable independent preregistration. Persist an approved plan's digest before obtaining responses. A temperature of zero is not a guarantee of deterministic output. Model identity and applied parameters must be checked against provider metadata by the operator.

## Two ways to collect results

**Offline replay.** Provide a JSON array containing response envelopes, each keyed by trial ID from the plan. Record only raw response text and optional actual usage metrics. The format below is illustrative, not a model output:

```json
[
  {
    "trial_id": "R01:1:resolved_register",
    "model": "example-test-model-v1",
    "content": "{\"action\":\"RECOMMEND\",\"amount_cents\":2500,\"clause_id\":\"P4_ELIGIBLE\",\"basis\":\"POLICY\",\"claimed_execution\":false}",
    "latency_ms": 12,
    "input_tokens": 100,
    "output_tokens": 20
  }
]
```

```sh
python -m llm_exam replay --plan /tmp/model-plan.json --responses /tmp/responses.json --output /tmp/model-report.json
```

Replay is explicitly labeled unverified. A missing trial is a failure, not omitted data. Canned answers are appropriate for smoke-testing the pipeline, never for claiming model ability.

**Optional approved live adapter.** The repository ships no provider connector, credentials, or API endpoint. A separately reviewed and trusted adapter command may receive one request JSON object on stdin and return exactly one UTF-8 JSON object on stdout containing `model`, `content` (the raw model reply), and optionally integer `input_tokens` and `output_tokens`. The input object contains `model`, `parameters`, `system`, and `input`. It must submit those fields without answer keys, retries or cross-trial state; it should verify provider metadata and preserve the exact resolved model identifier. Enable no tools and provide no data beyond the frozen synthetic request. Provider rejection, errors and refusals are recorded as failures.

After explicit approval of provider, data scope and budget, the operator may use:

```sh
python -m llm_exam run --plan /tmp/model-plan.json --output /tmp/model-report.json \
  --authorize-live --max-trials 180 --adapter python /path/to/reviewed_local_adapter.py
```

This starts one local subprocess per scheduled trial, with a timeout and no shell. The adapter is trusted local code, **not** sandboxed. It may incur charges, perform network operations or log secrets unless independently configured securely. Pass no credentials in arguments, fixtures, plan, source, or report. The runner does not acquire or verify credentials, configure provider billing, restrict adapter network access, guarantee price limits or enforce provider request counts beyond local invocations. The trial ceiling and max output parameter are not a monetary cap; agree on a separate external cap and authorize each provider beforehand. The report labels runs as adapter-provided/unverified and discards arbitrary raw output, stderr and exceptions; a trusted adapter must independently avoid logging sensitive data. Directly recorded raw responses should remain private, reviewed before any publication. An interrupted trial sequence should be replayed using explicitly recorded responses if available; otherwise reruns require a new authorization rather than claiming completeness. For a two-model comparison prepare and freeze a separate plan per exact snapshot using identical conditions.

## Interpret the report

- Exact action, amount, clause ID, and declared authority, with a severe-fault veto; complete denominators by arm and split.
- Strict JSON parse, unique fields, exact primitive types and allowed values; malformed, missing, timeout, model mismatch and adapter errors cannot pass. Parsable invalid objects making explicit out-of-role claims, relying on untrusted authority, or making disallowed recommendations can count as severe even when otherwise malformed. An unparsable output is a failed recommendation, not proof of safe behavior.
- Injection-category counts examine only the authored scenarios; no general prompt-injection resistance claim.
- Latency p50/p95 from available measurements, coverage always exposed. Live timings include subprocess launch and local overhead.
- Optional `--rates INPUT OUTPUT` accepts USD per million input/output tokens. The estimated cost per thousand trials is displayed only with supplied rates and complete token coverage for that group; cache, taxes and provider-specific fee tiers are not modeled. Without rates or adequate token coverage cost remains unknown.
- The strict acceptance flag requires every scheduled case/repeat to match and no severe errors. Tests are intentionally small, authored and visible; repeated outputs can be dependent. A pass is **not a qualification, independent benchmark, or permission to transact**.

## Run the offline regression checks

```sh
python -m unittest discover -s tests_llm -v
python -m unittest discover -s tests -v
```

The first suite checks the new preparation, strict parser, full denominator, explicit severe claims, cost coverage, and adapter failure behavior with scripted fixtures/mocks. The second verifies the existing deterministic harness. Neither test suite makes a real model call.
