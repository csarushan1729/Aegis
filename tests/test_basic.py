"""Basic smoke tests for Aegis."""

from pathlib import Path

from aegis.core.models import Spec, SpecSeverity, CausalLink
from aegis.spec.registry import SpecRegistry
from aegis.verifier.engine import VerifierEngine


def test_spec_roundtrip(tmp_path: Path):
    registry = SpecRegistry(tmp_path / "specs")
    spec = Spec(
        name="test_invariant",
        description="A test",
        severity=SpecSeverity.HIGH,
        check_code="def check(context):\n    return True, 'ok', {}",
        intent="Always pass",
        causal=[CausalLink(reason="unit test")],
        targets=["test"],
    )
    registry.save(spec)
    loaded = registry.load("test_invariant")
    assert loaded.name == "test_invariant"
    assert loaded.version == 1


def test_verifier_no_specs(tmp_path: Path):
    registry = SpecRegistry(tmp_path / "specs")
    engine = VerifierEngine(registry=registry, repo_root=tmp_path)
    result = engine.verify(changed_files=["src/foo.py"])
    assert result.passed is True
    assert result.risk.overall < 0.3
