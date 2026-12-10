package server

// RFC 0009 Phases 3–4 plan PR 9 (design point G-6): under `auth.mode: enabled`
// the routes agents call stop being public. Each admits an agent token, or
// the token of the agent its path names, beside the account role it would
// need with no agent in the picture; registration takes the fleet enrollment
// secret. Under `disabled` nothing changes. ISSUE-0117 and ISSUE-0140 are
// closed by this file's first two tests.

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/mkhomutov/persatrix/internal/security"
)

// agentRouteCase is one row of G-6's table: a route, and whether each caller
// is admitted past the gate. `self` is agent-alice, whom every path below
// names; `other` is agent-bot.
type agentRouteCase struct {
	method, path          string
	self, other, user, op bool
}

// The routes G-6 lists, but registration, which shows a secret and has
// tests of its own below.
var agentRouteCases = []agentRouteCase{
	{http.MethodDelete, "/api/v1/agents/agent-alice", true, false, false, true},
	{http.MethodPost, "/api/v1/channels/group:planning/convene", true, true, false, true},
	{http.MethodGet, "/api/v1/channels", true, true, true, true},
	{http.MethodGet, "/api/v1/channels/group:planning", true, true, true, true},
	{http.MethodGet, "/api/v1/channels/group:planning/messages", true, true, true, true},
	{http.MethodPost, "/api/v1/channels/group:planning/messages", true, true, true, true},
	{http.MethodGet, "/api/v1/agents", true, true, true, true},
	{http.MethodPost, "/api/v1/personas/agent-alice/recall", true, false, false, true},
}

// gateRefused reports whether the auth gate refused rec, not the route's own
// handler: no handler here answers 401, and the gate's 403 always writes an
// authz.denied line, of which `before` were written already.
func gateRefused(th tokenHarness, rec *httptest.ResponseRecorder, before int) bool {
	switch rec.Code {
	case http.StatusUnauthorized:
		return true
	case http.StatusForbidden:
		// The publish handler's own refusal writes the same event, with no
		// `required`: only the gate names what the route needs.
		lines := auditsOf(th.auditor, security.AuditAuthzDenied)
		return len(lines) > before && lines[len(lines)-1].Detail["required"] != nil
	}
	return false
}

// call sends one row's request with headers. A POST carries an empty JSON
// object, which every handler here gets as far as reading.
func (th tokenHarness) call(c agentRouteCase, headers map[string]string) (*httptest.ResponseRecorder, bool) {
	var body []byte
	if c.method == http.MethodPost {
		body = []byte(`{}`)
	}
	before := len(auditsOf(th.auditor, security.AuditAuthzDenied))
	rec := doRequestWithHeaders(th.h, c.method, c.path, body, headers)
	return rec, gateRefused(th, rec, before)
}

func bearer(token string) map[string]string {
	return map[string]string{"Authorization": "Bearer " + token}
}

// ISSUE-0117's regression test: with no credential, nothing an agent calls
// answers under `enabled`, so a deployment that runs no agents has no open
// agent ingress.
func TestAgentRoutes_NoCredentialIsRefusedUnderEnabled(t *testing.T) {
	th := newTokenHarness(t, AuthModeEnabled)
	th.register(t, "agent-alice")
	for _, c := range agentRouteCases {
		rec, refused := th.call(c, nil)
		assert.Equal(t, http.StatusUnauthorized, rec.Code, "%s %s: %s", c.method, c.path, rec.Body.String())
		assert.True(t, refused, "%s %s", c.method, c.path)
		// An ID with no token behind it is no credential.
		rec, _ = th.call(c, asAgent("agent-alice", ""))
		assert.Equal(t, http.StatusUnauthorized, rec.Code, "%s %s with a bare X-Agent-ID", c.method, c.path)
	}
	// The registration that names no secret is refused too.
	rec := doRequest(th.h, http.MethodPost, "/api/v1/agents/register", registerBody("agent-carol", "localhost:50053"))
	assert.Equal(t, http.StatusUnauthorized, rec.Code, rec.Body.String())
	_, err := th.registry.Get(t.Context(), "agent-alice")
	assert.NoError(t, err, "the refused deregistration removed nothing")
}

