# AI Operating Rules

## 1. Development Protocol
- **Top-down approach**: Rules, contracts, and flows come first; code files come last. Never grow code one ad-hoc API call at a time.
- **Approval First**: Before creating or editing ANY file, propose:
  1. `File path`
  2. `Its ONE job` (one sentence)
  3. `What it imports`
  Wait for explicit user approval before writing anything.
- **One file per turn**: Write/modify only one file per prompt. Do not touch other files without explicit instruction.
- **Job-strict creation**: Split on jobs, not on length. A file can hold several variables and helper functions as long as they all serve the SAME single job. If a file gets long, ask: is it doing two jobs? Split only if yes.
- **Size guideline**: ~50–100 lines is a warning light. If a file does its job in 35 lines, leave it at 35.
- **Local constants**: Keep constants next to the code that uses them. Avoid creating shared dumping-ground `constants.py` files.
- **Verification step**: After writing each file, run test suite (`pytest`), linter, and type checker, and fix any failures before finishing.

## 2. Pipeline Stages & Boundaries
Code strictly flows through 3 decoupled stages:
1. `scrape/`: Handles HTTP, cookies, keepalive, and fetches raw unparsed JSON/HTML.
2. `parse/`: The ONLY place where college ERP field names (e.g. `totalNoOFSession`, `stdAttPresentCount`) appear. Maps raw portal payloads into clean schema models.
3. `calc/`: Pure domain math (bunks, recovery, scenarios) using clean schema models. Zero network, zero portal field names, 100% unit-testable.

## 3. Single Source of Truth & Naming Fidelity
- **Naming Rule**: Before using or proposing any variable, check `docs/GLOSSARY.md` and `core/schemas/`. Never invent synonyms (e.g. no `present`, `total_classes`, `classes_attended`).
- Use ONLY facts from `docs/endpoints_core.md`. If a detail is missing, write `UNKNOWN` and ask. Never invent endpoints or parameters.
- The legacy project is in a different folder. Do NOT open it or copy its structure.

## 4. Storage Modes (Edges Only)
- **v1 full remember**: Server-side storage (Redis) for encrypted credentials and cached session/portal data.
- **v2 phone only (default)**: Client-side storage only (browser localStorage/IndexedDB), zero server persistence.
- **v3 always live**: Zero persistence anywhere; purely on-the-fly requests in RAM.
- **Schema versioning**: Every cached snapshot must carry a `schema_version`. If a mismatch is detected, discard immediately and fetch fresh.

## 5. Security & Privacy
- Never commit `.har` files, session cookies, or raw passwords.
- Never log request bodies, passwords, or authentication tokens.
- Test fixtures must use fake names and dummy roll numbers.
- Secrets must live strictly in environment variables.

## 6. Decided So Far
- Errors live only in `core/schemas/errors.py` (`BadCredentials`, `SessionExpired`, `PortalDown`, `ParseError`). No other error files.
- HTTP uses `httpx`.
- `.get_secret_value()` is called only in `scrape/login.py` (to transmit credentials to the portal) and in `security/vault.py` (to encrypt credentials for storage). It is never logged or included in error messages.
