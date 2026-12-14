# Fable quota fallback

`config/routing-profiles.json` defines the owner-approved `fable-quota-fallback`
profile (Opus 5.5 max for deep worker; Opus 5.5 xhigh for critical reviewer;
Fable remains baseline) for when Fable's model-specific allowance is exhausted
before Opus on the same subscription.

## When fallback applies

- Trigger **only** after a confirmed Fable model-quota refusal when the same
  subscription has Opus allowance and the host supports the exact pair.
- **Does not trigger** on shared quota exhaustion, auth/request-size/server
  errors or task difficulty, and grants no provider, data-handling or paid-usage
  change. Preserve any Fable-only requirement, stricter capability floor or
  independent-review condition before substituting.

## Execution and recovery

- Preserve partial work and reconcile the failed child before reissuing. Allow
  one Opus fallback attempt per failed assignment; if unavailable or
  unsuccessful, keep partial progress and report the blocker.
- Record the requested Fable pair, refusal, profile, selected Opus pair and
  attempt in the continuation (`fallback_receipt`); keep observed serving
  unknown unless exposed, and report the effective request in the startup
  banner. Return to `baseline` once Fable allowance is restored (without
  polling for capacity).
- **Activating the profile**:
  - MASK-managed projects: set the profile in generated
    `execution-selection.json` v1 (preserving other fields) and run reviewed
    `mask repair` setup (direct rendering refuses MASK-managed destinations).
  - Standalone adapters: `render_runtime_adapters.py --repo-root ROOT --profile
    fable-quota-fallback [--capabilities FILE]` after collecting active
    assignments. Confirm host loading before dispatch.
  - Personal setup or hosts unable to express the exact pair: use an explicit
    supported native route or report a capability gap — never relabel a
    Fable-bound role or substitute a family alias.
