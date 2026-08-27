"""Aegis CLI."""

from __future__ import annotations

import json
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from aegis.core.models import CausalLink, Spec, SpecSeverity, SpecStatus
from aegis.ledger.store import Ledger
from aegis.spec.registry import SpecRegistry
from aegis.verifier.engine import VerifierEngine

console = Console()


@click.group()
@click.version_option()
def cli() -> None:
    """Aegis – Continuous Verification Runtime for Agentic Software Engineering."""
    pass


@cli.command()
@click.option("--path", default=".", help="Project root")
def init(path: str) -> None:
    """Initialize Aegis in a project."""
    root = Path(path)
    (root / ".aegis" / "specs").mkdir(parents=True, exist_ok=True)
    (root / ".aegis" / "ledger").mkdir(parents=True, exist_ok=True)
    (root / ".aegis" / "config.yaml").write_text(
        "version: 1\nmode: local\nrisk_threshold: 0.55\n"
    )
    console.print(Panel.fit("[bold green]Aegis initialized[/bold green]\n.aegis/ created", title="Success"))


@cli.command("spec")
@click.argument("action", type=click.Choice(["new", "list", "show"]))
@click.option("--name", default=None)
@click.option("--intent", default="")
@click.option("--severity", default="high", type=click.Choice(["critical", "high", "medium", "low"]))
@click.option("--target", multiple=True, help="File or module this spec guards")
def spec_cmd(action: str, name: str | None, intent: str, severity: str, target: tuple[str, ...]) -> None:
    """Manage living specifications."""
    registry = SpecRegistry()

    if action == "list":
        specs = registry.list_specs()
        if not specs:
            console.print("[yellow]No specs yet. Create one with `aegis spec new --name ...`[/yellow]")
            return
        table = Table(title="Living Specs")
        table.add_column("Name")
        table.add_column("Severity")
        table.add_column("Version")
        table.add_column("Targets")
        for s in specs:
            table.add_row(s.name, s.severity.value, str(s.version), ", ".join(s.targets) or "*")
        console.print(table)
        return

    if action == "show":
        if not name:
            raise click.UsageError("--name required")
        s = registry.load(name)
        console.print_json(s.model_dump_json(indent=2))
        return

    if action == "new":
        if not name:
            raise click.UsageError("--name required")
        # Minimal starter check – user must edit
        check_code = '''
def check(context):
    """Replace this with real invariant logic.
    context contains: repo_root, changed_files, and any extra data the agent provides.
    Return True / False or (bool, message, evidence_dict)
    """
    # Example: deny changes that remove authentication checks
    changed = context.get("changed_files", [])
    if any("auth" in f.lower() for f in changed):
        # In a real spec you would parse AST or run tests here
        return True, "auth-related change observed – manual review recommended", {}
    return True, "ok", {}
'''
        spec = Spec(
            name=name,
            description=intent or f"Living specification for {name}",
            severity=SpecSeverity(severity),
            status=SpecStatus.ACTIVE,
            check_code=check_code.strip(),
            intent=intent or f"Guard {name}",
            causal=[CausalLink(reason="Initial creation", source="aegis init")],
            targets=list(target),
        )
        path = registry.save(spec)
        console.print(f"[green]Created[/green] {path}")
        console.print("Edit the check_code to encode real invariants.")


@cli.command()
@click.option("--files", multiple=True, help="Changed files (default: try to detect from git)")
@click.option("--json-out", is_flag=True, help="Machine-readable output")
def verify(files: tuple[str, ...], json_out: bool) -> None:
    """Run verification against current changes."""
    changed = list(files)
    if not changed:
        try:
            from git import Repo
            repo = Repo(".")
            changed = [item.a_path for item in repo.index.diff(None)] + [
                item.a_path for item in repo.index.diff("HEAD")
            ]
            changed = list(set(filter(None, changed)))
        except Exception:
            changed = []

    engine = VerifierEngine()
    result = engine.verify(changed_files=changed)

    if json_out:
        console.print_json(result.model_dump_json())
        return

    color = "green" if result.passed else "red"
    console.print(Panel.fit(
        f"[{color}]Passed: {result.passed}[/{color}]\n"
        f"Risk: {result.risk.overall:.2f}\n"
        f"Requires human review: {result.requires_human_review}",
        title="Aegis Verification"
    ))

    if result.oracle_results:
        table = Table(title="Oracle Results")
        table.add_column("Spec")
        table.add_column("Passed")
        table.add_column("Details")
        for o in result.oracle_results:
            table.add_row(o.name, "✓" if o.passed else "✗", o.details[:80])
        console.print(table)

    if result.recommendations:
        console.print("\n[bold]Recommendations[/bold]")
        for r in result.recommendations:
            console.print(f"  • {r}")

    # Record in ledger
    from aegis.core.models import ProvenanceRecord
    ledger = Ledger()
    record = ProvenanceRecord(
        change_id=result.change_id,
        verification=result,
    )
    ledger.append(record)
    console.print(f"\n[dim]Recorded in ledger: {record.id}[/dim]")


@cli.command()
@click.option("--n", default=10, help="Number of recent records")
def history(n: int) -> None:
    """Show recent provenance records."""
    ledger = Ledger()
    records = ledger.latest(n)
    if not records:
        console.print("[yellow]Ledger empty[/yellow]")
        return
    for r in records:
        status = "PASS" if r.verification.passed else "FAIL"
        console.print(f"{r.created_at.isoformat()[:19]}  {status}  risk={r.verification.risk.overall:.2f}  id={r.id[:8]}")


if __name__ == "__main__":
    cli()
