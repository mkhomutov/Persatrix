package server

import (
	"context"
	"net/http"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"go.uber.org/zap"

	"github.com/mkhomutov/persatrix/internal/security"
)

// ISSUE-0152 steps 1–2, end to end through Server.Handler(): an invented
// agent ID is quarantined. In either auth mode, that must not shut out the
// callers that send no agent ID — the CLI, scripts, and the agents' REST
// calls until they sent their own ID — and the operator must be able to
// release the ID without inventing one. The quarantine used to be tripped by
// flooding a REST route the agents use; since ISSUE-0187 a REST refusal is
// no violation, so only wallet calls can trip one, and these tests record
// the violations themselves.

// inventedAgentID is the shape the v0.3.0 release checks used to trip a
// quarantine with a curl loop.
const inventedAgentID = "probe-1778578135"

// productionShapedLimiter mirrors cmd/orchestrator's rate-limit violation
// rule (5 in 10 minutes) with a smaller per-ID budget, so the test needs
// fewer requests to trip it. The breaker's audit events go to auditor.
func productionShapedLimiter(t *testing.T, auditor security.AuditLogger) (*security.RateLimiter, *security.CircuitBreaker) {
	t.Helper()
	rl, err := security.NewRateLimiter(security.RateLimitConfig{
		CallsPerWindow: 30,
		WindowSeconds:  60,
		Enabled:        true,
		Logger:         zap.NewNop(),
	})
	require.NoError(t, err)
	cb, err := security.NewCircuitBreaker(security.CircuitBreakerConfig{
		Thresholds: map[security.ViolationType]security.ThresholdRule{
			security.ViolationRateLimit: {Count: 5, Window: 10 * time.Minute},
		},
		ExemptAgentIDs: []string{security.ConsoleAgentID},
		Logger:         zap.NewNop(),
		Auditor:        auditor,
	})
	require.NoError(t, err)
	return rl, cb
}

// quarantine records rate-limit violations against id until the breaker
// opens on it, as refused wallet calls would.
func quarantine(t *testing.T, cb *security.CircuitBreaker, id string) {
	t.Helper()
	for i := 0; i < 5; i++ {
		cb.RecordViolation(context.Background(), id, security.ViolationRateLimit)
	}
	require.True(t, cb.IsQuarantined(id), "precondition: %s must be quarantined", id)
}

// spendAnonymousBudget wires a limiter whose shared anonymous budget is one
// call, and spends it, so any later anonymous call that reaches the limiter
// gets 429. /healthz, the console and login sit outside the limiter
// (Server.Handler) so that a flood of anonymous calls cannot lock them out;
// the tests that call this assert they still answer.
func spendAnonymousBudget(t *testing.T, srv *Server, cb *security.CircuitBreaker) {
	t.Helper()
	rl, err := security.NewRateLimiter(security.RateLimitConfig{
		CallsPerWindow: 1,
		WindowSeconds:  60,
		Enabled:        true,
		Logger:         zap.NewNop(),
	})
	require.NoError(t, err)
	WithRateLimiter(rl, cb)(srv)
	h := srv.Handler()
	require.Equal(t, http.StatusOK, doRequest(h, http.MethodGet, "/api/v1/agents", nil).Code,
		"the one anonymous call is admitted")
	require.Equal(t, http.StatusTooManyRequests, doRequest(h, http.MethodGet, "/api/v1/agents", nil).Code,
		"precondition: the anonymous budget is spent")
}

// TestLoginSkipsTheAnonymousBudget pins the login half of the bypass
// (auth_handlers.go): with the anonymous budget spent, login still answers.
func TestLoginSkipsTheAnonymousBudget(t *testing.T) {
	srv, _ := newAuthServer(t, DefaultAuthConfig()) // `disabled`: login still works
	spendAnonymousBudget(t, srv, breakerWithThreshold(t))

	rec := postLogin(t, srv.Handler(), `{"username":"alice","password":"s3cret"}`, nil)
	assert.Equal(t, http.StatusOK, rec.Code, rec.Body.String())
}