// G-6's table, a caller at a time. ISSUE-0140's regression test is its
// `GET /api/v1/agents` and recall rows: an agent's token fetches the roster,
// and a persona recalls its own memory and not another's.
func TestAgentRoutes_AdmitTheCallersTheTableNames(t *testing.T) {
	for _, c := range agentRouteCases {
		t.Run(c.method+" "+c.path, func(t *testing.T) {
			// A harness a row: the deregistration row removes its agent.
			th := newTokenHarness(t, AuthModeEnabled)
			self := th.register(t, "agent-alice")
			other := th.register(t, "agent-bot")
			for _, caller := range []struct {
				name    string
				headers map[string]string
				admit   bool
			}{
				// The agents go first: an admitted DELETE by `self` would
				// revoke its token for the rest.
				{"another agent", asAgent("agent-bot", other), c.other},
				{"a signed-in user", bearer(bearerFor(t, th.h, "bob")), c.user},
				{"the agent the path names", asAgent("agent-alice", self), c.self},
			} {
				rec, refused := th.call(c, caller.headers)
				assert.Equal(t, !caller.admit, refused, "%s: %d %s", caller.name, rec.Code, rec.Body.String())
				if !caller.admit {
					assert.Equal(t, http.StatusForbidden, rec.Code, caller.name)
				}
			}
		})
		t.Run(c.method+" "+c.path+" as an operator", func(t *testing.T) {
			th := newTokenHarness(t, AuthModeEnabled)
			th.register(t, "agent-alice")
			rec, refused := th.call(c, bearer(bearerFor(t, th.h, "alice")))
			assert.Equal(t, !c.op, refused, "%d %s", rec.Code, rec.Body.String())
		})
	}
}

func TestAgentRoutes_ARouteForNoAgentRefusesAnAgentToken(t *testing.T) {
	th := newTokenHarness(t, AuthModeEnabled)
	token := th.register(t, "agent-alice")
	for _, c := range []agentRouteCase{
		{method: http.MethodGet, path: "/api/v1/workflows"},
		{method: http.MethodGet, path: "/api/v1/agents/agent-alice"},
		{method: http.MethodPost, path: "/api/v1/agents/agent-alice/unquarantine"},
		{method: http.MethodPost, path: "/api/v1/brand-new-route"},
	} {
		rec, refused := th.call(c, asAgent("agent-alice", token))
		assert.Equal(t, http.StatusForbidden, rec.Code, "%s %s: %s", c.method, c.path, rec.Body.String())
		assert.True(t, refused, "%s %s", c.method, c.path)
	}
}

func TestAgentRoutes_AnotherAgentsDeregistrationIsRefusedAndAudited(t *testing.T) {
	// PR 8 review F-1: nobody but the agent itself, or an operator, stops it.
	th := newTokenHarness(t, AuthModeEnabled)
	th.register(t, "agent-alice")
	bot := th.register(t, "agent-bot")

	rec := doRequestWithHeaders(th.h, http.MethodDelete, "/api/v1/agents/agent-alice", nil, asAgent("agent-bot", bot))
	require.Equal(t, http.StatusForbidden, rec.Code, rec.Body.String())
	_, err := th.registry.Get(t.Context(), "agent-alice")
	require.NoError(t, err, "agent-alice is still registered")
	assert.Empty(t, auditsOf(th.auditor, security.AuditAgentDeregistered))

	denied := auditsOf(th.auditor, security.AuditAuthzDenied)
	require.Len(t, denied, 1)
	assert.Equal(t, "agent-bot", denied[0].AgentID)
	assert.Equal(t, "/api/v1/agents/agent-alice", denied[0].Resource)
	assert.Equal(t, "agent_not_admitted", denied[0].Detail["reason"])
}

