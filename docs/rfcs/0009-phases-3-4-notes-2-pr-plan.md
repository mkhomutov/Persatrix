# RFC 0009 — PR Implementation Plan (Phases 3–4): notes on merged PRs, part 2

**Plan**: [RFC 0009 Phases 3–4 PR plan](0009-phases-3-4-pr-plan.md)
**RFC**: [0009-security-sandboxing.md](0009-security-sandboxing.md)
**Part 1**: [notes on merged PRs](0009-phases-3-4-notes-pr-plan.md), PRs 3 and 5 to 7
**Split out**: 2026-11-04, unchanged, from the plan, when PR 4's review
took the plan toward its 8 000-word cap and part 1 had no room for PR 8.
Each merged PR's implementation note and review findings from PR 8 on move
here; its scope, tests and estimate stay in the plan.

---

## PR 8 — `feature/v040-rfc0009-token-middleware`

Merged as [#1085](https://github.com/mkhomutov/Persatrix/pull/1085) on
2026-11-04.

**Implementation note (2026-11-03)**: how this PR meets
[the plan's scope](0009-phases-3-4-pr-plan.md#pr-8--featurev040-rfc0009-token-middleware).
Each point not settled there is a new default this PR's review confirms or
overturns.

- **Where.** `internal/server/agent_token_check.go` reads the token in the
  auth middleware before the route's policy, so a refused token gets its own
  code on any route; `internal/server/publish_sender.go` holds the sender
  check; `security.WithAgentID` hands the limiter the verified agent.
- **Refusals.** A token `Check` refuses gets a 401 with its code; a good one
  beside an `X-Agent-ID` naming another agent gets `AGENT_TOKEN_INVALID`; a
  token beside an account credential, bearer or cookie, gets a 400, which no
  agent reads as a token refusal. Each writes `agent.token_invalid` with a
  reason, the source, and the claimed ID if an agent could hold it, never the
  token. A Python drift test pins the codes to the agents' constants.
- **Refusals per source (new default).** A refused call never reaches the
  rate limiter, and each line is flushed at once, so one address is refused
  at most 120 times a minute, sized as registrations are; past that, 429 and
  no line.
- **The sender.** A refused publish gets 403 and `authz.denied` with reason
  `sender_not_caller`. A caller with no credential is refused too, but until
  PR 9 requires the enrollment secret anyone can register an agent's ID and
  post as it (review F-1), and anonymous reads stay. The CLI's `channel send` sends
  the OS username unless given `--as`, so a person whose participant ID
  differs passes `--as`; PR 11's guide says so.
- **Budgets.** One limiter still: an agent's REST budget is kept under
  `rest:<id>`, the same size as its wallet budget, and a REST refusal records
  no violation in either mode. Under `enabled` both go by the token's agent;
  a call naming an agent without its token spends the anonymous budget (new
  default), a registration its address's (review F-2), and a header naming
  a quarantined agent is still refused. Wallet calls still feed the
  breaker, so about 33 posts a minute into a channel can still quarantine
  its personas through their leased bids: ISSUE-0194.
- **F-9.** `IssuableAgentID` refuses `local`; a server test pins it to
  `channels.DefaultPrincipalID`.
- **F-15.** `AgentServer.stop` deregisters after the gRPC grace, the order
  RFC 0004's shutdown sequence gives, so an RPC finishing inside the grace
  still publishes. A persona's channel turn runs on its event loop, which
  the grace does not wait for: one still running after it loses its publish
  under `enabled`, as it would if the process were killed. `close_memory`'s
  wallet calls stay PR 10's.
- **F-4.** No code of its own for a replaced token: an agent told "replaced"
  would register again, so a rolling restart's old process would take the
  ID back from the new one, each retiring the other's token. The race F-4
  found stays: it needs a stalled registration overtaken by a later one, and
  the stopped agent logs why.

**Review findings** (PR 8): F-1 to F-12 are an independent review's, each
Medium one proved by running it, and F-13 the author's.

| Finding | Severity | Description | Disposition |
|---------|----------|-------------|-------------|
| F-1 | Medium | Registration admits a caller that shows no secret and deregistration is open, so anyone can register a live agent's ID, publish with the token, and stop the real agent, whose token now reads revoked, until it restarts. The auth guide, the CHANGELOG and ISSUE-0187's note said nobody without a credential could post | Docs fixed in-PR: the residual is back in each. The code → deferred to PR 9 (noted there) |
| F-2 | Medium | Under `enabled` a registration shows no token, so it spent the budget every caller with no account shares: anyone spending that kept every agent from registering, and an agent that missed its registration had every publish refused | Fixed in-PR: under `enabled` a registration spends its address's budget, `register:<address>`; `TestRegistration_UnderEnabledSpendsItsAddressesBudget` |
| F-3 | Medium | The two new audit lines anyone can cause copied the request's path and method whole, so one refused call wrote a line of about 900 KB | Fixed in-PR: both cut to 256 bytes, with a test for each line |
| F-4 | Medium | ISSUE-0187 was resolved while its high outcome still happens through the personas' wallet bids, about 33 posts a minute, and no issue tracked that; its note also called step 5 fixed | Filed as [ISSUE-0194](../issues/ISSUE-0194-channel-posts-quarantine-personas-through-their-bids.md) (high), for PR 16's Known Gaps; ISSUE-0187's note corrected |
| F-5 | Low | PR 7's F-18 starts doing harm here: under `enabled` an agent with no token has every publish refused with 403, which its client never takes as a cue to register | → deferred to PR 9 (noted there) |
| F-6 | Low | An agent can register under a signed-in account's participant ID and publish as that person | → deferred to PR 9 (noted there) |
| F-7 | Low | The autonomous-channels guide still said a persona refused over its REST budget is quarantined | Fixed in-PR |
| F-8 | Low | No upgrade note said that an agent from before PR 7 shows no token, so under `enabled` its publishes are refused | Fixed in-PR: added to the upgrade note on publishes |
| F-9 | Info | Two mutants survived: dropping the audit line's filter on the claimed ID, and dropping the refusal of a bare `Authorization` header beside a token | Fixed in-PR: a test for each; both mutants are now caught |
| F-10 | Info | With deregistration after the grace, the orchestrator may still send work to a closing agent for up to the grace, 30 s by default. RFC 0004 gives that order | Noted |
| F-11 | Info | `channel_session_override.go` and `channels/principal_restamp.go` still call the sender unchecked, and say agent tokens have not shipped; partly true until PR 9 | → deferred to PR 9 (noted there) |
| F-12 | Info | +1,125 lines at review, 688 of them tests, past the ~450 estimate and the 500-line target | Noted |
| F-13 | Low | One limiter now holds two budgets per agent, so `SECURITY_RATE_LIMIT_MAX_AGENTS`, 1 000 by default, covers about 500 agents before the least recently used is dropped and starts afresh | Fixed in-PR: the setting's comment and the CHANGELOG say so |

## PR 9 — `feature/v040-rfc0009-agent-route-policy`

**Implementation note (2026-12-08)**: how this PR meets
[the plan's scope](0009-phases-3-4-pr-plan.md#pr-9--featurev040-rfc0009-agent-route-policy).
Each point not settled there is a new default this PR's review confirms or
overturns.

- **Where.** `agentRoute` in `internal/server/auth_policy.go` registers a
  route with its account policy and what it admits from an agent: any agent's
  token, or only the token of the agent its path names. `enforcePolicy` reads
  the row. G-6's nine routes are registered through it, and no route is
  public for an agent's sake any more. The organization read and RFC 0028's
  spend route are not merged yet; they register the same way.
- **The agent a path names** is read as the router reads it: segment by
  segment, each unescaped. So a token for `a` does not pass for a path whose
  ID the router reads as `a/b`, and a path the router would redirect admits
  no agent.
- **A proven agent where its token opens nothing (new default)** gets `403`
  and an `authz.denied` line with its ID and the reason `agent_not_admitted`,
  as an account below a route's role does. One agent gets 120 of them a
  minute, then `429` and no line (review F-1). An account's refusals are
  still not counted.
- **Registration.** The gate lets every caller reach the handler, which
  checks the secret after the per-source registration limit, so that limit
  bounds guesses. Under `enabled` the handler admits the right secret or an
  operator's session, and refuses everything else with `401` and an
  `agent.token_invalid` line whose reason is `enrollment_secret`,
  `enrollment_secret_absent` or `enrollment_secret_unset`. The answer says
  "invalid enrollment secret" for a wrong one and "enrollment secret
  required" otherwise. With no secret set
  only an operator registers an agent, which is what G-6's "or an operator
  session" allows; every enrollment by secret is refused. A signed-in user
  who shows the secret is admitted, since the secret is what an agent holds.
- **Startup.** The WARN about the open agent ingress is removed. Under
  `enabled` with `SECURITY_ENROLLMENT_SECRET` unset the orchestrator WARNs
  and names the setting, on any bind. It is a WARN and not an error because
  a deployment that runs no agents needs no secret: that is how ISSUE-0117
  is closed, with no `auth.agent_ingress` setting. A secret shorter than 32
  characters is WARNed about too, in either mode (review F-7, new default).
- **PR 6's F-10.** `docker-compose.yaml` passes the secret to the
  orchestrator and its six agents, and `docker-compose.multivendor.yaml` to
  the one agent it adds. The other compose files add no service, and compose
  merges their environment with the base file's.
- **PR 7's F-5 (new default).** An expired token is not admitted on
  deregistration: the plan's second branch is taken. An agent idle past 24
  hours leaves its row when it stops, and the guide says what clears it: the
  agent's next registration, or an operator's delete.
- **PR 7's F-18 and PR 8's F-5 (new default).** The plan's first branch: an
  agent that holds no token and is answered `401` logs one WARNING that says
  so and names the secret, and logs it again only after it has held a token.
  It does not register on such a refusal. A refused registration would be
  refused again, and one that never arrived is retried when the connection
  is restored.
- **PR 8's F-1.** Deregistration admits the token of the agent the path
  names, or an operator. Its `agent.deregistered` line says which.
- **PR 8's F-6.** Under `enabled`, registration answers `409` for an ID that
  an account's participant holds, after the secret check, so the route tells
  only a caller who may register which IDs are held. The other direction is
  not checked: an account can still be created with a registered agent's ID
  as its participant.
- **PR 8's F-11.** The comments in `channel_session_override.go`,
  `channels/principal_restamp.go`, `channel_types.go` and
  `persona_recall_handlers.go` say what holds in each mode.
- **What no longer reaches the limiter.** Under `enabled` a caller with no
  credential is refused before the rate limiter on every route but
  registration, which spends its address's budget. So nothing spends the
  budget that callers with no account share, and an `X-Agent-ID` naming a
  quarantined agent, with no token, gets the gate's `401` and not `403
  QUARANTINED`.
- **Left as it was.** `GET /api/v1/agents/{id}` admits accounts only: no
  agent calls it. Any agent's token reads every channel, as G-6 says. The
  wallet's gRPC calls check no token until PR 10, and MT-AUTH-001 and the
  guide's walkthrough are PR 11's; this PR adds the guide
  [how agents prove who they are](../guides/agent-credentials.md), split out
  of the auth guide, which the new section took past its 3 000 words.

**Review findings** (PR 9): F-1 to F-11 are an independent review's. It
found no High and no Medium one, tried path, method and credential tricks
against the gate through the real handler, and ran 13 mutants, of which the
PR's tests caught 11. Those it proved by a run are marked.

| Finding | Severity | Description | Disposition |
|---------|----------|-------------|-------------|
| F-1 | Low | An agent with a good token got `403` and a flushed `authz.denied` line for every call to a route its token does not open, with no limit: the gate runs before the rate limiter. Proved: 1 000 calls wrote 1 000 lines | Fixed in-PR: 120 a minute for one agent, then `429` and no line; `TestAgentRoutes_AnAgentsRefusalsAreLimited` |
| F-2 | Low | The account's `authz.denied` line, in the function this PR edits, still copied the request's path and method whole. Proved: a 20 000-character path wrote a 20 008-character field | Fixed in-PR: both cut to 256 bytes |
| F-3 | Low | No test covered the cut on the agent's line: the mutant that removed it passed | Fixed in-PR: `TestAuthzDenied_BoundsThePathAndMethod`, for an agent and an account |
| F-4 | Low | The startup WARN was tested only by calling it with a boolean, so a start-up that never passed "unset" passed every test, and the secret was read from the environment in two places | Fixed in-PR: one reader, and a test that runs the start-up path with the secret unset, blank and set |
| F-5 | Low | Two things the note says of the agent's log line were untested: that it is logged again once a token was held and lost, and not while shutting down | Fixed in-PR: a test for each; both mutants are now caught |
| F-6 | Low | Present-tense text elsewhere still called these routes public or said the fleet gets `401` on its roster: both specs, the channels guide, six code comments, and MT-AUTH-001's scope | Fixed in-PR: each says what holds in each mode. MT-AUTH-001 now says its Leg 2 no longer passes as written; its rewrite → deferred to PR 11 (noted there) |
| F-7 | Low | The secret is now all that stands before registration, any length was accepted, and guesses are limited per address only. Proved: 120 guesses a minute from one address, then `429` | Fixed in-PR: the guide says how to make one, and startup WARNs about one under 32 characters. The limit per address stays: Noted |
| F-8 | Info | The guide said an agent token gets `403` on every other route, and a public one answers it | Fixed in-PR |
| F-9 | Info | A wrong secret was answered "enrollment secret required", in both modes, which reads as if none was sent | Fixed in-PR: the two answers read apart again |
| F-10 | Info | An older race test waited for ever, where it should fail, once a registration can be refused before the registry | Fixed in-PR: both its waits are bounded |
| F-11 | Info | The ROADMAP's latest-changes note was added to and not shortened; RFC 0009 had no dated note for this PR; the manual-test preflight does not check that the secret is set; this plan has 233 words left | Fixed in-PR: the ROADMAP note and the RFC's. The preflight → deferred to PR 11 (noted there). The word count: Noted |
