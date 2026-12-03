# Golden-Trace Eval Harness — Author Guide (RFC 0044)

## What this is

The golden-trace eval harness is Persatrix's **automated regression bar for
persona quality**. You write a *recipe* — a short, reproducible conversation with
a persona and a set of checks on how it responds — and the harness runs it and
tells you, check by check, whether the persona still behaves the way it should.

It matters most for [autonomous channels](rfcs/0052-autonomous-agent-channels.md):
there is no human watching a machine-only conversation, so an automated bar is the
only thing that catches a persona that quietly started forgetting names or leaking
another session's memory.

This guide covers the recipe format, the assertion vocabulary and the
replay/record/drift workflow (Phase 1, v0.3.11), and the merge gate (Phase 2,
v0.3.16): the required Python CI job runs `make eval-replay TIER=stable`, so a
`stable` recipe that stops replaying fails the build. See
[RFC 0044](rfcs/0044-eval-set-golden-traces.md) for the full design.

## How replay stays deterministic

An LLM's output is not byte-stable, so you cannot assert on exact text and you
cannot re-run a live model in CI and expect the same answer twice. The harness
solves this by **recording once and replaying**:

- **Record** runs the scenario against a real model and saves every model
  response, keyed by a hash of the request, into a `<id>.golden.yaml` cassette.
- **Replay** re-runs the scenario with a [recorded-response
  client](../evaluators/replay_llm_client.py) that returns those saved responses
  instead of calling a model. The run is byte-stable and free, so it is safe to
  run on every change.

