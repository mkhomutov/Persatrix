---
id: ISSUE-0140
summary: "Under auth.mode: enabled the whole persona fleet gets HTTP 401 on the channel roster fetch, because GET /api/v1/agents is policyAuthenticated and agents hold no accounts — the personas degrade to an empty roster, which silently weakens --mention-all resolution and the RFC 0030 Tier B member-count gating Fixed: under `enabled` the agent list admits an agent token, and recall the token of the persona the path names."
status: resolved
severity: medium
area: channels
created: 2026-09-06
closed: 2026-12-09
closed_pr: 1174
refs:
  - internal/server/agent_route_policy_test.go
  - docs/guides/agent-credentials.md
  - docs/manual-tests/v0.3.15-execution-report.md
  - docs/rfcs/0039-user-accounts-authentication.md
  - docs/rfcs/0030-amendment-relevance-gated-response.md
  - docs/rfcs/0009-security-sandboxing.md
---

## Summary

Turn authentication on and the persona fleet can no longer read the channel
roster. Every agent logs one `401` at startup and carries on with an empty
roster, so the two features that ask "who else is in this room?" quietly answer
"nobody".

## Context

Found live during the v0.3.15 release-prep arc
([execution report](../manual-tests/v0.3.15-execution-report.md), finding F-2).
All three agents logged, once at startup:

```
channels: roster fetch http://orchestrator:8080/api/v1/agents returned HTTP 401
```

`GET /api/v1/agents` is `policyAuthenticated`
([`internal/server/auth_policy.go`](../../internal/server/auth_policy.go)) and the
personas are unauthenticated callers **by design** — the fleet holds no accounts,
which is why every agent-authored turn resolves the shared `local` principal. So
this is not a misconfiguration: it is the designed auth posture meeting a route
the agents need.

The arc itself was unaffected, which is the point — nothing failed loudly.

## Impact

The roster is not decorative. It feeds:

- **`--mention-all` resolution** — expanding "everyone" to a member list.
- **RFC 0030 Tier B relevance gating**, via `salience_max_channel_members`, which
  compares the room's member count against a threshold to decide how strictly to
  gate speaking.

With an empty roster both read a room as smaller than it is. The failure mode is
a *behavioural* drift under `auth.mode: enabled` — personas gating differently
than the same deployment gates with auth off — with no error surfaced after the
single startup line. No existing gate covers the interaction between RFC 0039
auth and the channel layer's own service-to-service calls.

## Proposed fix / investigation path

Three shapes, roughly in increasing order of cost:

1. **Reclassify the route.** The roster is already effectively public — channel
   history and the publish response are public by design on the same surface — so
   `policyPublic` for `GET /api/v1/agents` would match the surrounding posture.
   Cheapest, and widens an unauthenticated read surface.
2. **Carve out the fleet at the network layer**, the mitigation the startup WARN
   about the ungated publish surface already names. Deployment-side, not code.
3. **[RFC 0009](../rfcs/0009-security-sandboxing.md) agent authentication** — the
   designed answer, which lets these routes stop being public rather than making
   one more of them so.

Worth deciding alongside [ISSUE-0132](ISSUE-0132-memory-egress-gate-blind-to-room-audience.md),
since audience-scoped egress makes the roster load-bearing for a third consumer.

## Notes

Filed at v0.3.15 release-prep PR 2 from the PR 1 arc's F-2. Not release-blocking
for v0.3.15 — it predates this cycle's changes and touches none of the
attribution axes — and is carried as a Known Gap on the
[v0.3.15 release checklist](../v0.3.15-release-checklist.md#6-known-gaps-to-document-in-release-notes).

> 2026-09-07 — **v0.3.16 planning-readiness: default = deferred, stated
> out of scope.** The ROADMAP row calls this load-bearing for the audience
> gate. The [ISSUE-0132](ISSUE-0132-memory-egress-gate-blind-to-room-audience.md)
> plan-opening defaults take a type-agnostic member-id audience and split
> the roster fetch so the public channel-members half survives the
> directory `401` — so the gate does not need the directory, and this issue
> returns to its path only if the shadow verdict motivates a person-only
> audience. The fix shape (route, network carve-out, RFC 0009 agent tokens)
> is decided with RFC 0009, not at a patch-release plan opening.
>
> 2026-09-08 — **Confirmed out of scope at the v0.3.16 plan opening** ([v0.3.16 scope locks](../v0.3.16-scope-locks.md) lock 3); the ROADMAP row that called this load-bearing for the audience gate is corrected in the same PR.
>
> 2026-09-15 — **Observed live at the v0.3.16 release-prep arc**
> ([execution report](../manual-tests/v0.3.16-execution-report.md), Leg 5
> under `auth.mode: enabled`): on the same persona turn the fleet drew the
> directory `401` described here **and** a second one on the persona's
> `channels:recall` tool (`POST /api/v1/personas/{id}/recall`, also
> `policyAuthenticated`), so the persona told the asker "channel history is
> unreachable right now". The audience gate was unaffected, as the
> plan-opening default intended: its channel-members fetch answered (one
> fetch, zero *fetch-failed*) and both DM-taught entries were withheld at
> *withhold-disjoint*. The recall route is one more caller of the fix shape
> decided with RFC 0009; nothing changes here for v0.3.16.

> 2026-10-18 — **v0.4.0 planning-readiness: slotted v0.4.0** by [ruling
> (q)](../v0.4.x-sequencing.md#rulings) of [v0.4.0's
> shape](../v0.4.x-sequencing.md#amendment-2026-10-18--v040s-shape-its-prerequisites-its-cuts-and-the-end-of-the-v03x-line):
> shape 3 above, agent authentication through RFC 0009, is the designed fix,
> and v0.4.0 now builds it (ruling n). Plan-opening default: shape 3, by the
> agent-identity lock's default route, which checks RFC 0009's tokens on the
> agents' REST calls. The directory route stays `policyAuthenticated` and
> accepts an agent token as well as a signed-in account. The
> `channels:recall` route is `policyOperator`, not `policyAuthenticated` as
> the 2026-09-15 note says, because it exposes persona memory; a token alone
> would turn its `401` into a `403`. So an agent token there admits only the
> persona the path names, which is the persona's own memory (the tool sends
> its own agent ID), and accounts still need the operator role. Shapes 1 and
> 2 are not taken.

> 2026-12-09 — resolved by [#1174](https://github.com/mkhomutov/Persatrix/pull/1174), by shape 3. Under `auth.mode: enabled`
> `GET /api/v1/agents` admits an agent token beside a signed-in account, so
> the fleet fetches its roster, and `POST /api/v1/personas/{id}/recall`
> admits the token of the persona the path names beside an operator, so a
> persona recalls its own channel history and not another's. The regression
> test is `TestAgentRoutes_AdmitTheCallersTheTableNames`. The fleet needs the
> enrollment secret to get its tokens
> ([guide](../guides/agent-credentials.md#give-the-fleet-the-enrollment-secret));
> the fix was not run against a live fleet, which is the plan's PR 11.