func TestAgentRoutes_AnAgentDeregistersItselfAndTheLineSaysSo(t *testing.T) {
	th := newTokenHarness(t, AuthModeEnabled)
	token := th.register(t, "agent-alice")

	rec := doRequestWithHeaders(th.h, http.MethodDelete, "/api/v1/agents/agent-alice", nil, asAgent("agent-alice", token))
	require.Equal(t, http.StatusNoContent, rec.Code, rec.Body.String())
	lines := auditsOf(th.auditor, security.AuditAgentDeregistered)
	require.Len(t, lines, 1)
	assert.Equal(t, "agent", lines[0].Detail["by"])

	th.register(t, "agent-alice")
	rec = doRequestWithHeaders(th.h, http.MethodDelete, "/api/v1/agents/agent-alice", nil,
		bearer(bearerFor(t, th.h, "alice")))
	require.Equal(t, http.StatusNoContent, rec.Code, rec.Body.String())
	lines = auditsOf(th.auditor, security.AuditAgentDeregistered)
	require.Len(t, lines, 2)
	assert.Equal(t, "operator", lines[1].Detail["by"])
	assert.Equal(t, "alice", lines[1].Detail["username"])
}

func TestAgentRoutes_ThePathsAgentIsReadAsTheRouterReadsIt(t *testing.T) {
	// A token for agent `a` must not pass for a path whose {id} the router
	// reads as `a/b`, or for a path the router would redirect.
	at := func(method, target, agentID string) bool {
		return policyEntryFor(httptest.NewRequest(method, target, nil)).admitsAgent(
			httptest.NewRequest(method, target, nil), agentID)
	}
	assert.True(t, at(http.MethodDelete, "/api/v1/agents/a", "a"))
	assert.False(t, at(http.MethodDelete, "/api/v1/agents/a", "b"))
	assert.False(t, at(http.MethodDelete, "/api/v1/agents/a%2Fb", "a"))
	assert.False(t, at(http.MethodDelete, "/api/v1/agents/a/", "a"))
	assert.False(t, at(http.MethodDelete, "/api/v1/agents//a", "a"))
	assert.False(t, at(http.MethodDelete, "/api/v1/agents/a/../a", "a"))
	assert.True(t, at(http.MethodPost, "/api/v1/personas/a/recall", "a"))
	assert.False(t, at(http.MethodPost, "/api/v1/personas/a%2Frecall/recall", "a"))
	assert.False(t, at(http.MethodGet, "/api/v1/agents/a", "a"), "a route for no agent")
	assert.True(t, at(http.MethodGet, "/api/v1/channels", "anything"))
	assert.False(t, at(http.MethodGet, "/api/v1/channels", ""), "no agent proven")
	assert.False(t, at(http.MethodPost, "/api/v1/agents/register", "a"), "registration shows a secret, not a token")
}

func TestAgentRoutes_DisabledModeGatesNothing(t *testing.T) {
	th := newTokenHarness(t, AuthModeDisabled)
	th.register(t, "agent-alice")
	for _, c := range agentRouteCases {
		rec, refused := th.call(c, nil)
		assert.False(t, refused, "%s %s: %d %s", c.method, c.path, rec.Code, rec.Body.String())
	}
}

// Registration under `enabled`: the fleet enrollment secret, or an operator.

func registerWith(th tokenHarness, id string, headers map[string]string) *httptest.ResponseRecorder {
	return doRequestWithHeaders(th.h, http.MethodPost, "/api/v1/agents/register",
		registerBody(id, "localhost:50051"), headers)
}

