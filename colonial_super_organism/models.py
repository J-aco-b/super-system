from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, root_validator, validator

from .utils import dedupe_preserve_order, normalize_text

BusKind = Literal["descending", "ascending", "mesh", "genesis", "qa", "rejection"]
PresentationFormat = Literal["markdown", "json", "plain", "table", "latex"]
SpecialistMode = Literal["analysis", "research", "validation", "formatting"]


class Header(BaseModel):
    packet_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str = Field(default_factory=lambda: str(uuid4()))
    origin_node: str
    target_node: str
    confidence_rating: float = 0.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    bus: BusKind = "descending"

    @validator("origin_node", "target_node")
    def validate_node(cls, value: str) -> str:
        value = normalize_text(value)
        if not value:
            raise ValueError("node identifiers must not be empty")
        return value

    @validator("confidence_rating")
    def validate_confidence(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("confidence_rating must be between 0.0 and 1.0")
        return round(value, 4)


class Payload(BaseModel):
    primary_content: str
    citations: List[str] = Field(default_factory=list)
    axioms: List[str] = Field(default_factory=list)
    unresolved_queries: List[str] = Field(default_factory=list)
    task_tokens: List[str] = Field(default_factory=list)
    registry_hints: List[str] = Field(default_factory=list)
    diagnostics: Dict[str, str] = Field(default_factory=dict)
    attributes: Dict[str, Any] = Field(default_factory=dict)

    @validator("primary_content")
    def validate_primary_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("primary_content must not be empty")
        return value

    @validator("citations", "axioms", "unresolved_queries", "task_tokens", "registry_hints", each_item=True)
    def validate_string_items(cls, value: str) -> str:
        value = normalize_text(value)
        if not value:
            raise ValueError("collection items must not be empty")
        return value

    @root_validator
    def dedupe_lists(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        for key in ("citations", "axioms", "unresolved_queries", "task_tokens", "registry_hints"):
            values[key] = dedupe_preserve_order(values.get(key, []))
        return values


class Constraints(BaseModel):
    format: PresentationFormat = "markdown"
    tone: str = "analytical"
    word_limit: Optional[int] = None
    scope_registry_ids: List[str] = Field(default_factory=list)
    no_conversational_filler: bool = True
    require_json_block: bool = True
    evidence_required: bool = True

    @validator("tone")
    def validate_tone(cls, value: str) -> str:
        value = normalize_text(value)
        if not value:
            raise ValueError("tone must not be empty")
        return value

    @validator("word_limit")
    def validate_word_limit(cls, value: Optional[int]) -> Optional[int]:
        if value is not None and value <= 0:
            raise ValueError("word_limit must be positive")
        return value

    @validator("scope_registry_ids", each_item=True)
    def validate_scope_registry_ids(cls, value: str) -> str:
        value = normalize_text(value)
        if not value:
            raise ValueError("scope_registry_ids cannot contain blanks")
        return value


class InterfaceProtocol(BaseModel):
    header: Header
    payload: Payload
    constraints: Constraints

    @root_validator
    def validate_evidence_requirements(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        header: Header = values["header"]
        payload: Payload = values["payload"]
        constraints: Constraints = values["constraints"]
        if constraints.evidence_required and header.bus in {"ascending", "mesh"}:
            if not payload.citations and not payload.axioms:
                raise ValueError("ascending and mesh packets must carry at least one citation or axiom")
        return values

    @property
    def has_evidence(self) -> bool:
        return bool(self.payload.citations or self.payload.axioms)

    def to_json(self) -> str:
        return self.json(indent=2, sort_keys=True)

    @classmethod
    def from_json(cls, raw_json: str) -> "InterfaceProtocol":
        return cls.parse_raw(raw_json)


class SpecialistProfile(BaseModel):
    node_id: str
    name: str
    focus: str
    keywords: List[str] = Field(default_factory=list)
    axioms: List[str] = Field(default_factory=list)
    mode: SpecialistMode = "analysis"
    prompt: str = ""

    @validator("node_id")
    def validate_node_id(cls, value: str) -> str:
        value = normalize_text(value)
        if not value.startswith("S."):
            raise ValueError("specialist node ids must start with 'S.'")
        return value

    @validator("name", "focus")
    def validate_named_fields(cls, value: str) -> str:
        value = normalize_text(value)
        if not value:
            raise ValueError("specialist fields must not be empty")
        return value

    @validator("keywords", "axioms", each_item=True)
    def validate_profile_lists(cls, value: str) -> str:
        value = normalize_text(value)
        if not value:
            raise ValueError("specialist list items must not be empty")
        return value

    @root_validator
    def dedupe_profile_lists(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        values["keywords"] = dedupe_preserve_order(values.get("keywords", []))
        values["axioms"] = dedupe_preserve_order(values.get("axioms", []))
        return values

    def matched_keywords(self, text: str) -> List[str]:
        lowered = text.lower()
        return [keyword for keyword in self.keywords if keyword.lower() in lowered]


class SpecialistDraft(BaseModel):
    profile: SpecialistProfile
    primary_content: str
    citations: List[str] = Field(default_factory=list)
    axioms: List[str] = Field(default_factory=list)
    unresolved_queries: List[str] = Field(default_factory=list)
    diagnostics: Dict[str, str] = Field(default_factory=dict)
    confidence_rating: float = 0.0
    matched_keywords: List[str] = Field(default_factory=list)

    @validator("primary_content")
    def validate_primary_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("draft content must not be empty")
        return value

    @validator("confidence_rating")
    def validate_confidence_rating(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("draft confidence must be between 0.0 and 1.0")
        return round(value, 4)


class GenesisBlueprint(BaseModel):
    project_brief: str
    specialists: List[SpecialistProfile]
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @validator("project_brief")
    def validate_project_brief(cls, value: str) -> str:
        value = normalize_text(value)
        if not value:
            raise ValueError("project_brief must not be empty")
        return value

    @root_validator
    def validate_specialists(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        specialists = values.get("specialists", [])
        if not specialists:
            raise ValueError("blueprint must contain at least one specialist")
        node_ids = [specialist.node_id for specialist in specialists]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("specialist node ids must be unique")
        return values


class QACaseResult(BaseModel):
    name: str
    passed: bool
    detail: str
    specialist_id: Optional[str] = None


class QAReport(BaseModel):
    project_brief: str
    overall_passed: bool
    cases: List[QACaseResult]
    recommendations: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RunTrace(BaseModel):
    user_request: str
    descending_packets: List[InterfaceProtocol]
    ascending_packets: List[InterfaceProtocol]
    final_packet: InterfaceProtocol
