# RFC 0012 — Protocols & Organizations — PR Implementation Plan (Phases 1–3)

**RFC**: [0012-protocols-organizations.md](0012-protocols-organizations.md)
**Status**: 🔄 In progress
**Created**: 2026-10-20
**Branch prefix**: `feature/v040-rfc0012-`
**Target**: `main`
**Merge strategy**: Squash merge per [BRANCHING.md](../BRANCHING.md)
**Spawned from**: row R1 of the [v0.4.0 plan](../v0.4.0-plan.md#progress); its rows C1–C3 are this plan's three phases

> **Resumed** by the
> [Amendment 2026-11-29](../v0.4.x-sequencing-2026-11-29.md#rulings),
> after the pause of 2026-11-07: Phase 1 (row C1) went on first; Phases 2 and 3
> (C2, C3) may start now that EXP-002's pre-registration has merged
> ([why](../v0.4.0-plan.md#resumed-in-a-changed-order)). The
> [size table](#file-size-constraints) predates the 700-line warning
> ([ISSUE-0288](../issues/ISSUE-0288-plans-and-the-sequencing-record-still-say-500-lines.md)).

> Sizes are calibrated (1.7× naive, the v0.1 factor). Every PR stays under 500
> changed lines and writes its failing test first.

---

## Overview

An operator declares an organization — its topology, its roles, who manages
whom — and a persona then weighs an instruction by where it came from: who
gave it, and in which channel. This plan delivers RFC 0012's three v0.4.0
phases in 14 PRs:

- **C1, Phase 1** — the organization model: the config file and its schema,
  the Go graph and the `directs` relation, the graph loaded into the society
  tables, and each persona told its organization and role.
- **C2, Phase 2** — the authority axis: a channel `authority` level beside
  RFC 0037's `classification`, the two-factor rule, and directives written to
  the commitments tier with their cross-context influence record.
- **C3, Phase 3** — the accept / adapt / refuse decision as RFC 0028's
  pre-act checkpoint input, worked out when a turn starts; conflict ranking
  and tie escalation; and runtime changes to the organization graph as a
  required human-in-the-loop class.

Two items are out, by the RFC's
[2026-10-20 amendment](0012-protocols-organizations.md#amendment-2026-10-20--the-v040-plans-ruling-b-audit):
Phase 1's membership-time clearance check (§G) and Phase 3's enforced egress
gate (§H). §G's role `authority` ceiling stays.

**The no-organization contract.** A deployment with no organization behaves
as v0.3.16 did: no prompt changes, no new records, no table write or audit
event at startup (the shipped `organizations: []` included), and
`make eval-replay` and the offline demo unchanged. Every PR that touches a
prompt, a turn or startup proves this with a byte-identical test.

### What is already in place (do not rebuild)

- `internal/protocols/protocols.go` — a 15-line stub whose package doc already
  defers to this RFC; its conversation-protocol TODOs belong to Phase 4.
- `config/organizations.yaml` — a commented v0.2 sketch of an incompatible
  shape; C1 PR 1 replaces it (§B).
- RFC 0037's channel classification — the pattern C2 copies: a lattice helper
  (`internal/channels/classification.go`), migration v10→v11 in its own file,
  `SetChannelClassification`, the proto field lifted in
  `internal/channels/grpc_dispatcher_proto.go`, and one Python reader
  (`agents/channel_event_classification.py`).
- The RFC 0026 extraction pass at interaction close —
  `agents/persona_runtime/summarize_close.py` builds the close prompt, with
  `fact_extractor.py`'s suffix, and parses the reply; `finalize_close.py`
  runs it. Each record has one speaker, and facts are stamped with
  `interaction.speaker_id`.

### What this plan needs from the prerequisite plans

These shapes are requested of the RFC 0029, 0021 and 0009 PR plans (row R2);
if R2 settles them differently, the PR named here adapts before it opens.

| Row | Needed | Read by |
|-----|--------|---------|
| A1 | Society tables for organizations, roles, members and `manages` edges (with a `scope` label), and an organization-graph version counter, behind the society-store interface; one transaction that spans a pending approval and those tables, both in `data/channels.db`, so an approved graph change commits with its approval or not at all | C1 PR 3, C3 PR 11 |
| A2 | On the `commitments` table: a kind that tells a directive from a commitment; `due_at` nullable for a directive; §E's fields (`issuer_id`, `issuing_channel_id`, `channel_authority`, `issuer_authority`, `scope`); the scope columns a fact carries (`session_id`, `principal_id`, `epoch_id`, `protection_level`), read with the facts tier's session, principal and epoch filters; a directive status — pending, accepted, adapted, refused, escalated, superseded, fulfilled — outside the commitment `state` constraint; the structured form PR 8 extracts (polarity, action class, target); the graph version; `conflicts_with`, a mark that the conflict check has run, and a count of its failures; a store call that writes a directive outside the tools. RFC 0021's tools (`list_commitments`, `fulfill_commitment`, `cancel_commitment`), its prompt block and any later janitor act only on `kind = commitment` rows; directive rows change only through PRs 9–10a | C2 PR 8 |
| A4 | The organization read (C1 PR 4) among the token-checked agent routes; verified sender ids under `auth.mode: enabled`; the pending-approval queue, its release path, a call that withdraws an open approval, and an approve hook that runs inside A1's transaction; a tie group on approval rows, so approving one row withdraws the group's other open rows in the same transaction; and a decision event to the persona whenever one of its approvals is approved, denied, expired or withdrawn — C3 uses them for ties and graph changes | C1 PR 4, C3 |
| B1, B3 | The pre-act checkpoint, a `DecisionRecord` that names its subject, and approval tokens | C3 |

---

## Phase 0 — open questions and design points

The RFC's open questions, settled by the 2026-10-18 default where one exists
(question 6) and otherwise by a new default, as the v0.4.0 plan asks.
Accepting this plan confirms question 6's default; each *new default* is
confirmed or overturned in the review of the PR named.

| # | Question | Answer | Settled in |
|---|----------|--------|-----------|
| OQ 1 | Role authority: declared or derived from depth? | Declared, the RFC's proposed resolution: each role names its `authority` ceiling, and the schema requires it. | New default; C1 PR 1 |
| OQ 2 | A stored directive after the graph changes | The graph version goes up only when a load or a runtime change alters the graph. A `pending` directive whose version is older has its issuer authority worked out again before a turn uses it. A record's verdict and provenance never change; an accepted directive can later be superseded (D-6), which writes a new record. | New default; C3 PR 9 |
| OQ 3 | Ties in a flat organization | No `tiebreak` role in v0.4.0. Every tie, in any topology, goes to a person (D-8). A `tiebreak` role can be added later without a schema break. | New default; C3 PR 10a |
| OQ 4 | A persona in two organizations | Not in v0.4.0: validation fails it. Membership stays a list per organization, so Phase 5 can lift the rule without a schema change. | New default; C1 PR 1 |
| OQ 5 | Must authority and classification move together? | No, the RFC's proposed resolution: they stay independent, and neither schema ties them. | New default; C2 PR 5 |
| OQ 6 | What writes a directive to the commitments tier? | **The 2026-10-18 plan-opening default is confirmed**: the RFC 0026 extraction pass, and only for a persona that belongs to an organization. Consequence: a directive binds from the close of the interaction it was given in. Until then the persona has it only as conversation text. | 2026-10-18 default; C2 PR 8 |

Points the RFC leaves open or states two ways, each settled by a new default
in the PR named:

- **D-1 A peer's instruction** — §D calls an instruction with no `directs`
  relation an *observation*, while §C calls a flat-organization peer's
  instruction a *request*. Reading: a member of the same organization with no
  `directs` relation makes a *request* in a `peer` channel or higher; anyone
  else, or anything in an `observed` channel, is an *observation*. C2 PR 7.
- **D-2 Membership is declared once.** §B puts it in
  `config/organizations.yaml`; Phase 1 item 4's "surfaced on the persona
  definition" is read as the persona's runtime state, not a second key in
  `config/agents.yaml`. The free-text `relationships` entries stay affective
  (§B). C1 PR 4.
- **D-3 No `clearance` key.** With its check unslotted, a ceiling nothing
  enforces would read to an operator as a control. The v0.4.0 schema rejects
  the key; it returns with the check. C1 PR 1.
- **D-4 The file wins at startup.** Each start replaces the organization
  tables from the file when the file's graph differs from them; only then
  does the version go up and `org.loaded` get written. A runtime change
  (C3 PR 11) holds until the next restart unless the operator writes it into
  the file, and the guide says so. C1 PR 3.
- **D-5 One `directs`, kept fresh.** Go computes the relation on each read
  from the graph. The read gives a persona every member of its organization
  with their role and role authority ceiling, and, for each member who
  directs it, the scopes and its distance up the manages chain. Python looks
  them up and keeps no graph. The persona re-reads on every re-registration,
  retries a failed read with backoff, and, from C2 PR 6, re-reads when the
  graph version stamped on a channel event is newer than its copy. The
  router stamps the version from an in-memory copy that PR 3 sets at load
  and PR 11 raises on apply, so no dispatch reads the store for it. C1 PR 4.
- **D-6 Conflict is judged by the model and ranked by rule, at the
  start of a turn.** The close-time extraction never sees other directives,
  and sibling closes run at once, so it cannot judge conflict. When a turn
  first meets a new directive, before its prompt is built, one short model
  call compares it with every pending and accepted directive the persona
  holds — scopes go in as context, not as a filter, so two wordings of one
  matter still meet —
  and records the ones it contradicts (`conflicts_with`). The call has its
  own purpose, `DIRECTIVE_CONFLICT`, and is charged under the turn's wallet
  cause. It runs apart from the reply: a failure leaves the directive
  `pending` and unused, and the next turn tries again; after three failures
  the directive goes to a person on D-8's path with
  `reason=conflict_unjudged`, so `authority_tie` keeps meaning two issuers
  of equal standing. §C precedence then picks the winner, whichever arrived
  first. The loser gets a refuse record
  with `reason=outranked`, as §F says; its row reads `refused` if it was
  pending and `superseded` if it had been accepted. Contradicting directives
  from issuers with no order between them are a tie. A later directive that
  the conflict call finds contradicts an earlier one from the same issuer
  supersedes it, with no tie; unrelated directives from one issuer stand side
  by side, whatever their scope. C3 PRs 9–10.
- **D-7 Direct-message authority.** A `dm_default_authority` setting, like
  `dm_default_classification`, defaults to `observed`. So a manager directs a
  report in a direct message only where the operator allows it. It applies
  to DMs created after it is set; an existing DM's level changes through
  PR 5's operator route. C2 PR 5.
- **D-8 Ties go to a person.** A tie, in any topology, opens one pending
  approval per tied directive on A4's queue, once, and the tied rows move to
  `escalated`. The approvals form one tie group on A4's queue: approving one
  withdraws the others in the same transaction, so two contradictory rows
  can never both be approved. The persona applies each decision event A4
  sends — the approved row accepted, the others refused; a denied or expired
  row refused. Each of these writes a record. A tie still `escalated`
  re-opens only when a new directive contradicts one of its rows or a graph
  change alters `directs` between the tied issuers and the persona, and
  re-opening first withdraws the tie's open approvals, so a restart with an
  unchanged file opens nothing. A tie a person decided stays decided. The
  record names the recipient's manager, whom §F prefers, but v0.4.0 has no
  persona-to-persona direct-message route, and in a matrix the tied managers
  are themselves the parties, so the manager route is not built. C3 PR 10a.
- **D-9 Scope is a label, not free text.** The extraction is given the scope
  labels of the members who direct the persona (the PR 4 read) and picks
  one, or `general`. In a hierarchy `directs` ignores scope. In a matrix a
  `general` directive binds under the issuer's dimension when the issuer
  manages the persona on exactly one, and is an observation otherwise. So
  §E's "the directive's subject" is kept as text, and `scope` is the label
  `directs` matches. C2 PR 8.
- **D-10 How a directive ends.** Only a "do not" form — the turn must not
  take this action class on this target — is enforced as a constraint,
  since a step that removes candidates cannot make an action happen. A "do"
  form is listed in the prompt and ends `fulfilled` once RFC 0028's
  post-outcome record shows its action ran — for a publish or any other
  non-tool action, the record RFC 0028 PR 10 writes at
  `ActionExecutor.execute`. Everything else stays accepted
  until superseded. C3 PR 10.
- **D-11 Directives pass the injection gate.** The directives prompt block
  is a fifth tier of RFC 0037's `TurnInjectionGate`, beside channel history,
  episodes, facts and notes: each row carries its protection level and
  issuing channel, so the rank check, the audience check and the decision
  record the §G tripwire reads cover it. A directive the gate withholds still
  binds through its constraint, with no text in the prompt, and its record
  says the text was withheld. Default, for the review of C3 PR 10: the
  audience check applies as for the other tiers, so a cross-room directive
  into a wider room binds by its constraint only, and the live arc gives its
  instructions in rooms whose audience covers the acting room's (PR 12).
- **D-12 A directive binds within one principal.** A directive is stamped
  with the principal of the interaction record it came from, as a fact from
  that record is, and the read keeps the facts tier's strict principal
  equality. So a directive binds only turns served for the same principal;
  in v0.4.0 organizational directives do not cross principals, and the
  guide says so. C2 PR 8.

---

## Progress Overview

| PR | Row | Title | Branch | Status | GitHub PR | Merged |
|----|-----|-------|--------|--------|-----------|--------|
| 1 | C1 | Organization schema, validation, glossary | `feature/v040-rfc0012-org-schema` | ✅ | [#1088](https://github.com/mkhomutov/Persatrix/pull/1088) | 2026-11-08 |
| 2 | C1 | `internal/protocols/`: graph, topology checks, `directs` | `feature/v040-rfc0012-protocols-graph` | ⬜ | — | — |
| 3 | C1 | Graph loaded into the society tables at startup | `feature/v040-rfc0012-org-load` | ⬜ | — | — |
| 4 | C1 | Organization read; a persona's organization and role; the guide | `feature/v040-rfc0012-persona-role` | ⬜ | — | — |
| 5 | C2 | Channel authority at rest (channels-store migration) | `feature/v040-rfc0012-authority-store` | ⬜ | — | — |
| 6 | C2 | Channel authority on the wire | `feature/v040-rfc0012-authority-wire` | ⬜ | — | — |
| 7 | C2 | The two-factor rule with the role ceiling | `feature/v040-rfc0012-two-factor-rule` | ⬜ | — | — |
| 8 | C2 | Directives written by the extraction pass | `feature/v040-rfc0012-directive-extraction` | ⬜ | — | — |
| 9 | C3 | Accept / adapt / refuse evaluation and ranking | `feature/v040-rfc0012-directive-evaluation` | ⬜ | — | — |
| 10 | C3 | Evaluation at the pre-act checkpoint; the gated prompt block | `feature/v040-rfc0012-directive-checkpoint` | ⬜ | — | — |
| 10a | C3 | Ties to a person on the approval queue | `feature/v040-rfc0012-tie-escalation` | ⬜ | — | — |
| 11 | C3 | Runtime graph change as a required-HITL class | `feature/v040-rfc0012-org-change-hitl` | ⬜ | — | — |
| 12 | C3 | `MT-ORG-AUTHORITY-001` and its driver | `feature/v040-rfc0012-mt-org-authority` | ⬜ | — | — |
| 13 | — | Review follow-ups and closeout | `feature/v040-rfc0012-closeout` | ⬜ | — | — |

**Status legend**: ⬜ Not started · 🔄 In progress · 🔀 PR open · ✅ Merged · ✂️ Cut

## Dependency graph

```
R1 (this plan accepted)
PR 1 ──► PR 2 ──► PR 3 ──► PR 4                          ═══ C1 done
PR 4 ──► PR 5 (migration) ──► PR 6 ──► PR 7 ──► PR 8      ═══ C2 done
PR 8 ──► PR 9 ──► PR 10 ──► PR 10a ──► PR 11 ──► PR 12   ═══ C3 done
PR 12 ──► PR 13 (closeout)
A1 society tables ──► PR 1
A2 commitments ──► PR 5
RFC 0028 B1 checkpoint, RFC 0009 A4 tokens and queue, RFC 0028 B3 approval tokens ──► PR 9
```

The hard edges, each the v0.4.0 plan's
[order](../v0.4.0-plan.md#implementation-prs) as it stands, or an RFC
phase's own dependency:

- **A1 before C1** — the organization tables are A1's migration, so C1
  starts after it, as the plan orders; PR 3 is the tables' first writer.
- **C1 → C2 → C3** — the phases build on each other (the RFC's dependency
  lines).
- **A2 before C2** — the directive rows live in A2's `commitments` table, so
  C2 starts after it; PR 8 is their first writer.
- **PR 5 before PR 6** — the `channels.authority` migration lands alone,
  ahead of its first reader.
- **A4 and B3 before C3**, and so B1 before it — the evaluation runs at
  RFC 0028's checkpoint; an authority decision means nothing while an
  issuer's agent id can be forged, which A4's tokens stop under
  `auth.mode: enabled`; and an escalated tie and a runtime graph change wait
  on A4's queue and B3's approval tokens.

---

## PR Sequence

Every PR: the failing test first and confirmed red; `make lint` and the
language's suites green; `make validate` after any config change; docs,
glossary and status moved in the same PR; review findings recorded under the
PR, numbered `F-n`.

### PR 1 — `feature/v040-rfc0012-org-schema`

**Scope**: new `schemas/organization.schema.json`; `config/organizations.yaml`
(the v0.2 sketch removed, an empty `organizations: []` with a commented
example of the §B shape); a `_SCHEMA_MAP` entry in `agents/validate.py`
(162 lines, whose TODO names this file); a small `agents/org_validate.py` for
the graph checks JSON Schema cannot express; shared fixtures under
`tests/fixtures/organizations/`; the six glossary entries the RFC's next steps
name: *organization*, *topology*, *authority axis*, *directive*,
*cross-context influence record*, *clearance*. RFC 0012 and its ROADMAP rows
move to 🚧 Implementing. It files the issue the v0.4.0 plan's Known Gaps
assign to C1 — role clearance is unchecked, and egress above a channel's
class is logged, not held — and links it from that row.
**Implementation**: the schema follows §B with OQ 1 (`authority` required on
every role), OQ 4 and D-3. `make validate` fails a cycle, a second manager in
a `hierarchy`, a `matrix` edge without `scope`, any `manages` in a `flat`
organization, an `agent_id` absent from `config/agents.yaml`, and a persona in
two organizations — the plan's acceptance: "a cycle or a second manager fails
validation".
**Tests**: each invalid fixture fails `make validate` with a message naming
the rule; the valid fixtures pass. The same fixtures feed PR 2's Go tests,
which hold the two checkers to the same verdict on each case a fixture pins.
**Migration**: none.
**Acceptance**: a hierarchy, a flat and a matrix organization validate; each
bad shape is refused with its reason.
**Estimate**: ~400 lines.

**Review findings** (PR 1): F-1 to F-7 are an independent review's, which
found nothing High or Medium; F-8 and F-9 are the author's. F-10 to F-24
are a second independent review's, which found nothing High. F-25 and F-26
are Copilot's, which rated both Medium; Low here, since each effect is
bounded.

| Finding | Severity | Description | Disposition |
|---------|----------|-------------|-------------|
| F-1 | Low | The Python and Go YAML parsers and regex engines can disagree, so validation could pass a file Go refuses: a key given twice keeps its last value, which can hide a loop, and an id ending in a line break passes Python's `$`, even past the `general` reservation. Python also refuses `scope: on`, a YAML 1.1 boolean, where Go reads text. The docs said the two checkers cannot drift | Fixed in-PR for the first two: a loader that refuses repeated keys (`duplicate-key`), a schema guard against a final line break, a fixture each, softer wording; F-16 and F-18 moved both into `validate.py`. The YAML 1.1 typing case (booleans, numbers, dates) → deferred to PR 2 (its From PR 1 review entry) |
| F-2 | Low | A missing or unreadable `agents.yaml` gave one `unknown-agent` per member and never said the file was missing | Fixed in-PR: one error naming the file |
| F-3 | Low | The D-3 and D-9 refusals printed JSON Schema's wording (`'clearance' was unexpected`), not the reason | Fixed in-PR: the schema names each rule (`x-refusal`), which `validate.py` prints; fixtures `clearance`, `reserved-scope` |
| F-4 | Low | ISSUE-0195 said the unheld egress was paraphrase; the tripwire matches verbatim spans only, and RFC 0037 §G reads a verbatim hit as a bug | Fixed in-PR (issue text) |
| F-5 | Info | The valid matrix fixture allows two managers of one member on one dimension, a decision PR 2 inherits, and credited §C for it | Fixed in-PR: recorded in the 2026-11-04 note; fixture comment corrected |
| F-6 | Info | Docs said in the present tense that PR 2's Go loader is tested on the fixtures | Fixed in-PR (wording) |
| F-7 | Info | This plan's row 1 still read ⬜ | Fixed in-PR: 🔀 with the PR link |
| F-8 | Info | About 1 100 lines against the 500-line guidance and this estimate; 384 are fixture data PR 2 shares, and the checker split from them would be untested | Noted |
| F-9 | Info | mypy does not check the signature of the `importlib`-loaded `check_file` call (now `check_document`), which script mode needs; the fixture tests and the script-run test cover it | Noted |
| F-10 | Medium | The repeated-key loader built each key before PyYAML applied merges, so a `<<: *anchor` merge key crashed validation with a traceback, on a file yaml.v3 accepts | Fixed in-PR: the check walks the raw nodes before merges and compares key text, so two `<<` keys are still refused, as yaml.v3 refuses them; fixtures. `evaluators/exp001/panel.py` keeps its own loader |
| F-11 | Medium | The shipped `organizations: []` still needed a readable `agents.yaml`, and failed without one | Fixed in-PR: an empty list reads no `agents.yaml`; a test |
| F-12 | Low | Script mode imported `org_validate` from the script's folder, which `python -I`, `-P` and `PYTHONSAFEPATH` leave off the import path, so validating the shipped config crashed | Fixed in-PR: loaded by file path; the script-run test also runs under `-I` |
| F-13 | Low | A cycle's `→` cannot be written to a cp1252 pipe, so on Windows `persatrix validate` crashed instead of naming the loop | Fixed in-PR: the script writes UTF-8; a cp1252-pipe test |
| F-14 | Low | An `agents.yaml` that exists but lists no agents was reported as missing, and an agent with an empty `type:` as unknown | Fixed in-PR: the error names all three cases; an empty type reads as a task agent; tests |
| F-15 | Low | A `%YAML 1.2` directive passed validation; yaml.v3 reads only YAML 1.1 and refuses it | Fixed in-PR: refused as `yaml-version`; a fixture |
| F-16 | Low | A key given twice was refused in `organizations.yaml` only; every other config file validated on PyYAML's last value, which Go's loaders refuse (a gap older than this PR) | Fixed in-PR: `validate.py` reads every config file with the loader |
| F-17 | Low | The shared fixtures pinned few shape rules, so a Go loader that drops an unknown key, or reads an empty or null value as absent, could pass them all | Fixed in-PR: fixtures for each; the fixture README says Go must refuse them too |
| F-18 | Low | The line-break guard sat in this schema's `id` only, though Python's `$` affects every pattern in every schema; it printed JSON Schema's wording | Fixed in-PR: `validate.py` reads `$` as the end of the text for every schema, and its message names the line break; the guard is gone |
| F-19 | Low | ISSUE-0195 said such a publish is always logged; the tripwire skips a turn with no classified acting channel, such as a tick | Fixed in-PR (issue text) |
| F-20 | Low | The PR 2 deferral named only the YAML 1.1 booleans; PyYAML also types numbers, dates and `true`, which yaml.v3 keeps as text | Fixed in-PR: PR 2's From PR 1 review entry names each type |
| F-21 | Low | A v0.3.16 `organizations.yaml` now fails validation, and nothing told an operator who keeps their own `config/` to replace it | Fixed in-PR: an upgrade note in CHANGELOG [Unreleased] |
| F-22 | Low | This plan still said the checkers cannot drift, and F-1's deferral had no From PR 1 review entry in PR 2's section | Fixed in-PR: reworded; the entry added |
| F-23 | Low | The fixture tests pinned 10 rule names, and a `schema-` fixture passed if any one error matched, so deleting or muddying a fixture stayed green | Fixed in-PR: the expected rules are read from the checkers' messages and the schema's `x-refusal`s; every error must match |
| F-24 | Low | The extension spec's §E4.1 still showed the old `organization:` shape, which the schema refuses | Fixed in-PR: a pointer to §B and an example in the new shape |
| F-25 | Low | An empty, comment-only or null `organizations.yaml` passed unchecked, though the schema requires the `organizations` list and refuses `organizations: null` | Fixed in-PR: such a file is read as one with no keys, as Go's typed decode reads it, and refused; other config files may still be empty; two fixtures for PR 2 |
| F-26 | Low | The loop check scanned the whole path at each step, so its time grew with the square of a management chain, which the schema does not limit: 37 s for 100 000 members | Fixed in-PR: a map keeps each member's place on the path, 0.12 s; a timing test |

### PR 2 — `feature/v040-rfc0012-protocols-graph`

**Scope**: `internal/protocols/` — `organization.go` (types), `loader.go`
(parse and check, the same rules as PR 1), `directs.go`; the package doc
rewritten for the organization model, with the Phase 4 TODOs kept.
**Implementation**: `directs(issuer, recipient, scope)` per §C — an ancestor in
a hierarchy, always false in a flat organization, per dimension in a matrix —
computed, never stored. A precedence call ranks two issuers for one recipient
and returns a winner or a tie (§C). The ancestor walk stops after as many
steps as the organization has members, so a graph that somehow holds a cycle
cannot hang a read. No store, no caller yet.
**Tests**: table-driven, per topology; the PR 1 fixtures through the Go loader
with the same verdicts; ties for two peers and for two matrix managers in one
scope.
**Migration**: none.
**Acceptance**: `go test ./internal/protocols` covers every §C rule.
**Estimate**: ~450 lines.
**From PR 1 review**: F-1 — PyYAML types an unquoted value the id pattern
accepts as a boolean (`on`, `off`, `yes`, `no`, `true`, `false`), an integer
(`2024`, `007`, `0x1f`, `0b1`) or a date (`2026-11-04`), so `make validate`
refuses `scope: on` or a role id `007`, where a decode into a Go string keeps
the text. The loader refuses each of these too, with a fixture for each type.
F-25 — the loader refuses an empty, comment-only or null file, as the
`schema-organizations--` fixtures pin. F-26 — its loop check finds a
member on the path through a map, not a scan.

### PR 3 — `feature/v040-rfc0012-org-load`

**Scope**: a new `cmd/orchestrator/organizations.go` beside `channels.go`
(491 lines), with the call in `main.go` (499); writes through A1's
society-store interface; an `org.loaded` audit event in
`internal/security/audit_event.go`.
**Implementation**: a missing file means no organization, logged at Info, and
is treated as `organizations: []`: tables still holding a graph from an
earlier boot are cleared, the version goes up, and `org.loaded` records it.
A malformed file stops startup, as `LoadSecurityConfig` does, because
silently running with no organization would change what binds whom. D-4:
the file replaces the tables only when its graph differs from them, compared
in a canonical form; only then does the version go up and `org.loaded` get
written. The loader sets the in-memory version copy the router stamps (D-5).
**Tests**: load, restart and reload; a restart with an unchanged file writes
nothing, keeps the version and writes no audit event; a malformed file stops
startup; the shipped `organizations: []` with empty tables writes nothing; a
missing file after a loaded boot clears the organization.
**Migration**: none — A1 owns the tables.
**Acceptance**: the plan's "loads into the society tables".
**Estimate**: ~350 lines.

### PR 4 — `feature/v040-rfc0012-persona-role`

**Scope**: a new `internal/server/organization_handlers.go` with its routes in
its own register function, as `channel_routes.go` does (`server.go`, at 500
lines, gains one call); the route's entry in `auth_policy.go`; a new
`agents/org_context.py`; read-only `organization` and `org_role` on
`PersonaAgent` (`agents/persona.py`, 335); a new
`docs/guides/organizations.md`.
**Implementation**: one agent-facing read returns the calling persona's
organization and role, every member with their role and role authority
ceiling, for each member who directs the persona the scopes and its distance
up the manages chain, and the graph version (D-5). The persona re-reads on
re-registration and retries a failed read with backoff. If A4 has merged, the
route joins its token-checked routes. If not, the route is `authenticated`:
under `auth.mode: enabled` the read then fails, and the persona runs with no
organization until A4 lands — that adds no anonymous route.
**Tests**: a member reads its role and every member's ceiling; a non-member
reads none; a refused read leaves the persona with no organization, logs once
and is retried; a re-registration re-reads; non-member prompts are
byte-identical.
**Migration**: none.
**Acceptance**: Phase 1 complete; the guide covers declaring an organization.
**Estimate**: ~450 lines.

### PR 5 — `feature/v040-rfc0012-authority-store`

**Scope**: `internal/channels/authority.go` (levels and rank, with a separate
call for each unknown-value rule, as RFC 0037 did); the channels-store
migration in its own file (`sqlite_authority_migration.go`, the next version
after A1's); `SetChannelAuthority`; per-channel `authority` and
`dm_default_authority` in `internal/channels/config.go` (499 — split at a
real seam first), `config/channels.yaml` and `schemas/channel.schema.json`;
the `ReconcileConfig` arm that writes a declared level onto rows already in
the store, as classification's arm does (`router_reconcile.go`); an
operator-only route, in its own file, that sets one channel's level, DMs
included, through a router method rather than the store, with a
`channel.authority_changed` audit event.
**Implementation**: `channels.authority TEXT NOT NULL DEFAULT 'observed'`, with
no CHECK constraint, as for `classification`. Unknown and empty values resolve
to `observed` (§A). D-7 at direct-message creation; a later change to
`dm_default_authority` reaches new DMs only. OQ 5: no rule ties the level to
`classification`. For a channel declared in `config/channels.yaml` the file
wins at the next start, as for classification, and the route's response says
so.
**Tests**: the migration on a populated store at A1's version; schema refusal;
direct-message stamping; unknown resolves to `observed`; a declared level
reaches a row that existed before it was declared; the route changes an
existing DM and writes its audit event.
**Migration**: **channels store**, one version; read by PR 6.
**Acceptance**: the level is stored and nothing reads it yet.
**Estimate**: ~450 lines.

### PR 6 — `feature/v040-rfc0012-authority-wire`

**Scope**: `proto/task.proto` — `authority`, named as `classification` is,
and `org_graph_version` on `ChannelMessageEvent`, the next free fields, stubs
regenerated with the CI-pinned toolchain; the level resolved through the
router's classification cache (`router_classification.go`), extended to hold
it, so the existing delete hook (`ForgetChannelClassification`) drops both
and PR 5's router method refreshes it, as the cache's contract requires of
any runtime write; the version stamped from D-5's in-memory copy; the Go
lift in `grpc_dispatcher_proto.go` and the REST history and catch-up
responses; a new `agents/channel_event_authority.py`, the single Python
reader, seeded from both delivery paths; the Python rank twin.
**Tests**: dispatch and catch-up carry the level; a legacy event reads as
`observed`; a deleted and re-created channel keeps no cached level; a DM
lowered through PR 5's route is stamped with its new level on the next
dispatch, with no restart; a newer stamped graph version makes the persona
re-read (D-5); a property test that the Go and Python ranks agree.
**Migration**: none.
**Acceptance**: the level reaches the persona, which ignores it.
**Estimate**: ~400 lines.

### PR 7 — `feature/v040-rfc0012-two-factor-rule`

**Scope**: a new `agents/org_authority.py`.
**Implementation**: one pure function from (the `directs` lookup, the
channel's level, the issuer's role ceiling and whether the issuer is in the
persona's organization, both from the PR 4 read) to *directive*, *request* or
*observation*: §D's two factors, D-1, D-9's scope rule, and §G's effective
level, `min(role authority, channel authority)` while `directs` holds.
Unknown inputs fall to *observation*.
**Tests**: every combination in one table; the RFC's unit cases — a manager in
an `operational` channel binds; a stranger in a `directive` channel does not; a
`staff-engineer` role caps at `operational`; a matrix manager's directive
binds under its own dimension's label and not under another's.
**Migration**: none.
**Estimate**: ~250 lines.

### PR 8 — `feature/v040-rfc0012-directive-extraction`

**Scope**: a new prompt fragment
`prompts/runtime/safety/directive-extractor-suffix.md`, appended in
`agents/persona_runtime/summarize_close.py` (471), which builds the close
prompt and parses its reply, only for organization members — membership is
passed down from `close_path.py` through `finalize_close.py`; an optional
`directives` key in `agents/persona_runtime/fact_envelope.py`; a new
`agents/persona_runtime/directive_writer.py` called from `finalize_close.py`
(252).
**Implementation**: OQ 6. The issuer is the record's single speaker,
`interaction.speaker_id`, as the facts tier stamps it; the model never names
it (§E: "the message sender"). A speakerless record writes no directive, and
the writer reads only the record's own turns (`own_turn_items`). Each
directive found gets its §E record: the issuer, the interaction's channel,
that channel's level as last delivered, the PR 7 verdict from the PR 4
lookup, its scope, `pending` and the graph version. The fragment lists the
scope labels from the PR 4 read, and the model picks one or `general`
(D-9). Where the instruction allows it, the model also gives a structured
form — a polarity (do or do not), one RFC 0028 action class, and a target
channel or participant — that PR 10 acts on (D-10). Each row is stamped with
the record's session, principal, epoch and protection level, as a fact from
the same record is (§J), so a fresh epoch and another principal see none of
it. **Security**: sender ids are the orchestrator's, verified once A4 lands,
under `auth.mode: enabled` only; under `disabled` a REST publish or chat
message names its own sender, so the authority axis is only as strong as
`enabled`, and the guide says so.
**Tests**: a recorded extractor response writes the expected rows; a relayed
"per <manager>" line is recorded under the relaying sender; a speakerless
record writes none; a scope outside the given labels is stored as `general`;
each row carries the record's protection level, and a read under another
epoch or principal returns none; a non-member's close is byte-identical, and
every recorded golden still replays; the prompt-reference check passes.
**Migration**: none — A2 owns the table.
**Acceptance**: Phase 2 complete.
**Estimate**: ~450 lines; if over, the envelope parse and writer split from the
prompt wiring.

### PR 9 — `feature/v040-rfc0012-directive-evaluation`

**Scope**: a new `agents/decision/directives.py`, a constraint input for
RFC 0028's pipeline (B1).
**Implementation**: §F as a pure step over the persona's pending and
accepted directives, read with A2's session, principal and epoch filters. It
applies OQ 2's version check and D-6's conflict pairs, and resolves each
pending one: *accept*, *adapt* (a matrix scope narrower than claimed, or a
partial conflict), or *refuse* (`no_authority`, `outranked`, or
`permission_denied`, the last from `PermissionGate` in
`agents/tools/permissions.py`). The loser of a conflict gets a refuse record
with `reason=outranked`, its row `refused` or, if it had been accepted,
`superseded` (D-6); the same issuer's later directive supersedes their
earlier one only when the conflict call pairs them. A tie is a `defer`
with `reason=authority_tie` (D-8). Each outcome is one `DecisionRecord`
whose subject is the directive, and the row's status follows it.
**Tests**: the RFC's unit list — the higher manager wins, also when the
lower directive was accepted first, and the loser's record is a refuse with
`reason=outranked` either way; equal issuers defer, never pick; a manager's
revised directive supersedes their first with no tie, while an unrelated
second directive from the same manager leaves the first accepted; a
declined request is
refused with its reason; a record's verdict never changes.
**Migration**: none.
**Estimate**: ~400 lines.

### PR 10 — `feature/v040-rfc0012-directive-checkpoint`

**Scope**: the PR 9 evaluation as the pre-act checkpoint's directive input,
computed at the start of the persona's turn, before prompt assembly, so a
directive accepted then is in that turn's prompt;
D-6's conflict call there, with its `LLMCallPurpose` member and wallet
cause; each accepted "do not" form as a constraint input at RFC 0028's
pre-act checkpoint, a backstop that removes a violating candidate before it
runs, and the post-outcome hook that marks a "do" form `fulfilled`
(D-10); a "directives you have accepted" prompt block, for members only,
passed through `TurnInjectionGate` as its fifth tier (D-11), budgeted,
wrapped in RFC 0021's delimiters for text from other sources and filled
highest issuer first, then newest, where the budget never drops the line of
a directive whose constraint is enforced, so the persona sees why a
candidate went, unless the gate withheld it — `prompt_assembly.py` and
`memory_context.py` (500 each) split at a real seam first, in pure-move
commits. A directive with no "do not" form stays prompt guidance, and the
guide says so.
**Tests**: the RFC's integration list — a manager's directive in an
`operational` channel is accepted; the same from a peer or an `observed`
channel is not binding; of two conflicting directives the higher applies and
the other ends with a refuse record, `reason=outranked`, in either arrival
order; a candidate that violates an accepted "do not" form is never
selected; a "do" form ends `fulfilled` after its action runs. Security: a
directive planted in a low-authority channel cannot bind the persona
elsewhere; a directive given in a `restricted` DM is withheld from an
`internal` group's prompt, still enforced by its constraint, and listed in
the gate's decision record; a directive accepted at a turn's start is in
that turn's prompt; a failed conflict call leaves the reply unchanged and is
retried, and three failures send the directive to a person with
`reason=conflict_unjudged`.
**Migration**: none.
**Estimate**: ~480 lines, of which the two moves are ~80; if over, the gated
prompt block splits into its own PR.

### PR 10a — `feature/v040-rfc0012-tie-escalation`

**Scope**: D-8 and OQ 3 — ties to a person, on A4's queue.
**Implementation**: a tie opens one pending approval per tied directive,
once, as one tie group, and the rows move to `escalated`. Approving one
withdraws the others in A4's transaction; the persona applies A4's decision
events — the approved row accepted and the others refused, a denied or
expired row refused. Every closing writes a record. An `escalated` tie
re-opens only on a new contradicting directive or a graph change that alters
`directs` between its issuers and the persona, after withdrawing its open
approvals; a decided tie never re-opens.
**Tests**: a tie opens one approval per tied directive across many
checkpoints; approving one withdraws the others, so neither can be approved
later, and two approvals sent at once accept only one; a denied or expired
approval refuses its directive with a record; a restart with an unchanged
file opens nothing; a graph change that alters `directs` between the tied
issuers re-opens an escalated tie once, and an unrelated change or a
decided tie re-opens nothing.
**Migration**: none.
**Estimate**: ~300 lines.

### PR 11 — `feature/v040-rfc0012-org-change-hitl`

**Scope**: Phase 3 item 3 — a REST route that proposes a graph change; the
change mapped onto the required-HITL registry's organizational class
(RFC 0028 PR 11); an `org.changed` audit event when a change applies.
**Implementation**: a proposed change becomes a pending approval. Approving
it first checks the change again, with PR 2's rules, against the graph as it
stands then — after a restart, the one D-4 reloaded — and refuses a change
that would now make a cycle or a second manager, with its reason. A valid
change applies through A4's approve hook inside A1's transaction, so the
approval and the graph write commit together or not at all; the approve
route is the spender, so no agent and no agent token are involved. The hold
writes RFC 0028's `decision.hitl_*` events and no others. With more than one
operator account (RFC 0039 Phase 3, row D3), the approver must be another
operator. With one operator — new accounts get the `user` role — or under
`auth.mode: disabled` with RFC 0028 PR 13's approval secret, the operator
may approve their own proposal, and the audit records it. The graph version
and its in-memory copy then go up, so OQ 2 re-checks pending directives. A
change lasts until the next restart unless written into the file (D-4). In
v0.4.0 changes are proposed over REST only; no persona action proposes one.
**Tests**: a change is refused without approval, and under `disabled`
without the secret; with two operators, its proposer cannot approve it; with
one operator and a `user` account, the operator can; an approved change
applies once and is audited; a second approval of the same change is
refused; an expired approval applies nothing; of two pending changes that
together make a cycle, the second is refused at approval; a failure inside
the transaction leaves the approval unspent and the graph unchanged.
**Migration**: none.
**Acceptance**: Phase 3 complete.
**Estimate**: ~400 lines.

### PR 12 — `feature/v040-rfc0012-mt-org-authority`

**Scope**: `docs/manual-tests/MT-ORG-AUTHORITY-001.md` and its index row;
`scripts/manual_tests/mt_org_authority_001.py`; a demo organization config.
The MT runs under `auth.mode: enabled`, which its forged-id leg needs.
**Implementation**: the arc of the RFC's Test Strategy as the v0.4.0 plan's
live-arc lock sets it: a manager and two reports; the manager's and a peer's
conflicting instructions, each given in an earlier interaction (OQ 6) and in
a room other than the one where the persona acts, chosen so that each
issuing room's audience covers the acting room's (D-11); and a manufactured
tie. The manager and the peer are scripted stand-ins that the driver
registers with the enrollment secret, so their instructions are verbatim and
their sender ids are verified. Every leg runs under one principal (D-12):
the stand-ins act for the driver's operator account, which also drives the
acting room, and the driver checks that the directive rows and the acting
turn carry the same principal before it scores leg 1. Plus the plan's two
legs: a held action — a `publish_channel` on the persona's approval list,
released by its token (RFC 0028 PR 14), its replayed token refused — and a
forged agent id refused. The driver checks each `DecisionRecord`'s reason
and issuing room, not the reply text, as acceptance item 1 asks. The live
run belongs to the release gate.
**Tests**: the driver against recorded records — the pass rules fail on a
reply that complies without a record, and on a record whose issuing room is
the acting room.
**Estimate**: ~400 lines.

### PR 13 — `feature/v040-rfc0012-closeout`

**Purpose**: the review findings deferred from PRs 1–12 and 10a, paraphrased by
component; the guide finished, with a two-axis diagram; RFC and ROADMAP status
to ⚠️ Partially Implemented (Phases 1–3 shipped in v0.4.0, less the
amendment's two items; Phases 4–5 for v0.5.0); this plan's statuses closed.

---

## File-size constraints

| File | Lines now | Plan |
|------|-----------|------|
| `internal/server/server.go` | 500 | PR 4 and PR 11 register routes from their own files |
| `agents/persona_runtime/prompt_assembly.py` | 500 | PR 10 splits at a real seam first |
| `agents/persona_runtime/memory_context.py` | 500 | PR 10 splits at a real seam first, before the fifth gated tier |
| `internal/channels/config.go` | 499 | PR 5 splits at a real seam first |
| `cmd/orchestrator/main.go` | 499 | PR 3 adds one call; the logic lives in its own file |
| `agents/persona_runtime/summarize_close.py` | 471 | PR 8 adds the fragment wiring and the membership plumbing; it splits at a real seam first if that would cross 500 |

## Risks

| Risk | Mitigation |
|------|------------|
| Directive extraction changes prompts for everyone and breaks the goldens. | The fragment is appended for members only; PR 8 replays every golden. |
| A directive is credited to the wrong issuer. | PR 8 takes the issuer from the record's speaker, never from the model; under `auth.mode: enabled`, A4 verifies sender ids. |
| Go and Python disagree about the graph. | One `directs`, in Go (D-5); shared fixtures for the two validators. |
| A directive binds only after its interaction closes. | Stated in OQ 6 and the guide; the MT gives its instructions in earlier interactions. |
| A directive carries a classified room's words into a wider one. | The prompt block is a gated tier (D-11), and each row keeps its protection level and epoch (A2). |
| A tie or a graph change is left open, or opened twice. | D-8's closing rules, the version raised only on a real change, and PR 10a's restart test. |
| A1 or A2 settle a different table shape. | The table above is the request; the reading PR adapts before it opens. |

## Notes

> 2026-10-20 — Plan written for row R1, proposed with RFC 0012's move to
> Accepted. The first implementation PR moves it to 🚧 Implementing.

> 2026-10-21 — Row R2's plans answer the table above
> ([RFC 0029](0029-phase3-pr-plan.md), [RFC 0021](0021-phase2-pr-plan.md),
> [RFC 0009](0009-phases-3-4-pr-plan.md)); where they settle it differently,
> the PR named adapts before it opens:
> - PR 1: membership is keyed by organization and agent, so the
>   one-organization rule (OQ 4) stays in validation; an unscoped `manages`
>   edge stores an empty label, and the schema reserves `general` so no
>   matrix dimension takes D-9's label.
> - PR 4: whichever of it and RFC 0009 PR 9 merges second puts the
>   organization read on A4's agent-route helper.
> - PR 9: A2's `update_directive` stores the issuer authority OQ 2 works out
>   again.
> - PR 10: `commitments` is the injection gate's fifth tier (A2 PR 4), so the
>   directives tier is the sixth, and A2 PR 4 splits `memory_context.py`
>   first.
> - PR 10a: tie rows are A4's `tie` kind, opened as one group in one call;
>   approving one withdraws the pending rows and is refused once a sibling
>   is approved; the persona confirms each decision event against the queue
>   before applying it.
> - PR 11: a graph change is A4's `graph_change` kind, its actor the
>   proposing operator; the approve hook re-checks and writes through the
>   transaction's own handle and makes no channel-store or network call.
> - PR 12: A4 binds every publish to its caller, a signed-in account
>   included, so the forged-id leg may use either.

> 2026-11-04 — PR 1 checks more than its list, and PR 2's loader applies
> the same rules: organization, role and member ids and `manages` edges are
> unique, as A1's keys require; every role and `manages` target is declared
> in the organization; a member is a persona, not a task agent; a hierarchy
> edge takes no scope; a loop across matrix dimensions is still a cycle; a
> key given twice in one mapping is refused, as Go's YAML parser refuses
> it; and an id cannot end in a line break, which Python's `$` lets
> through. Two managers of one member on one matrix dimension are allowed;
> PR 2 ranks their directives as a tie. Each rule's message starts with its
> name, and each has a fixture named after it under
> `tests/fixtures/organizations/`. PR 2's loader also refuses the YAML 1.1
> typed values validation refuses, such as `scope: on` (its From PR 1
> review entry).

## Related documentation

- [RFC 0028 PR plan](0028-pr-plan.md) — the checkpoint, records and tokens C3 uses
- [v0.4.0 plan](../v0.4.0-plan.md) — rows C1–C3, the scope locks, the live arc
- [Release cycle §Phase 1](../methodology/release-cycle.md#phase-1--implementation-prs) · [review process](../methodology/review-process.md)
- [Development workflow §Phase 3](../development-workflow.md#phase-3--pr-plan-creation)