func TestRegisterAgent_UnderEnabledNeedsTheEnrollmentSecret(t *testing.T) {
	th := newTokenHarness(t, AuthModeEnabled)
	user := bearerFor(t, th.h, "bob")
	for _, tc := range []struct {
		name    string
		headers map[string]string
		reason  string
	}{
		{"no secret", nil, "enrollment_secret_absent"},
		{"a wrong secret", map[string]string{EnrollmentSecretHeader: "not-the-secret"}, "enrollment_secret"},
		{"a signed-in user with no secret", bearer(user), "enrollment_secret_absent"},
		{"an agent ID alone", asAgent("code-writer", ""), "enrollment_secret_absent"},
	} {
		before := len(auditsOf(th.auditor, security.AuditAgentTokenInvalid))
		rec := registerWith(th, "code-writer", tc.headers)
		require.Equal(t, http.StatusUnauthorized, rec.Code, "%s: %s", tc.name, rec.Body.String())
		assert.Equal(t, "UNAUTHORIZED", errorCode(t, rec), tc.name)
		lines := auditsOf(th.auditor, security.AuditAgentTokenInvalid)
		require.Len(t, lines, before+1, tc.name)
		assert.Equal(t, tc.reason, lines[before].Detail["reason"], tc.name)
		assert.NotContains(t, rec.Body.String(), testEnrollmentSecret)
	}
	_, err := th.registry.Get(t.Context(), "code-writer")
	assert.Error(t, err, "nothing registered")
	assert.Empty(t, auditsOf(th.auditor, security.AuditAgentTokenIssued))

	rec := registerWith(th, "code-writer", map[string]string{EnrollmentSecretHeader: testEnrollmentSecret})
	require.Equal(t, http.StatusCreated, rec.Code, rec.Body.String())
	// A user who shows the secret holds what an agent holds.
	rec = registerWith(th, "code-reader", map[string]string{
		"Authorization": "Bearer " + user, EnrollmentSecretHeader: testEnrollmentSecret,
	})
	require.Equal(t, http.StatusCreated, rec.Code, rec.Body.String())
}

func TestRegisterAgent_UnderEnabledWithNoSecretSetRefusesEveryEnrollment(t *testing.T) {
	th := newTokenHarness(t, AuthModeEnabled, WithEnrollmentSecret(""))
	for _, headers := range []map[string]string{
		nil,
		{EnrollmentSecretHeader: ""},
		{EnrollmentSecretHeader: "anything"},
	} {
		rec := registerWith(th, "code-writer", headers)
		require.Equal(t, http.StatusUnauthorized, rec.Code, rec.Body.String())
	}
	lines := auditsOf(th.auditor, security.AuditAgentTokenInvalid)
	require.Len(t, lines, 3)
	for _, line := range lines {
		assert.Equal(t, "enrollment_secret_unset", line.Detail["reason"])
	}
}

func TestRegisterAgent_AnOperatorRegistersWithoutTheSecret(t *testing.T) {
	for _, secret := range []string{testEnrollmentSecret, ""} {
		th := newTokenHarness(t, AuthModeEnabled, WithEnrollmentSecret(secret))
		rec := registerWith(th, "code-writer", bearer(bearerFor(t, th.h, "alice")))
		require.Equal(t, http.StatusCreated, rec.Code, rec.Body.String())
		issued := auditsOf(th.auditor, security.AuditAgentTokenIssued)
		require.Len(t, issued, 1)
		assert.Equal(t, "alice", issued[0].Detail["operator"])
	}
}

func TestRegisterAgent_RefusesAnIDAnAccountsParticipantHolds(t *testing.T) {
	// PR 8 review F-6: a token for that ID would publish as the person.
	secret := map[string]string{EnrollmentSecretHeader: testEnrollmentSecret}
	th := newTokenHarness(t, AuthModeEnabled)
	rec := registerWith(th, "bob-participant", secret)
	require.Equal(t, http.StatusConflict, rec.Code, rec.Body.String())
	_, err := th.registry.Get(t.Context(), "bob-participant")
	assert.Error(t, err, "nothing registered")
	assert.Empty(t, auditsOf(th.auditor, security.AuditAgentTokenIssued))

	// Without the secret the refusal is the secret's, so the route tells
	// nobody else which IDs accounts hold.
	rec = registerWith(th, "bob-participant", nil)
	assert.Equal(t, http.StatusUnauthorized, rec.Code, rec.Body.String())
	// An operator is refused the ID as well.
	rec = registerWith(th, "bob-participant", bearer(bearerFor(t, th.h, "alice")))
	assert.Equal(t, http.StatusConflict, rec.Code, rec.Body.String())

	// Under disabled no publish is bound to its caller, and nothing changes.
	off := newTokenHarness(t, AuthModeDisabled)
	rec = registerWith(off, "bob-participant", nil)
	assert.Equal(t, http.StatusCreated, rec.Code, rec.Body.String())
}

