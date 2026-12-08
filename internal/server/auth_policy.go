package server

import (
	"net/http"
	"net/url"
	"slices"
	"strings"
)

// The §E per-route policy table (RFC 0039 Phase 2) — the route-by-route
// assignment that folds the design review's OQ #6. Three groups:
//
//   - public — identity-free surfaces (health, login, the console
//     shell).
//
//   - authenticated — the human read surface plus chat (§K: chatting is
//     what the `user` role exists for).
//
//   - operator — everything that mutates shared state (workflow runs,
//     deletions, channel/member/config administration, sessions), plus
//     unquarantine (§H) and persona-memory recall (read-shaped but a
//     memory-exposure surface).
//
// Anything unregistered resolves to operator — the §E fail-closed
// default, so a newly added handler is never accidentally world-open.
//
// Agents hold no accounts. A route an agent calls is registered with
// agentRoute, which says what it admits beside its account policy (RFC
// 0009 Phases 3–4 plan PR 9, design point G-6): any agent's token, or only
// the token of the agent its path names. Until that PR these routes were
// public, since an agent had nothing to show (ISSUE-0117). A route
// registered with reg admits no agent.

// agentAdmission is what a route admits from an agent, beside the account
// policy every route has.
type agentAdmission int

const (
	// admitNoAgent: an agent token opens nothing here.
	admitNoAgent agentAdmission = iota
	// admitAnyAgent: a good agent token, whoever's.
	admitAnyAgent
	// admitNamedAgent: only the token of the agent the path names.
	admitNamedAgent
	// admitEnrollment: registration, which shows the fleet enrollment
	// secret and no token. The gate lets every caller through to the
	// handler, which checks the secret after its per-source limit, so that
	// limit bounds guesses at it (agent_enrollment.go).
	admitEnrollment
)

// policyHandler is a sentinel http.Handler carrying a route's policy.
// It is registered on the policy mux purely to be *found*; it is never
// invoked.
type policyHandler struct {
	policy routePolicy
	agents agentAdmission
	// named is the path segment holding the agent's ID, counted from 0
	// after the leading slash, when agents is admitNamedAgent.
	named int
}

func (policyHandler) ServeHTTP(http.ResponseWriter, *http.Request) {}

// admitsAgent reports whether the route admits r from the agent agentID,
// which a good token has proved; "" is no agent. For a route bound to the
// agent its path names, the path's segment is read as the router reads it:
// segment by segment, each unescaped, so `a%2Fb` is one segment and never
// the agent `a`.
func (p policyHandler) admitsAgent(r *http.Request, agentID string) bool {
	if agentID == "" {
		return false
	}
	switch p.agents {
	case admitAnyAgent:
		return true
	case admitNamedAgent:
		segments := strings.Split(strings.TrimPrefix(r.URL.EscapedPath(), "/"), "/")
		if p.named >= len(segments) {
			return false
		}
		named, err := url.PathUnescape(segments[p.named])
		return err == nil && named == agentID
	}
	return false
}

// policyMux resolves a request to its §E policy using ServeMux's own
// pattern semantics — method-aware, {id} wildcards, longest-pattern-wins
// — so policy matching can never drift from route matching. A method
// mismatch or an unregistered path yields a non-sentinel handler and
// falls to the operator default (this also means a wrong-method request
// on a public route answers the gate's 401 rather than a 405 under
// `enabled` — fail closed, and no route-existence oracle).
var policyMux = newPolicyMux()

// agentRoute registers on m a route an agent calls: pattern, the account
// policy it would have with no agent in the picture, and what it admits
// from an agent. For admitNamedAgent, wildcard is the pattern's wildcard
// that holds the agent's ID, as in "{id}". Every agent route goes through
// here, later rows' included (RFC 0012's organization read, RFC 0028's
// spend route), so one table says what agents reach.
func agentRoute(m *http.ServeMux, pattern string, p routePolicy, agents agentAdmission, wildcard string) {
	h := policyHandler{policy: p, agents: agents}
	if agents == admitNamedAgent {
		_, path, _ := strings.Cut(pattern, " /")
		h.named = slices.Index(strings.Split(path, "/"), wildcard)
		if h.named < 0 {
			panic("agentRoute: " + pattern + " has no wildcard " + wildcard)
		}
	}
	m.Handle(pattern, h)
}

