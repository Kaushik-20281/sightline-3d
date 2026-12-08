# Security Policy

## Controls & Safety Architecture
- **Authentication:** Operator credentials hashed with `PBKDF2-HMAC-SHA256` (100,000 iterations) and random 16-byte salts; bearer tokens signed via `HMAC-SHA256` and verified with `hmac.compare_digest`.
- **Gate & Exit Control FSM:** Enforces RBAC (`observer` read-only, `safety_operator` can restrict/open gates, `venue_commander` can lock gates or trigger global evacuation). Invalid state transitions return `409 Conflict`.
- **Abuse & DOM Hardening:** Sliding-window rate limiter (`429`), 1 MiB request payload limit (`413`), strict `Content-Security-Policy`, and `textContent`-only DOM updates.

## Reporting a Vulnerability
Report security issues privately via GitHub Security Advisories rather than public issues.