// Review F-1: the gate runs before the rate limiter, so nothing else counts
// an agent's refused calls, and each writes an audit line flushed at once.
func TestAgentRoutes_AnAgentsRefusalsAreLimited(t *testing.T) {
	th := newTokenHarness(t, AuthModeEnabled)
	alice := asAgent("agent-alice", th.register(t, "agent-alice"))
	bot := asAgent("agent-bot", th.register(t, "agent-bot"))
	codes := map[int]int{}
	for i := 0; i < agentRefusalsCalls+30; i++ {
		rec := doRequestWithHeaders(th.h, http.MethodGet, "/api/v1/workflows", nil, alice)
		codes[rec.Code]++
		if rec.Code == http.StatusTooManyRequests {
			assert.NotEmpty(t, rec.Header().Get("Retry-After"))
		}
	}
	assert.Equal(t, map[int]int{http.StatusForbidden: agentRefusalsCalls, http.StatusTooManyRequests: 30}, codes)
	assert.Len(t, auditsOf(th.auditor, security.AuditAuthzDenied), agentRefusalsCalls,
		"a refusal past the limit writes no line")

	// Another agent's refusals are counted apart, and what the first agent
	// is admitted to still answers.
	rec := doRequestWithHeaders(th.h, http.MethodGet, "/api/v1/workflows", nil, bot)
	assert.Equal(t, http.StatusForbidden, rec.Code)
	rec = doRequestWithHeaders(th.h, http.MethodGet, "/api/v1/channels", nil, alice)
	assert.Equal(t, http.StatusOK, rec.Code, rec.Body.String())
}

// Review F-2 and F-3: the caller picks the path and the method, and the line
// is flushed at once, for an agent and for an account alike.
func TestAuthzDenied_BoundsThePathAndMethod(t *testing.T) {
	th := newTokenHarness(t, AuthModeEnabled)
	path := "/api/v1/workflows/" + strings.Repeat("a", 64*1024)
	method := strings.Repeat("M", 64*1024)
	for name, headers := range map[string]map[string]string{
		"an agent":         asAgent("agent-alice", th.register(t, "agent-alice")),
		"a signed-in user": bearer(bearerFor(t, th.h, "bob")),
	} {
		before := len(auditsOf(th.auditor, security.AuditAuthzDenied))
		rec := doRequestWithHeaders(th.h, method, path, nil, headers)
		require.Equal(t, http.StatusForbidden, rec.Code, name)
		lines := auditsOf(th.auditor, security.AuditAuthzDenied)
		require.Len(t, lines, before+1, name)
		line := lines[before]
		assert.LessOrEqual(t, len(line.Resource), auditFieldMax+len("…"), name)
		assert.True(t, strings.HasPrefix(path, strings.TrimSuffix(line.Resource, "…")), name)
		assert.LessOrEqual(t, len(line.Detail["method"].(string)), auditFieldMax+len("…"), name)
	}
}

// Review F-9: a wrong secret and a missing one read apart, in both modes.
func TestRegisterAgent_RefusalSaysWrongOrMissing(t *testing.T) {
	message := func(rec *httptest.ResponseRecorder) string {
		var body errorResponse
		require.NoError(t, json.Unmarshal(rec.Body.Bytes(), &body), rec.Body.String())
		return body.Error
	}
	wrong := map[string]string{EnrollmentSecretHeader: "not-the-secret"}
	for _, mode := range []string{AuthModeDisabled, AuthModeEnabled} {
		th := newTokenHarness(t, mode)
		assert.Equal(t, "invalid enrollment secret", message(registerWith(th, "code-writer", wrong)), mode)
	}
	th := newTokenHarness(t, AuthModeEnabled)
	assert.Equal(t, "enrollment secret required", message(registerWith(th, "code-writer", nil)))
}