func TestInventedIDQuarantineSparesCallersWithNoID(t *testing.T) {
	// The routes the agents call. Under `enabled` all but registration
	// answer a caller with no credential 401, before the limiter
	// (auth_policy.go), and registration refuses one that shows no secret.
	// Under `disabled` convene answers its own 403 (config_edit_enabled is
	// off here), so only the body check can catch a quarantine refusal on
	// it.
	agentRoutes := []struct{ method, path string }{
		{http.MethodPost, "/api/v1/agents/register"},
		{http.MethodDelete, "/api/v1/agents/some-agent"},
		{http.MethodGet, "/api/v1/channels"},
		{http.MethodGet, "/api/v1/channels/group:x"},
		{http.MethodGet, "/api/v1/channels/group:x/messages"},
		{http.MethodPost, "/api/v1/channels/group:x/messages"},
		{http.MethodPost, "/api/v1/channels/group:x/convene"},
		{http.MethodGet, "/api/v1/agents"},
		{http.MethodPost, "/api/v1/personas/ember-owl/recall"},
	}
	modes := []struct {
		name string
		mode string
		// releaseAs returns the bearer token the release call presents:
		// none under `disabled`, an operator session under `enabled`.
		releaseAs func(t *testing.T, h http.Handler) string
		// wantActor is who the release's audit event names: the
		// handler's fallback, or the verified participant.
		wantActor string
	}{
		{"disabled", AuthModeDisabled, func(*testing.T, http.Handler) string { return "" }, "operator"},
		{"enabled", AuthModeEnabled, func(t *testing.T, h http.Handler) string { return bearerFor(t, h, "alice") }, "alice-participant"},
	}
	for _, m := range modes {
		t.Run(m.name, func(t *testing.T) {
			cfg := DefaultAuthConfig()
			cfg.Mode = m.mode
			harness := newEnforcedServer(t, cfg)
			auditor := &recordingAuditor{}
			rl, cb := productionShapedLimiter(t, auditor)
			WithRateLimiter(rl, cb)(harness.srv)
			h := harness.srv.Handler()

			// What each route answers a caller with no ID before any
			// quarantine opens; a quarantine must change none of it.
			before := make([]int, len(agentRoutes))
			for i, rt := range agentRoutes {
				before[i] = request(h, rt.method, rt.path, "").Code
			}

			quarantine(t, cb, inventedAgentID)

			for i, rt := range agentRoutes {
				rec := request(h, rt.method, rt.path, "")
				assert.NotContains(t, rec.Body.String(), "QUARANTINE_ACTIVE",
					"%s %s: one invented ID's quarantine must not refuse callers with no ID", rt.method, rt.path)
				assert.Equal(t, before[i], rec.Code,
					"%s %s answers a caller with no ID as it did before the quarantine", rt.method, rt.path)
			}

			// The quarantine itself still holds for the ID it names. Under
			// `enabled` an ID with no token behind it is refused before
			// any quarantine is read.
			rec := doRequestWithHeaders(h, http.MethodGet, "/api/v1/channels", nil,
				map[string]string{security.AgentIDHeader: inventedAgentID})
			if m.mode == AuthModeEnabled {
				assert.Equal(t, http.StatusUnauthorized, rec.Code)
			} else {
				assert.Equal(t, http.StatusForbidden, rec.Code)
				assert.Contains(t, rec.Body.String(), `"QUARANTINED"`)
			}

			// Step 1: the operator releases it without inventing an ID.
			rec = request(h, http.MethodPost,
				"/api/v1/agents/"+inventedAgentID+"/unquarantine", m.releaseAs(t, h))
			assert.Equal(t, http.StatusNoContent, rec.Code, rec.Body.String())
			assert.False(t, cb.IsQuarantined(inventedAgentID))
			var actors []any
			for _, ev := range auditor.all() {
				if ev.EventType == security.AuditAgentUnquarantined {
					actors = append(actors, ev.Detail["actor"])
				}
			}
			assert.Equal(t, []any{m.wantActor}, actors)
		})
	}
}

// TestSignedInCallerHasItsOwnBudget: under `enabled`, a signed-in caller
// that sends no X-Agent-ID is counted under its session, not in the
// anonymous budget. Until RFC 0009's Phases 3–4 plan PR 9 an outsider
// could keep that budget spent for free on the routes open to callers with
// no account; now the gate refuses the outsider before the limiter. Either
// way the operator's release answers during such a flood, and a signed-in
// caller over its own budget is refused but never quarantined: a session
// is not a self-reported ID.
func TestSignedInCallerHasItsOwnBudget(t *testing.T) {
	harness := newEnforcedServer(t, nil) // `enabled`
	rl, err := security.NewRateLimiter(security.RateLimitConfig{
		CallsPerWindow: 2,
		WindowSeconds:  60,
		Enabled:        true,
		Logger:         zap.NewNop(),
	})
	require.NoError(t, err)
	_, cb := productionShapedLimiter(t, &recordingAuditor{})
	WithRateLimiter(rl, cb)(harness.srv)
	h := harness.srv.Handler()

	// An outsider's flood is refused for its missing credential, never
	// for a budget.
	for i := 0; i < 5; i++ {
		require.Equal(t, http.StatusUnauthorized, request(h, http.MethodGet, "/api/v1/channels", "").Code)
	}
	for i := 0; i < 5; i++ {
		cb.RecordViolation(context.Background(), inventedAgentID, security.ViolationRateLimit)
	}
	require.True(t, cb.IsQuarantined(inventedAgentID))

	op := bearerFor(t, h, "alice")
	rec := request(h, http.MethodPost, "/api/v1/agents/"+inventedAgentID+"/unquarantine", op)
	assert.Equal(t, http.StatusNoContent, rec.Code, rec.Body.String())

	for i := 0; i < 8; i++ {
		request(h, http.MethodGet, "/api/v1/channels", op)
	}
	assert.Equal(t, http.StatusTooManyRequests, request(h, http.MethodGet, "/api/v1/channels", op).Code,
		"over its own budget a signed-in caller is refused like anyone")
	assert.Empty(t, cb.QuarantinedAgents(), "and nothing is quarantined")
}
