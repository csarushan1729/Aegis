# Aegis

**Continuous Verification Runtime for Agentic Software Engineering**

> Make every AI-generated change *prove* it belongs before it lands.

Aegis is an open-source verification fabric that sits between coding agents (Claude Code, Cursor, Codex, Devin-style systems, custom agents) and your codebase.  
It elevates **executable specifications** into first-class, living contracts. Agents must satisfy these contracts — through tests, properties, differential oracles, and risk scoring — before a change is accepted.

In 2026 the bottleneck is no longer code generation.  
It is **validation, requirements clarity, and long-horizon trust**.  
Aegis attacks exactly that bottleneck.

---

## Why Aegis exists

AI coding agents generate code at unprecedented speed.  
Review queues, missing oracles, cascading errors, and “the knowledge lives only in engineers’ heads” have become the new constraints.

Existing tools solve pieces:
- Security scanners (Semgrep, Snyk, AI SAST)
- Spec-driven workflows (Spec Kit, OpenSpec)
- Formal verifiers for narrow languages (lemmafit + Dafny)
- Runtime environments (Signadot)
- Agent skills that audit after the fact

**No open system treats verification as a continuous, multi-model, causal, first-class runtime that any agent can plug into.**

Aegis does.

### Core ideas (what makes it different)

1. **Living Executable Specs**  
   Specs are versioned Python (or DSL) artifacts that encode invariants, pre/post conditions, behavioral contracts, and *causal justification* (“this exists because of incident X / product constraint Y”).

2. **Differential Multi-Model Oracles**  
   The same change proposal is evaluated by multiple models + deterministic checkers. Consensus and divergence become signals.

3. **Automatic Risk Prioritization**  
   Aegis scores every proposed change on blast radius, novelty, historical defect density of touched modules, and oracle confidence. High-risk changes surface first for humans.

4. **Provenance Ledger**  
   Every accepted change carries a cryptographic-ish trail: which specs it satisfied, which oracles passed, which models agreed, and the human decision (if any).

5. **Agent-Agnostic Adapters**  
   Works as a local daemon, GitHub Action, pre-commit hook, or MCP/skill that any modern coding agent can call.

6. **From solo to multiplayer**  
   Local mode for individuals. Shared ledger + policy mode for teams (the multiplayer AI future YC is asking for).

---

## Architecture (high level)

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Coding Agent   │────▶│  Aegis Adapter   │────▶│  Spec Registry  │
│ (Cursor/Claude/ │     │  (CLI / MCP /    │     │  (versioned,    │
│  custom)        │     │   GitHub Action) │     │   causal)       │
└─────────────────┘     └────────┬─────────┘     └────────┬────────┘
                                 │                        │
                                 ▼                        ▼
                        ┌──────────────────┐     ┌─────────────────┐
                        │  Verifier Engine │◀────│  Oracle Factory │
                        │  - property      │     │  - property-based│
                        │  - differential  │     │  - differential │
                        │  - historical    │     │  - metamorphic  │
                        │  - risk scorer   │     └─────────────────┘
                        └────────┬─────────┘
                                 │
                                 ▼
                        ┌──────────────────┐
                        │ Provenance Ledger│
                        │ + Review Queue   │
                        └──────────────────┘
```

---

## Quick Start (MVP)

```bash
# Clone
git clone https://github.com/yourname/aegis.git
cd aegis

# Install (Python 3.11+)
pip install -e .

# Initialize in your project
aegis init

# Write or generate a living spec
aegis spec new --name user_auth --from-code src/auth.py

# Run verification against current changes
aegis verify

# Or let an agent call it
aegis serve --mcp   # exposes tools for agents
```

See `examples/` for a complete FastAPI + auth flow demonstration.

---

## Project Status

This is the **complete initial open-source foundation**:

- Full package layout
- Spec language (Python-native + simple DSL)
- Core verifier (property + basic differential)
- CLI
- Provenance ledger (file-based, extensible to DB)
- Example application + specs
- Architecture documentation
- Roadmap to production-grade system

It is intentionally ambitious. The goal is not another toy.  
The goal is a system that YC AI companies can actually adopt and that demonstrates serious systems + AI engineering judgment.

---

## Roadmap (high signal)

**Phase 0 – Foundation (this repo)**  
- Spec registry + versioning  
- Local verifier + CLI  
- Basic agent adapter  
- Provenance log  

**Phase 1 – Usable by real teams**  
- GitHub Action + pre-commit  
- Multi-model differential (OpenAI / Anthropic / local)  
- Risk scoring model (trained on open data + user feedback)  
- Simple web dashboard for review queue  

**Phase 2 – Production & Multiplayer**  
- Shared team ledger  
- Policy engine (who can override what)  
- Causal graph of specs ↔ code ↔ incidents  
- Automatic oracle synthesis from git history + past failures  

**Phase 3 – Research frontier**  
- Spec mining from natural language + code  
- Formal methods light (property → SMT where possible)  
- Long-horizon agent state recovery using the ledger  

---

## Why this is resume / pitch gold

- Solves a *current, expensive, universal pain* that every AI-native startup feels.
- Demonstrates deep understanding of both **systems** (distributed verification, ledgers, prioritization) and **AI limitations** (stochasticism, context drift, oracle problem).
- Open source → stars, forks, real users, blog posts, conference talks.
- Easy to demo: “Here is an agent that tried to break auth. Aegis caught it with this living spec and this risk score.”
- Directly maps to YC interests: agent reliability, evals, multiplayer AI, infrastructure around models.

When you pitch it, lead with the bottleneck data (validation is now the #1 constraint) and show a 60-second demo of an agent being forced to satisfy a living contract.

---

## License

MIT

---

## Contributing

See `docs/CONTRIBUTING.md`.  
We especially want:
- Real-world specs from production codebases
- New oracle types
- Agent adapters (Claude Code skill, Cursor rules, MCP servers)
- Benchmarks against public agent failure datasets

Built for the age when writing code is cheap and *trusting* code is the hard part.
