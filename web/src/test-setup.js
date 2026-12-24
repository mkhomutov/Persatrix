// Vitest setup for every test file (vite.config.js `test.setupFiles`). The
// console keeps per-browser preferences in localStorage (lib/prefs.js), and a
// test file's tests share one jsdom — so start each test from a clean browser,
// or one test's remembered channel or folded rail leaks into the next.
import { beforeEach } from "vitest";

// A wide window for every test: jsdom answers media queries as a 1024 px screen,
// where the panels fold away. A test of a narrow layout stubs its own.
globalThis.matchMedia = (query) => ({ matches: query.includes("min-width") });

beforeEach(() => {
  localStorage.clear();
});
