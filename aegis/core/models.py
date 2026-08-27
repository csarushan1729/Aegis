"""Core data models for Aegis."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class SpecSeverity(str, Enum):
    CRITICAL = "critical"      # Security, data integrity, auth
    HIGH = "high"              # Core business invariants
    MEDIUM = "medium"          # Performance, UX contracts
    LOW = "low"                # Style, documentation


class SpecStatus(str, Enum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    DRAFT = "draft"


class CausalLink(BaseModel):
    """Why this specification exists."""
    reason: str
    source: str | None = None          # incident ID, PR, meeting note, etc.
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Spec(BaseModel):
    """A living executable specification."""
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str
    severity: SpecSeverity = SpecSeverity.HIGH
    status: SpecStatus = SpecStatus.ACTIVE
    version: int = 1
    # The actual check – a Python callable path or inline code
    check_code: str
    # Human-readable intent
    intent: str
    # Causal justification
    causal: list[CausalLink] = Field(default_factory=list)
    # Tags for targeting (auth, payments, etc.)
    tags: list[str] = Field(default_factory=list)
    # Which modules/files this primarily guards
    targets: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class OracleResult(BaseModel):
    name: str
    passed: bool
    confidence: float = 1.0          # 0.0 – 1.0
    details: str = ""
    evidence: dict[str, Any] = Field(default_factory=dict)


class RiskScore(BaseModel):
    overall: float                   # 0.0 – 1.0 (higher = riskier)
    blast_radius: float
    novelty: float
    historical_defect_density: float
    oracle_confidence: float
    reasons: list[str] = Field(default_factory=list)


class VerificationResult(BaseModel):
    change_id: str
    passed: bool
    risk: RiskScore
    oracle_results: list[OracleResult]
    specs_checked: list[str]
    recommendations: list[str] = Field(default_factory=list)
    requires_human_review: bool = False
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProvenanceRecord(BaseModel):
    """Immutable-ish record of a verified change."""
    id: str = Field(default_factory=lambda: str(uuid4()))
    change_id: str
    commit_sha: str | None = None
    author: str | None = None
    agent_id: str | None = None
    verification: VerificationResult
    human_decision: str | None = None   # "approved", "rejected", "overridden"
    human_note: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
