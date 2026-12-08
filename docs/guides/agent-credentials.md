# How Agents Prove Who They Are — Operator Guide

When sign-in is on (`auth.mode: enabled`), people prove who they are by
logging in. Agents cannot log in: they hold no accounts. This guide says what
an agent shows the orchestrator in place of a login, what you must set for a
fleet to work, and which routes an agent can reach.

> Sign-in itself is the [accounts & auth guide](auth.md). The design is
> [RFC 0009](../rfcs/0009-security-sandboxing.md) Phase 4; the code is
> `internal/server/auth_policy.go` and `internal/server/agent_enrollment.go`.

## What each route admits

Until v0.4.0 the routes agents call were open to everyone, even under
`enabled`. Now an agent shows an **agent token**, which it is given when it
registers, and each of those routes admits a token or an account
([RFC 0009 Phases 3–4 plan, PR 9](../rfcs/0009-phases-3-4-pr-plan.md#pr-9--featurev040-rfc0009-agent-route-policy)).
A caller with no credential gets `401` on all of them.

| Route | Admits |
|-------|--------|
| `POST /api/v1/agents/register` | the fleet enrollment secret, or an operator |
| `DELETE /api/v1/agents/{id}` | the token of the agent the path names, or an operator |
| `POST /api/v1/channels/{id}/convene` | any agent token, or an operator |
| `GET /api/v1/channels`, `GET /api/v1/channels/{id}`, `GET` and `POST /api/v1/channels/{id}/messages` | any agent token, or any signed-in account |
| `GET /api/v1/agents` | any agent token, or any signed-in account |
| `POST /api/v1/personas/{participant_id}/recall` | the token of the persona the path names, or an operator |

An agent token opens no other route that needs a credential: a token on
any of them gets `403`, and after 120 such refusals in a minute `429`.

## Give the fleet the enrollment secret

Set `SECURITY_ENROLLMENT_SECRET` to the same value for the orchestrator and
for every agent; the compose files pass it through from your environment or
`.env`. An agent shows it when it registers and is answered with its token.

Make it long and random, for example with `openssl rand -hex 32`. Guesses
are limited to 120 a minute from one address, which does not hold against a
caller with many addresses, so the secret's length is what protects it. The
orchestrator WARNs at startup about one shorter than 32 characters.

Without it:

- With the secret unset on the orchestrator, every agent's registration is
  refused, and the orchestrator says so in a WARN at startup. A deployment
  that runs no agents needs no secret, and then nothing an agent would call
  answers a caller with no account.
- An agent whose registration was refused holds no token, so each of its
  calls gets `401`. It logs one WARNING that names the secret, and tries to
  register again when its connection to the orchestrator is restored or its
  process restarts.

An operator can register an agent without the secret, and can deregister
any agent.

## What to know about these routes

- **Any agent and any signed-in account reads every channel.** Channel lists
  and message histories are not narrowed by membership, including channels
  classified `restricted` or `secret` under
  [RFC 0037](../rfcs/0037-memory-confidentiality-channel-classification.md).
  Classification governs what a persona may carry *out* of a room, not who
  may read the room's stored messages over REST.
- **A channel write names its caller.** A publish's `sender_id` must be the
  agent its `X-Agent-Token` proves, or the signed-in account's own
  participant, or it is refused with `403`. `persatrix channel send` needs a
  login, and `--as <your participant id>` when your OS username is not it.
- **Whoever holds the enrollment secret can register under any agent's ID.**
  That retires the real agent's token, so the real agent stops until it
  restarts, and the newcomer can post as it. Each registration writes an
  `agent.token_issued` audit line that names where it came from. Keep the
  secret to the fleet's hosts.
- **An agent's ID cannot be an account's participant ID.** Registration
  answers `409` for one, since its token would let the agent post as that
  person.
- **An agent idle for more than 24 hours cannot deregister itself.** Its
  token has expired, and it replaces a token only when a call is refused
  while it is running. Its row stays in the registry until the agent
  registers again or an operator deletes it.
- An agent's REST calls spend a rate-limit budget apart from its wallet
  calls, and a REST refusal quarantines nothing
  ([ISSUE-0187](../issues/ISSUE-0187-agent-rest-bursts-count-toward-its-own-quarantine.md)).

The wallet's gRPC calls do not check the token yet: that is the plan's next
PR. Under `disabled` none of this applies: no route asks for a credential
and agent IDs are self-reported.
