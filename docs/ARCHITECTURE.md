# Aegis Architecture

## Design Goals

1. **Agent-agnostic** – any coding agent can call it via CLI, MCP, or skill.
2. **Local-first, team-capable** – works offline for individuals, supports shared ledger for teams.
3. **Specs as living artifacts** – versioned, causal, executable.
4. **Risk-aware** – not every failure is equal; prioritize human attention.
5. **Extensible oracles** – property, differential, metamorphic, historical, formal-lite.
6. **Auditable** – every decision leaves a provenance record.

## Components

### Spec Registry
- Stores versioned Spec objects.
- Supports target matching (which files/modules a spec guards).
- Causal links capture *why* the invariant exists (incident, PRD, past failure).

### Verifier Engine
- Loads relevant specs for a change set.
- Executes each check in a restricted environment (MVP is simple; production needs sandboxing).
- Collects OracleResults.
- Computes RiskScore from blast radius, novelty, historical density, oracle confidence.
- Decides whether human review is required.

### Oracle Factory (future)
- Generates additional tests automatically from:
  - Git history of past failures
  - Existing test suites
  - Multi-model proposals (“what would break if this change is wrong?”)

### Provenance Ledger
- Append-only record of every verification.
- Later: cryptographic hashing, optional shared/team mode, policy engine.

### Adapters
- CLI (current)
- GitHub Action / pre-commit
- MCP server / Claude Code skill / Cursor rule
- Direct Python API

## Trust Model

Aegis treats the coding agent as *untrusted*.  
The only trusted artifacts are:
- The living specs (human-owned or human-approved)
- The deterministic parts of the oracles
- The ledger

LLM judges can be used as *additional* signals but never as the sole source of truth for critical invariants.

## Extension Points

- New oracle types implement a simple interface and register themselves.
- Risk model can be replaced with a learned model trained on the ledger.
- Spec language can grow a small DSL while remaining Python-executable.
- Ledger backend can move from files → SQLite → Postgres / event store.

## Why this shape wins

Most existing tools are either:
- Pure scanners (no living contract)
- Pure agent skills (no durable, versioned source of truth)
- Heavy formal methods (high expertise barrier)
- Runtime environments only (no contract layer)

Aegis sits in the middle: practical, continuous, contract-driven verification that scales with agent velocity.
