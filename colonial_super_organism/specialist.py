from __future__ import annotations

from typing import Tuple

from .compat import RunnableLambda
from .firewall import LogicalFirewall
from .models import Header, InterfaceProtocol, Payload, SpecialistDraft, SpecialistProfile
from .utils import clamp, first_sentence, format_words


class Receptor:
    def __init__(self, profile: SpecialistProfile) -> None:
        self.profile = profile

    def invoke(self, packet: InterfaceProtocol) -> InterfaceProtocol:
        LogicalFirewall.enforce_packet(packet, specialist=self.profile)
        return packet


class Engine:
    def __init__(self, profile: SpecialistProfile) -> None:
        self.profile = profile

    def invoke(self, packet: InterfaceProtocol) -> Tuple[InterfaceProtocol, SpecialistDraft]:
        matched_keywords = self.profile.matched_keywords(
            " ".join([packet.payload.primary_content] + packet.payload.task_tokens)
        )
        unresolved_queries = []
        if not matched_keywords:
            unresolved_queries.append("Limited lexical overlap detected; confirm the routing decision.")
        if len(packet.payload.primary_content.split()) < 5:
            unresolved_queries.append("Request appears under-specified for deep domain processing.")

        content = " | ".join(
            [
                f"focus={self.profile.focus}",
                f"objective={first_sentence(packet.payload.primary_content)}",
                f"matched_keywords={format_words(matched_keywords)}",
                f"applied_axioms={format_words(self.profile.axioms[:2])}",
            ]
        )

        draft = SpecialistDraft(
            profile=self.profile,
            primary_content=content,
            citations=[],
            axioms=self.profile.axioms[:2],
            unresolved_queries=unresolved_queries,
            diagnostics={
                "mode": self.profile.mode,
                "matched_keywords": format_words(matched_keywords),
            },
            matched_keywords=matched_keywords,
            confidence_rating=0.0,
        )
        return packet, draft


class Auditor:
    def invoke(self, packet_and_draft: Tuple[InterfaceProtocol, SpecialistDraft]) -> Tuple[InterfaceProtocol, SpecialistDraft]:
        packet, draft = packet_and_draft
        confidence = 0.4
        confidence += min(0.3, 0.1 * len(draft.matched_keywords))
        confidence += min(0.15, 0.05 * len(draft.axioms))
        confidence -= min(0.3, 0.1 * len(draft.unresolved_queries))
        if packet.constraints.word_limit and packet.constraints.word_limit < 60:
            confidence -= 0.05
        draft.confidence_rating = clamp(confidence, minimum=0.05, maximum=0.95)
        draft.diagnostics["auditor_confidence"] = f"{draft.confidence_rating:.2f}"
        return packet, draft


class Encoder:
    def __init__(self, profile: SpecialistProfile) -> None:
        self.profile = profile

    def invoke(self, packet_and_draft: Tuple[InterfaceProtocol, SpecialistDraft]) -> InterfaceProtocol:
        packet, draft = packet_and_draft
        encoded = InterfaceProtocol(
            header=Header(
                trace_id=packet.header.trace_id,
                origin_node=f"{self.profile.node_id}.F",
                target_node="M.1",
                confidence_rating=draft.confidence_rating,
                bus="ascending",
            ),
            payload=Payload(
                primary_content=draft.primary_content,
                citations=draft.citations,
                axioms=draft.axioms,
                unresolved_queries=draft.unresolved_queries,
                task_tokens=packet.payload.task_tokens,
                registry_hints=[self.profile.node_id],
                diagnostics=draft.diagnostics,
            ),
            constraints=packet.constraints.copy(deep=True),
        )
        LogicalFirewall.enforce_packet(encoded)
        return encoded


class SpecialistAgent:
    def __init__(self, profile: SpecialistProfile) -> None:
        self.profile = profile
        self.receptor = Receptor(profile)
        self.engine = Engine(profile)
        self.auditor = Auditor()
        self.encoder = Encoder(profile)
        self.pipeline = (
            RunnableLambda(self.receptor.invoke)
            | RunnableLambda(self.engine.invoke)
            | RunnableLambda(self.auditor.invoke)
            | RunnableLambda(self.encoder.invoke)
        )

    def invoke(self, packet: InterfaceProtocol) -> InterfaceProtocol:
        return self.pipeline.invoke(packet)