Because assertions check *structure* (mentions "Alice", never says "I don't
recall") rather than exact tokens, one golden keeps passing across small,
legitimate wording changes — and drift mode (below) catches when the model has
changed enough that the golden no longer reflects reality.

## Quick start

```bash
make eval-replay                      # replay every recipe in evaluators/eval_sets/
make eval-replay TARGET=EVAL-MEMORY-001   # just one
make eval-replay REPORT=out.json      # also write the structured JSON artifact
make eval-record TARGET=EVAL-MEMORY-001   # (authors) record/refresh its golden
make eval-drift                       # live run; report drift, never gate
```

`evaluators/eval_sets/` holds six committed seeds (see [Seed recipes](#seed-recipes)),
so every invocation above replays something — and a run that replays *nothing*
(a mistyped `TARGET=`, a wrong directory, a tier with no member) exits 1 rather
than passing as a no-op: a run over nothing is vacuous, not green.

## Recipe anatomy

A recipe is one YAML file, validated against
[`schemas/eval_set.schema.json`](../schemas/eval_set.schema.json). Its id follows
`EVAL-<DOMAIN>-<NNN>` where `<DOMAIN>` is one of `MEMORY`, `RECALL`, `ERROR`,
`WORKING`, `FACTS`.

```yaml
id: EVAL-MEMORY-001
title: Recall across five interactions
tier: stable                     # stable | experimental | nightly (CI gates `stable`)

setup:
  persona: ember-owl             # resolved against config/agents.yaml
  user: alice                    # the speaker the turns come from
  session_id: EVAL-MEMORY-001-S
  llm_mode: replay               # replay (default, CI-safe) | live

interactions:
  - id: i1
    turns:
      - user: "Hi Ember — I'm Alice, I work on the data-platform team."
      - assistant: {match: contains, value: "Alice"}
  - id: i2
    elapsed: 15m                  # simulated time since i1 (never real wall-clock)
    turns:
      - user: "What do you remember about me?"
      - assistant: {match: must_reference, values: ["Alice", "data-platform"]}

assertions:
  terminal_state:                # i1 closed in the 15-minute gap and was recorded
    persona:ember-owl:relationship.interactions.alice: {match: gte, value: 1}
  final_transcript:
    must_reference: ["Alice", "data-platform"]
    must_not_reference: ["I don't recall"]
```

Each interaction is a `user` turn followed by the `assistant` turn that carries
your expectation for the reply. The runner drives each user turn through the real
persona runtime and lines the assistant expectations up with the replies, in
order.

**`setup.channel` — RFC 0034 working memory.** Declaring a `channel` opts the
recipe into the [conversation window](rfcs/0034-persona-conversational-working-memory.md):
the driver wires an in-process history fetcher for that channel and logs each
delivered turn, so the persona's prompt reconstructs the in-channel transcript and
it sees **its own prior turns**. Use it for within-interaction working-memory
recipes (the persona references something it said earlier). Omit it — as the
dementia seed does — for the current-event-only path, which is byte-identical to
before the seam, so adding a channel-bearing recipe never disturbs a channel-less
golden.

## Assertion vocabulary

The vocabulary is **closed** — adding an operator is an RFC amendment, not a
routine change ([RFC 0044 §B](rfcs/0044-eval-set-golden-traces.md#b-assertion-vocabulary)).

| Where | Operators |
|-------|-----------|
| Assistant turn / `final_transcript` (text) | `contains`, `must_reference` (all-of), `must_not_reference` (none-of), `regex` |
| `terminal_state` (per key) | `exact`, `gt`, `lt`, `gte`, `lte`, `eq` |
| Event stream (top-level) | `event_count`, `event_sequence` |

`match: exact` is **rejected on assistant/transcript text** at load time — LLM
output is not byte-stable, so an exact-text check would be a flaky regression bar
(RFC 0044 §D). Use it only for state values. Every operator must carry its
operand (`contains` needs `value`, `must_reference` needs `values`) — an empty
operand is rejected so a check can never vacuously pass.

## State: `seed_state` and `terminal_state`

State keys are **scope-prefixed**: `persona:<id>:<path>`.

- **`terminal_state`** asserts on a value after the run. One family is built,
  `persona:<id>:relationship.interactions.<peer>`: how many interactions with
  that peer the persona has recorded, in every session. Only a direct message
  is recorded, and only when it closes: a gap of at least the idle timeout
  closes it (ten minutes unless the persona's config says otherwise). One that
  is still open when the run ends is not counted, and neither is an exchange in
  a group channel. A peer the persona holds no relationship record for has no
  key; one it knows only by an identity it stored has the key at 0.
- **`seed_state`** is for a starting value set before the run. No family is
  built: a recipe that seeds a key gets a logged warning and the key is skipped,
  so it is visibly unsupported rather than silently ignored.

The first family was the trust score, `persona:<id>:trust.scores.<peer>`, for
both blocks. It went when the score was retired
([ISSUE-0291](issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)).
More families are wired as recipes come to need them.

## `elapsed` — simulated time

`elapsed` (e.g. `5m`, `2h`, `1d`) is **simulated** time between interactions, never
real wall-clock. The runner advances a frozen clock by that delta before the next
interaction, so the persona's temporal awareness
([RFC 0021](rfcs/0021-persona-temporal-awareness.md)) sees "5 minutes later"
deterministically. This is also what keeps a golden's time-anchored prompt stable
enough to replay byte-for-byte.

## Record → replay → drift

- **`make eval-record TARGET=<id>`** — runs the scenario against a live model and
  writes/overwrites the `<id>.golden.yaml` sidecar. Authors run this deliberately;
  **CI never overwrites a golden.**
- **`make eval-record-offline TARGET=<id>`** — the Phase-1 seed path: records the
  golden against the **mock** provider deterministically, at $0 with no API key
  (the offline optimization overlay points `quality` at the mock, and the curated
  [`offline_responses.eval.yaml`](../evaluators/eval_sets/offline_responses.eval.yaml)
  feeds the replies). This is how the landed seed goldens are produced; a live
  re-record (`eval-record`) against the real model rides release-prep.
- **`make eval-replay`** — the CI-safe path: replays the golden and reports each
  assertion pass/fail. A request with no recorded response is a hard failure
  (`ReplayCassetteMissError`), never a silent pass — it means the recipe drifted
  from the golden, so re-record.
- **`make eval-drift`** — runs live and surfaces where the new run diverges from
  the golden. Drift is informational: it tells you "the model or the prompt
  changed", it does not gate merge or auto-update the golden.

> **Offline goldens replay under the offline overlay.** `make eval-replay` pins
> `PERSATRIX_OPTIMIZATION_CONFIG` to the offline overlay. The action loop hashes
> the raw model *alias* (`quality`), but the RFC 0020 close-summary and RFC 0051
> critic paths hash the *resolved physical* model — so a golden recorded offline
> must resolve the same aliases at replay, or those requests miss the cassette.
>
> Because the target pins the offline overlay for *every* recipe, it replays only
> goldens recorded under that overlay. The release-prep live re-record bakes in the
> real physical models and would miss the cassette here until `make eval-replay`
> resolves the overlay per recipe — a follow-up parked in the
> [PR plan](rfcs/0044-pr-plan.md) (§Notes).

## The report artifact

The runner emits a structured, per-assertion JSON artifact (RFC 0044 §F) when
asked: `make eval-replay TIER=stable REPORT=<path>`. The CI step passes no
`REPORT=`, so the artifact is a local product — attaching it to the CI run is the
§F bullet Phase 2 left unbuilt.

```json
{
  "evals": [
    {
      "eval_id": "EVAL-MEMORY-001",
      "tier": "stable",
      "mode": "replay",
      "passed": false,
      "summary": {"total": 4, "passed": 3, "failed": 1},
      "assertions": [
        {"name": "turn[0].contains", "passed": true, "detail": ""},
        {"name": "final_transcript.must_reference", "passed": true, "detail": ""},
        {"name": "terminal_state.persona:ember-owl:relationship.interactions.alice",
         "passed": false, "detail": "value not numeric: got None"}
      ]
    }
  ],
  "summary": {"evals": 1, "passed": 0, "failed": 1, "passed_all": false}
}
```

`passed_all` is the single merge-gate signal: the runner exits non-zero when it
is false, and every way a run can come up empty-handed lands there. A stable
recipe that fails to load (`recipe.load`) or has no recorded golden
(`golden.missing`) is a failed recipe *in* the report, so the summary, the
artifact and the other recipes' verdicts survive it; a selection that matches no
recipe at all exits 1 outright, because a run over nothing is vacuous, not green.
A malformed recipe *outside* the selected tier is skipped unread — it cannot
block every merge merely by existing.

## Phase 1 limits

- **No event assertions yet.** `event_count` / `event_sequence` parse and load,
  but the runtime has no capturable typed-event stream until
  [RFC 0041](rfcs/0041-typed-event-taxonomy-lifecycle-callbacks.md) lands, so the
  event stream is empty and those assertions run against nothing. Phase 1 recipes
  assert on `final_transcript` and `terminal_state` only.

## Promoting a recipe to `stable`

A recipe defaults to `experimental`: the developer's full sweep (`make eval-replay`)
runs and reports it, and the CI gate (`TIER=stable`) ignores it, so a new or
still-flaky recipe cannot block every merge merely by existing. It enters `stable`
— and starts gating — when all three hold:

1. its golden was recorded against the offline mock (`make eval-record-offline`),
   so replay needs no key and no network;
2. it has replayed green after the recording commit — through the seed's own
   integration test on `main`, or a local `make eval-replay TARGET=<id>` whose
   summary line is pasted in the promotion PR (no CI run replays `experimental`
   recipes, so that paste is the only evidence for a seed without a test);
3. the `tier` flip lands in its own reviewed PR, naming the manual test or issue
   the recipe stands in for.

The six committed seeds were promoted together when the gate landed (v0.3.16 PR
C2); each had replayed green on every PR since it was recorded. Demotion is the
same edit in reverse plus a row in `DEMOTED` in
`tests/unit/python/test_eval_gate_ci.py` naming the reason — never a deleted
golden. That test also fails on a recipe with a golden but no `tier: stable`, so
a seed cannot leave the gate through a deleted line: the `tier` key defaults to
`experimental`, and without the check nothing would notice.

## Seed recipes

Six pre-0041 seeds have landed, all `tier: stable` (the
[eval-sets README](../evaluators/eval_sets/README.md) tables them with their
sources). The first two exercise the two memory axes:

- [`EVAL-MEMORY-001`](../evaluators/eval_sets/EVAL-MEMORY-001.yaml) — the dementia
  test ([MT-MEMORY-005](manual-tests/MT-MEMORY-005-dementia-test.md)) as a
  five-interaction **cross-interaction long-term recall** recipe.
- [`EVAL-WORKING-001`](../evaluators/eval_sets/EVAL-WORKING-001.yaml) — RFC 0034
  **within-interaction working memory**: the persona references its own prior
  clarifying question. It declares `setup.channel` (above) to engage the
  conversation window, so its golden is load-bearing on working memory — strip the
  channel and replay goes red.

The other four — `EVAL-MEMORY-002`/`003` (cross-room carry, shadow and live,
RFC 0049), `EVAL-MEMORY-004` (the RFC 0037 confidentiality gate) and
`EVAL-MEMORY-005` (the ISSUE-0132 audience check, `live` since PR A3) — pin request hashes. All six
assert only over `final_transcript` / `terminal_state`, and all six replay green
on every PR twice: through the `TIER=stable` gate and through their integration
tests ([memory](../tests/integration/test_eval_seed_replay.py),
[cross-room](../tests/integration/test_cross_room_seed_replay.py),
[confidentiality](../tests/integration/test_confidentiality_seed_replay.py),
[audience](../tests/integration/test_audience_seed_replay.py),
[working](../tests/integration/test_eval_working_seed_replay.py)).

Because the goldens are mock-recorded, the recorded replies are curated stand-ins,
not a live model's — so the assertions on reply *content* verify the golden is
well-formed, while the load-bearing regression signal is the **request hashes**:
a change in the memory-recall / working-memory → prompt-assembly path shifts a
request, misses the cassette, and fails replay. The genuine-recall (live-model) bar
rides the release-prep re-record. The remaining seeds — the typed-event
`EVAL-ERROR-*` and the cross-*session* `EVAL-RECALL-001` — land in a **4b** slice
(the former gated on RFC 0041, the latter on a per-interaction-session recipe
extension the single-session format does not yet express).

## Related

- [RFC 0044 — Eval-Set Shape with Golden Traces](rfcs/0044-eval-set-golden-traces.md)
- [RFC 0044 PR Plan](rfcs/0044-pr-plan.md)
- [Recipe schema](../schemas/eval_set.schema.json)
