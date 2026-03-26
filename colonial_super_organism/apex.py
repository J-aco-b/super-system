from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Sequence, Tuple
from uuid import uuid4

from .compat import RunnableLambda
from .firewall import FirewallLaw, FirewallViolation
from .models import Constraints, Header, InterfaceProtocol, Payload, SpecialistProfile
from .utils import extract_significant_words, split_task_tokens, strip_conversational_filler


@dataclass
class RoutingDecision:
    specialist: SpecialistProfile
    confidence: float
    reason: str


@dataclass
class ApexState:
    raw_request: str
    trace_id: str
    cleaned_request: str = ""
    task_tokens: List[str] = field(default_factory=list)
    routing: List[RoutingDecision] = field(default_factory=list)
    requested_format: str = "markdown"
    requested_tone: str = "analytical"
    requested_word_limit: int | None = None


class SemanticDecoupler:
    def invoke(self, raw_request: str) -> ApexState:
        cleaned_request = strip_conversational_filler(raw_request)
        return ApexState(
            raw_request=raw_request.strip(),
            trace_id=str(uuid4()),
            cleaned_request=cleaned_request,
            task_tokens=split_task_tokens(cleaned_request),
        )


class ResourceAllocator:
    def invoke(self, input_value: Tuple[ApexState, Sequence[SpecialistProfile]]) -> ApexState:
        state, specialists = input_value
        request_signal = " ".join([state.cleaned_request] + state.task_tokens).lower()
        routing: List[RoutingDecision] = []

        for specialist in specialists:
            keyword_hits = specialist.matched_keywords(request_signal)
            focus_hits = [
                word for word in extract_significant_words(specialist.focus, limit=8) if word in request_signal
            ]
            raw_score = len(keyword_hits) * 2 + len(focus_hits)
            if raw_score == 0:
                continue
            confidence = min(0.95, 0.45 + (0.1 * raw_score))
            reason = f"keyword_hits={len(keyword_hits)}, focus_hits={len(focus_hits)}"
            routing.append(RoutingDecision(specialist=specialist, confidence=confidence, reason=reason))

        state.routing = sorted(routing, key=lambda item: item.confidence, reverse=True)
        return state


class ConstraintInjector:
    def invoke(self, state: ApexState) -> ApexState:
        lowered = state.raw_request.lower()
        if "latex" in lowered:
            state.requested_format = "latex"
        elif "table" in lowered:
            state.requested_format = "table"
        elif "json" in lowered:
            state.requested_format = "json"
        elif "plain" in lowered or "text" in lowered:
            state.requested_format = "plain"
        else:
            state.requested_format = "markdown"

        if "academic" in lowered:
            state.requested_tone = "academic"
        elif "formal" in lowered:
            state.requested_tone = "formal"
        elif "brief" in lowered:
            state.requested_tone = "brief"
        else:
            state.requested_tone = "analytical"

        word_limits = {int(value) for value in re.findall(r"(\d+)\s*words?\b", lowered)}
        if len(word_limits) == 1:
            state.requested_word_limit = next(iter(word_limits))
        elif len(word_limits) > 1:
            raise FirewallViolation(
                FirewallLaw.FORMATTING,
                f"conflicting word-limit constraints detected: {sorted(word_limits)}",
            )
        return state


class InputFirewall:
    def invoke(self, state: ApexState) -> List[InterfaceProtocol]:
        if not state.cleaned_request:
            raise FirewallViolation(FirewallLaw.FORMATTING, "empty user request rejected by Apex input firewall")
        if not state.task_tokens:
            raise FirewallViolation(FirewallLaw.FORMATTING, "request did not produce any atomic task tokens")
        if not state.routing:
            raise FirewallViolation(FirewallLaw.SPECIFICITY, "request could not be routed to any specialist")

        packets: List[InterfaceProtocol] = []
        for decision in state.routing[:3]:
            packets.append(
                InterfaceProtocol(
                    header=Header(
                        trace_id=state.trace_id,
                        origin_node="A.4",
                        target_node=decision.specialist.node_id,
                        confidence_rating=decision.confidence,
                        bus="descending",
                    ),
                    payload=Payload(
                        primary_content=state.cleaned_request,
                        task_tokens=state.task_tokens,
                        registry_hints=[decision.specialist.node_id],
                        diagnostics={"routing_reason": decision.reason},
                    ),
                    constraints=Constraints(
                        format=state.requested_format,
                        tone=state.requested_tone,
                        word_limit=state.requested_word_limit,
                        scope_registry_ids=[decision.specialist.node_id],
                        no_conversational_filler=True,
                        require_json_block=True,
                        evidence_required=True,
                    ),
                )
            )
        return packets


class ApexOrchestrator:
    def __init__(self) -> None:
        self.semantic_decoupler = SemanticDecoupler()
        self.resource_allocator = ResourceAllocator()
        self.constraint_injector = ConstraintInjector()
        self.input_firewall = InputFirewall()

        self._semantic = RunnableLambda(self.semantic_decoupler.invoke)
        self._constraints = RunnableLambda(self.constraint_injector.invoke)

    def invoke(self, raw_request: str, registry: Sequence[SpecialistProfile]) -> List[InterfaceProtocol]:
        state = self._semantic.invoke(raw_request)
        state = self.resource_allocator.invoke((state, registry))
        state = self._constraints.invoke(state)
        return self.input_firewall.invoke(state)
