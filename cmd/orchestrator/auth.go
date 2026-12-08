package main

import (
	"flag"
	"fmt"
	"net"
	"os"
	"path/filepath"
	"strings"

	"go.uber.org/zap"

	"github.com/mkhomutov/persatrix/internal/accounts"
	"github.com/mkhomutov/persatrix/internal/server"
)

// accountsDB locates the RFC 0039 accounts & sessions store — the
// second orchestrator-owned SQLite database, beside channels.db.
// Defined here next to initAuth to keep the auth wiring co-located,
// mirroring channels.go / ui.go.
var accountsDB = flag.String("accounts-db", "data/accounts.db",
	"SQLite path for RFC 0039 accounts & sessions")

// extraAllowedHostsFlag names the flag in the messages about it.
const extraAllowedHostsFlag = "--http-extra-allowed-hosts"

// httpExtraAllowedHosts adds names to `auth.allowed_hosts` of
// config/security.yaml for this process only (ISSUE-0212). The compose file
// passes "orchestrator", the name its agents call the orchestrator by: the
// name belongs to the compose network, not to the config folder, which a run
// outside compose reads too.
var httpExtraAllowedHosts = flag.String("http-extra-allowed-hosts", "",
	"Comma-separated host names a request's Host header may carry, on top of auth.allowed_hosts in config/security.yaml")

// expectedHosts is the list of names the REST API answers to: the configured
// ones, then the flag's, each once. The configured names were checked when
// the config loaded, so a fault found here is in the flag's value.
func expectedHosts(configured []string, extra string) ([]string, error) {
	names := append([]string{}, configured...)
	for _, name := range strings.Split(extra, ",") {
		if name = strings.TrimSpace(name); name != "" {
			names = append(names, name)
		}
	}
	hosts, err := server.NormalizeAllowedHosts(names)
	if err != nil {
		return nil, fmt.Errorf("%s: %w", extraAllowedHostsFlag, err)
	}
	return hosts, nil
}

// initAuth wires the RFC 0039 auth subsystem (PR 3 — Phase 1, inert):
// loads the config/security.yaml `auth:` block, opens the accounts
// store, and builds the password authenticator at the configured
// Argon2id cost.
//
// Failure posture is asymmetric on purpose:
//   - A MISSING security.yaml is the zero-config default (auth
//     disabled, nothing enforced).
//   - A PRESENT-but-malformed file, or an unopenable store, is
//     returned as an error and main Fatals — an operator who authored
//     `mode: enabled` with a typo must not silently boot an
//     unauthenticated deployment (the channels.yaml loud-fail posture,
//     opposite of ui.yaml's soft-degrade).
//
// The store opens under BOTH auth modes: the login/logout/whoami
// endpoints function under `disabled` too (Phase 1 ships the complete
// mechanism inert — new routes only, no existing behaviour changes).
//
// It also switches on the two checks of where a request came from
// (ISSUE-0212), in both auth modes, with the names of `auth.allowed_hosts`
// and of extraHosts, the value of --http-extra-allowed-hosts.
func initAuth(cfgDir, accountsPath, httpBind, extraHosts string, logger *zap.Logger) ([]server.ServerOption, func(), error) {
	authCfg, err := server.LoadSecurityConfig(filepath.Join(cfgDir, "security.yaml"))
	if err != nil {
		return nil, nil, err
	}
	hosts, err := expectedHosts(authCfg.AllowedHosts, extraHosts)
	if err != nil {
		return nil, nil, err
	}
	// channels.db's data/ dir may not exist on a fresh checkout when the
	// operator pointed --accounts-db elsewhere; creating the parent is
	// cheaper than a new startup failure mode.
	if dir := filepath.Dir(accountsPath); dir != "." && dir != "" {
		if err := os.MkdirAll(dir, 0o755); err != nil {
			return nil, nil, err
		}
	}
	store, err := accounts.Open(accountsPath)
	if err != nil {
		return nil, nil, err
	}
	warnAuthPosture(logger, authCfg, httpBind, strings.TrimSpace(os.Getenv(enrollmentSecretEnvVar)) != "")
	if logger != nil {
		logger.Info("auth: the REST API and the web console answer to these host names only, and a request under any other is refused "+
			"(auth.allowed_hosts in config/security.yaml, plus "+extraAllowedHostsFlag+")",
			zap.Strings("allowed_hosts", hosts),
		)
	}

	authenticator := accounts.NewPasswordAuthenticator(store, authCfg.Argon)
	opts := []server.ServerOption{
		server.WithAuth(store, authenticator, authCfg),
		server.WithAllowedHosts(hosts),
	}
	return opts, func() { _ = store.Close() }, nil
}

// warnAuthPosture emits the RFC 0039 §H / amendment §B3 startup WARNs —
// the RFC 0009/0011 trust-boundary pattern: the posture must be
// impossible to miss in an operator's first log scrape.
//
// Under enabled the routes agents call take an agent token, which only a
// registration issues, and a registration takes the fleet enrollment
// secret (RFC 0009 Phases 3–4 plan PR 9). So with the secret unset no
// agent can register: right for a deployment that runs none, and a fleet
// that stays silent otherwise, which the last WARN names the setting for.
func warnAuthPosture(logger *zap.Logger, cfg *server.AuthConfig, httpBind string, enrollmentSecretSet bool) {
	if logger == nil {
		return
	}
	loopback := bindIsLoopback(httpBind)
	if cfg.Mode == server.AuthModeDisabled && !loopback {
		logger.Warn("auth: mode is DISABLED on a non-loopback bind — the REST surface is unauthenticated beyond localhost; set auth.mode: enabled in config/security.yaml (RFC 0039 §H)",
			zap.String("http_bind", httpBind),
		)
	}
	if cfg.Mode == server.AuthModeEnabled && !loopback && len(cfg.TrustedProxies) == 0 {
		logger.Warn("auth: enabled on a non-loopback bind with no auth.trusted_proxies — behind a reverse proxy the per-source login limiter degrades to a global one (amendment §B3); configure trusted_proxies for the proxy's address",
			zap.String("http_bind", httpBind),
		)
	}
	if cfg.Mode == server.AuthModeEnabled && !enrollmentSecretSet {
		logger.Warn("auth: enabled with no fleet enrollment secret — every agent's registration is refused, so no agent gets a token and none can call the orchestrator; set "+enrollmentSecretEnvVar+" on the orchestrator and on every agent. A deployment that runs no agents needs none",
			zap.String("setting", enrollmentSecretEnvVar),
		)
	}
}

// bindIsLoopback reports whether a bind address string names a loopback
// interface. An unparsable value is treated as non-loopback so the WARN
// fires on the side of caution.
func bindIsLoopback(bind string) bool {
	host := bind
	if h, _, err := net.SplitHostPort(bind); err == nil {
		host = h
	}
	if host == "localhost" {
		return true
	}
	ip := net.ParseIP(host)
	return ip != nil && ip.IsLoopback()
}