func newPolicyMux() *http.ServeMux {
	m := http.NewServeMux()
	reg := func(pattern string, p routePolicy) {
		m.Handle(pattern, policyHandler{policy: p, agents: admitNoAgent})
	}

	// Identity-free surfaces.
	reg("GET /healthz", policyPublic)
	reg("POST /api/v1/auth/login", policyPublic)
	reg("GET /ui", policyPublic)
	reg("GET /ui/", policyPublic)
	// The console boot endpoints stay public: the SPA calls them before
	// any login form could have run (RFC 0048).
	reg("GET /api/v1/ui/config", policyPublic)
	reg("GET /api/v1/ui/context", policyPublic)

	// The routes agents call (G-6). Registration: the fleet enrollment
	// secret, or an operator. Deregistration: the agent itself, or an
	// operator, so no one else stops a live agent.
	agentRoute(m, "POST /api/v1/agents/register", policyOperator, admitEnrollment, "")
	agentRoute(m, "DELETE /api/v1/agents/{id}", policyOperator, admitNamedAgent, "{id}")
	// The standing-timer callback.
	agentRoute(m, "POST /api/v1/channels/{id}/convene", policyOperator, admitAnyAgent, "")
	// What the personas read and publish through, and the CLI and the
	// console beside them.
	agentRoute(m, "GET /api/v1/channels", policyAuthenticated, admitAnyAgent, "")
	agentRoute(m, "GET /api/v1/channels/{id}", policyAuthenticated, admitAnyAgent, "")
	agentRoute(m, "GET /api/v1/channels/{id}/messages", policyAuthenticated, admitAnyAgent, "")
	agentRoute(m, "POST /api/v1/channels/{id}/messages", policyAuthenticated, admitAnyAgent, "")
	// The roster the personas fetch (ISSUE-0140).
	agentRoute(m, "GET /api/v1/agents", policyAuthenticated, admitAnyAgent, "")
	// A persona recalls its own memory; anyone else's takes an operator.
	agentRoute(m, "POST /api/v1/personas/{participant_id}/recall", policyOperator, admitNamedAgent, "{participant_id}")

	// The authenticated human surface.
	reg("POST /api/v1/auth/logout", policyAuthenticated)
	reg("GET /api/v1/auth/whoami", policyAuthenticated)
	reg("GET /api/v1/workflows", policyAuthenticated)
	reg("GET /api/v1/workflows/{id}/status", policyAuthenticated)
	reg("GET /api/v1/agents/{id}", policyAuthenticated)
	reg("GET /api/v1/executions/{id}/logs", policyAuthenticated)
	reg("GET /api/v1/executions/{id}/logs/stream", policyAuthenticated)
	reg("GET /api/v1/cost/summary", policyAuthenticated)
	reg("POST /api/v1/agents/{id}/chat", policyAuthenticated) // §F verified claim
	reg("GET /api/v1/agents/{id}/chat/history", policyAuthenticated)
	reg("GET /api/v1/agents/{id}/interactions/closed", policyAuthenticated)
	reg("GET /api/v1/sessions", policyAuthenticated)
	reg("GET /api/v1/sessions/{id}", policyAuthenticated)
	reg("GET /api/v1/channels/{id}/activity", policyAuthenticated)
	reg("GET /api/v1/channels/{id}/messages/{msg_id}/thread", policyAuthenticated)
	reg("GET /api/v1/channels/{id}/members/{participant_id}/history", policyAuthenticated)
	reg("GET /api/v1/channels/{id}/config", policyAuthenticated)

	// Operator mutations. (Everything unregistered is operator too —
	// these lines are the explicit assignment, not the safety net.)
	reg("POST /api/v1/workflows/run", policyOperator)
	reg("DELETE /api/v1/workflows/{id}", policyOperator)
	reg("POST /api/v1/agents/{id}/unquarantine", policyOperator) // §H
	reg("POST /api/v1/sessions", policyOperator)
	reg("POST /api/v1/sessions/{id}/archive", policyOperator)
	reg("POST /api/v1/channels", policyOperator)
	reg("DELETE /api/v1/channels/{id}", policyOperator)
	reg("POST /api/v1/channels/{id}/members", policyOperator)
	reg("PATCH /api/v1/channels/{id}/members/{participant_id}", policyOperator)
	reg("DELETE /api/v1/channels/{id}/members/{participant_id}", policyOperator)
	reg("PATCH /api/v1/channels/{id}/config", policyOperator)

	return m
}

// policyEntryFor resolves a request's row of the table. Fail closed:
// anything the table does not name — unregistered path, method mismatch,
// ServeMux's internal redirect handlers — is operator, and admits no
// agent.
func policyEntryFor(r *http.Request) policyHandler {
	h, _ := policyMux.Handler(r)
	if ph, ok := h.(policyHandler); ok {
		return ph
	}
	return policyHandler{policy: policyOperator, agents: admitNoAgent}
}

// policyForRequest resolves the §E account policy for a request.
func policyForRequest(r *http.Request) routePolicy {
	return policyEntryFor(r).policy
}

// authEnforced reports whether the §E/§F Phase 2 behaviour is live —
// the auth subsystem wired AND auth.mode: enabled. Handlers branch on
// this for the §F claim (chat), the §H env-token supersession
// (unquarantine), and the /ui/context identity.
func (s *Server) authEnforced() bool {
	return s.auth != nil && s.auth.cfg.Mode == AuthModeEnabled
}
