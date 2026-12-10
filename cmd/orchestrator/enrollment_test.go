package main

import (
	"fmt"
	"strings"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"go.uber.org/zap"
	"go.uber.org/zap/zaptest/observer"

	"github.com/mkhomutov/persatrix/internal/registry"
	"github.com/mkhomutov/persatrix/internal/security"
)

// RFC 0009 Phases 3–4 plan PR 6: the fleet enrollment secret is read from
// SECURITY_ENROLLMENT_SECRET at startup, and the log says whether it is set
// without ever printing it.

func TestEnrollmentSecret_SetIsReturnedAndNeverLogged(t *testing.T) {
	t.Setenv(enrollmentSecretEnvVar, "fleet-s3cret")
	core, recorded := observer.New(zap.DebugLevel)

	assert.Equal(t, "fleet-s3cret", enrollmentSecret(zap.New(core)))
	entries := recorded.FilterMessage("agent enrollment secret set").All()
	require.Len(t, entries, 1)
	assert.Equal(t, zap.InfoLevel, entries[0].Level)
	assert.Contains(t, entries[0].ContextMap()["posture"], "refused under enabled",
		"the log says where a registration that shows no secret is refused")
	assert.NotContains(t, fmt.Sprint(recorded.All()), "fleet-s3cret",
		"the secret appears in no log line")
}

// From PR 6's review: an HTTP header arrives with its surrounding spaces
// and line breaks stripped, so the secret is read the same way, or a value
// ending in a line break could never match.
func TestEnrollmentSecret_SurroundingWhitespaceIsTrimmed(t *testing.T) {
	t.Setenv(enrollmentSecretEnvVar, " fleet-s3cret\n")
	assert.Equal(t, "fleet-s3cret", enrollmentSecret(zap.NewNop()))

	t.Setenv(enrollmentSecretEnvVar, " \n")
	assert.Equal(t, "", enrollmentSecret(zap.NewNop()), "only whitespace is no secret")
}

func TestEnrollmentSecret_UnsetSaysRegistrationTakesAnyCaller(t *testing.T) {
	t.Setenv(enrollmentSecretEnvVar, "")
	core, recorded := observer.New(zap.DebugLevel)

	assert.Equal(t, "", enrollmentSecret(zap.New(core)))
	entries := recorded.FilterMessage("agent enrollment secret not set").All()
	require.Len(t, entries, 1)
	assert.Equal(t, enrollmentSecretEnvVar, entries[0].ContextMap()["source"])
}

func TestAgentIdentityOptions_OnePerSettingThatIsSet(t *testing.T) {
	enrollment := security.NewAgentEnrollment(registry.NewInMemoryRegistry(zap.NewNop()),
		security.NewAgentTokenIssuer())

	t.Setenv("SECURITY_UNQUARANTINE_TOKEN", "")
	t.Setenv(enrollmentSecretEnvVar, "")
	assert.Len(t, agentIdentityOptions(zap.NewNop(), nil, enrollment), 1,
		"the enrollment is always wired")

	t.Setenv("SECURITY_UNQUARANTINE_TOKEN", "op-s3cret")
	t.Setenv(enrollmentSecretEnvVar, "fleet-s3cret")
	assert.Len(t, agentIdentityOptions(zap.NewNop(), nil, enrollment), 3)
}

// PR 9 review F-7: under auth.mode: enabled the secret is all that stands
// between a caller and any agent's ID, so a short one is called out.
func TestEnrollmentSecret_AShortOneIsWarnedAboutAndNeverLogged(t *testing.T) {
	warns := func(secret string) []observer.LoggedEntry {
		t.Setenv(enrollmentSecretEnvVar, secret)
		core, recorded := observer.New(zap.WarnLevel)
		assert.Equal(t, secret, enrollmentSecret(zap.New(core)))
		assert.NotContains(t, fmt.Sprint(recorded.All()), secret)
		return recorded.All()
	}
	short := warns(strings.Repeat("s", minEnrollmentSecretLen-1))
	require.Len(t, short, 1)
	assert.Contains(t, short[0].Message, "short")
	assert.Empty(t, warns(strings.Repeat("s", minEnrollmentSecretLen)))
}
