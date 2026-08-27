"""Core verification engine."""

from __future__ import annotations

import ast
import traceback
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from aegis.core.models import (
    OracleResult,
    RiskScore,
    Spec,
    VerificationResult,
)
from aegis.spec.registry import SpecRegistry


class VerifierEngine:
    """
    Runs living specs against a proposed change.

    MVP supports:
    - Direct execution of Python check functions
    - Simple risk scoring
    - Collection of oracle results
    """

    def __init__(self, registry: SpecRegistry | None = None, repo_root: Path | str = "."):
        self.registry = registry or SpecRegistry()
        self.repo_root = Path(repo_root)

    def _safe_exec_check(self, check_code: str, context: dict[str, Any]) -> tuple[bool, str, dict]:
        """Execute a check in a restricted way. Returns (passed, details, evidence)."""
        try:
            # Very simple and intentionally limited for MVP safety
            tree = ast.parse(check_code)
            # Only allow expression or simple function bodies for now
            local_ns: dict[str, Any] = {"context": context, **context}
            # Provide common helpers
            local_ns["Path"] = Path
            exec(compile(tree, filename="<aegis-spec>", mode="exec"), {"__builtins__": {}}, local_ns)

            # Convention: the check must define a function called `check` or set `result`
            if "check" in local_ns and callable(local_ns["check"]):
                result = local_ns["check"](context)
            elif "result" in local_ns:
                result = local_ns["result"]
            else:
                return False, "Spec did not define `check(context)` or `result`", {}

            if isinstance(result, bool):
                return result, "ok" if result else "check returned False", {}
            if isinstance(result, tuple) and len(result) >= 2:
                return bool(result[0]), str(result[1]), result[2] if len(result) > 2 else {}
            return bool(result), str(result), {}
        except Exception as e:
            return False, f"Spec execution error: {e}\n{traceback.format_exc()}", {}

    def _compute_risk(
        self,
        specs: list[Spec],
        oracle_results: list[OracleResult],
        changed_files: list[str],
    ) -> RiskScore:
        # Simple heuristic risk model – replaceable later with learned model
        critical_count = sum(1 for s in specs if s.severity.value == "critical")
        high_count = sum(1 for s in specs if s.severity.value == "high")

        blast = min(1.0, (critical_count * 0.4 + high_count * 0.2 + len(changed_files) * 0.05))
        failed_oracles = [o for o in oracle_results if not o.passed]
        conf = 1.0 - (sum(1 - o.confidence for o in failed_oracles) / max(1, len(oracle_results)))
        novelty = 0.3 if any("new" in f or "auth" in f.lower() for f in changed_files) else 0.1
        hist = 0.2  # placeholder – would come from ledger later

        overall = min(1.0, 0.35 * blast + 0.35 * (1 - conf) + 0.15 * novelty + 0.15 * hist)

        reasons = []
        if critical_count:
            reasons.append(f"{critical_count} critical spec(s) in scope")
        if failed_oracles:
            reasons.append(f"{len(failed_oracles)} oracle(s) failed")
        if len(changed_files) > 8:
            reasons.append(f"large change surface ({len(changed_files)} files)")

        return RiskScore(
            overall=round(overall, 3),
            blast_radius=round(blast, 3),
            novelty=round(novelty, 3),
            historical_defect_density=round(hist, 3),
            oracle_confidence=round(conf, 3),
            reasons=reasons,
        )

    def verify(
        self,
        changed_files: list[str] | None = None,
        context: dict[str, Any] | None = None,
        change_id: str | None = None,
    ) -> VerificationResult:
        changed_files = changed_files or []
        context = context or {}
        context.setdefault("repo_root", str(self.repo_root))
        context.setdefault("changed_files", changed_files)
        change_id = change_id or str(uuid4())

        specs = self.registry.find_for_targets(changed_files)
        if not specs:
            # No relevant specs → low risk but still record
            risk = RiskScore(
                overall=0.15,
                blast_radius=0.1,
                novelty=0.2,
                historical_defect_density=0.1,
                oracle_confidence=1.0,
                reasons=["No matching living specs found"],
            )
            return VerificationResult(
                change_id=change_id,
                passed=True,
                risk=risk,
                oracle_results=[],
                specs_checked=[],
                recommendations=["Consider adding living specs for the touched modules"],
                requires_human_review=False,
            )

        oracle_results: list[OracleResult] = []
        for spec in specs:
            passed, details, evidence = self._safe_exec_check(spec.check_code, context)
            oracle_results.append(
                OracleResult(
                    name=spec.name,
                    passed=passed,
                    confidence=0.9 if passed else 0.7,  # placeholder
                    details=details,
                    evidence=evidence,
                )
            )

        risk = self._compute_risk(specs, oracle_results, changed_files)
        all_passed = all(o.passed for o in oracle_results)
        requires_review = (not all_passed) or risk.overall >= 0.55

        recommendations = []
        if not all_passed:
            failed = [o.name for o in oracle_results if not o.passed]
            recommendations.append(f"Failed specs: {', '.join(failed)}. Fix or override with justification.")
        if risk.overall >= 0.7:
            recommendations.append("High risk score – strongly recommend human review before merge.")

        return VerificationResult(
            change_id=change_id,
            passed=all_passed,
            risk=risk,
            oracle_results=oracle_results,
            specs_checked=[s.name for s in specs],
            recommendations=recommendations,
            requires_human_review=requires_review,
        )
