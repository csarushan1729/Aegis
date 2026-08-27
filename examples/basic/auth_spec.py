"""
Example living specification for authentication invariants.

This is what a real Aegis spec looks like after a human (or agent+human)
has refined it.
"""

from aegis.core.models import CausalLink, Spec, SpecSeverity, SpecStatus

# This would normally live in .aegis/specs/ as JSON, but we keep a readable
# Python version here for documentation.

AUTH_SPEC = Spec(
    name="auth_invariants",
    description="Core authentication and session safety invariants",
    severity=SpecSeverity.CRITICAL,
    status=SpecStatus.ACTIVE,
    version=1,
    intent=(
        "No change may weaken authentication, remove rate limiting on login, "
        "or allow session fixation. Password hashing must remain one-way and salted."
    ),
    causal=[
        CausalLink(
            reason="Historical incident: session fixation attack in Q1 2025",
            source="INC-2025-0412",
        ),
        CausalLink(
            reason="Product requirement: all auth endpoints must be rate-limited",
            source="PRD-auth-v3",
        ),
    ],
    tags=["auth", "security", "session"],
    targets=["auth", "login", "session", "password"],
    check_code='''
def check(context):
    """
    Real implementations would:
    - Parse AST of changed files looking for auth-related functions
    - Run targeted property tests
    - Compare against previous known-good behavior
    - Call external security scanners
    For this example we do lightweight string + structure checks.
    """
    import ast
    from pathlib import Path

    repo = Path(context["repo_root"])
    changed = context.get("changed_files", [])
    evidence = {"files_checked": [], "issues": []}

    auth_files = [f for f in changed if any(t in f.lower() for t in ["auth", "login", "session", "password"])]
    if not auth_files:
        return True, "No auth-related files changed", evidence

    for rel in auth_files:
        path = repo / rel
        if not path.exists() or path.suffix != ".py":
            continue
        evidence["files_checked"].append(rel)
        try:
            source = path.read_text()
            tree = ast.parse(source)
        except Exception as e:
            evidence["issues"].append(f"Could not parse {rel}: {e}")
            continue

        # Very simple heuristics for the demo – replace with real analysis
        if "password" in source.lower() and "hash" not in source.lower() and "bcrypt" not in source.lower() and "argon" not in source.lower():
            # Possible plaintext handling
            evidence["issues"].append(f"{rel} mentions password but no obvious hashing primitive")

        if "session" in source.lower() and "httponly" not in source.lower() and "secure" not in source.lower():
            evidence["issues"].append(f"{rel} touches sessions but no obvious secure cookie flags")

    if evidence["issues"]:
        return False, "; ".join(evidence["issues"]), evidence
    return True, "Auth invariants hold under lightweight static checks", evidence
''',
)
