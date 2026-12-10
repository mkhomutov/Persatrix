// How agents prove who they are (RFC 0009 Phase 4): the agent token issuer,
// the fleet enrollment secret and the unquarantine secret, handed to the
// REST server together. Kept out of main.go, which is at its size cap. The
// blank line below keeps this out of the package comment, which is in
// main.go.

package main

import (
	"os"
	"strings"

	"go.uber.org/zap"

	"github.com/mkhomutov/persatrix/internal/security"
	"github.com/mkhomutov/persatrix/internal/server"
)

// enrollmentSecretEnvVar names the fleet enrollment secret: the shared
// secret agents show when they register (RFC 0009 open question 9). It is
// set the way SECURITY_UNQUARANTINE_TOKEN is.
const enrollmentSecretEnvVar = "SECURITY_ENROLLMENT_SECRET"

// agentIdentityOptions returns the REST server's options for agent
// identity: enrollment, which registers agents with the tokens registration
// answers with, always; the unquarantine and enrollment secrets when each
// is set.
func agentIdentityOptions(logger *zap.Logger, auditor security.AuditLogger,
	enrollment *security.AgentEnrollment,
) []server.ServerOption {
	opts := []server.ServerOption{server.WithAgentEnrollment(enrollment)}
	// PR #244 H-02 — when unset, unquarantineToken writes a startup WARN and
	// an `unquarantine.endpoint.open` audit event (M-05); nil auditor safe.
	if tok := unquarantineToken(logger, auditor); tok != "" {
		opts = append(opts, server.WithUnquarantineToken(tok))
	}
	if secret := enrollmentSecret(logger); secret != "" {
		opts = append(opts, server.WithEnrollmentSecret(secret))
	}
	return opts
}

// minEnrollmentSecretLen is the length below which a set secret is warned
// about at startup. Guesses are limited per address only, so the secret's
// own length is what holds against a caller with many addresses.
const minEnrollmentSecretLen = 32

// readEnrollmentSecret is the secret as the environment gives it, trimmed.
// Both enrollmentSecret and the auth posture's warning (auth.go) read it
// here, so they cannot disagree about whether one is set.
func readEnrollmentSecret() string {
	return strings.TrimSpace(os.Getenv(enrollmentSecretEnvVar))
}

// enrollmentSecret reads the fleet enrollment secret from the environment,
// "" when it is unset, and logs which, never the secret. Under auth.mode:
// disabled a registration that shows none is admitted, set or not. Under
// enabled a registration shows it or comes from an operator, so unset, no
// agent registers itself, and warnAuthPosture (auth.go) says so.
// Surrounding whitespace is trimmed, as an HTTP header's is on arrival, so a
// value ending in a line break, as a mounted secret file's often does, still
// matches what the agents send.
func enrollmentSecret(logger *zap.Logger) string {
	secret := readEnrollmentSecret()
	if secret == "" {
		logger.Info("agent enrollment secret not set",
			zap.String("source", enrollmentSecretEnvVar),
			zap.String("posture", "under auth.mode: disabled registration admits any caller; under enabled only an operator registers an agent"))
		return ""
	}
	if len(secret) < minEnrollmentSecretLen {
		logger.Warn("agent enrollment secret is short: under auth.mode: enabled whoever guesses it registers under any agent's ID; use a long random value, such as the output of `openssl rand -hex 32`",
			zap.String("source", enrollmentSecretEnvVar),
			zap.Int("length", len(secret)),
			zap.Int("recommended_minimum", minEnrollmentSecretLen))
	}
	logger.Info("agent enrollment secret set",
		zap.String("source", enrollmentSecretEnvVar),
		zap.String("posture", "registration refuses a wrong secret; one that shows none is admitted under auth.mode: disabled and refused under enabled"))
	return secret
}
