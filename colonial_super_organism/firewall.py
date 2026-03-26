from __future__ import annotations

from enum import Enum
from typing import Optional

from .models import Constraints, Header, InterfaceProtocol, Payload, SpecialistProfile


class FirewallLaw(str, Enum):
    SPECIFICITY = "specificity"
    FORMATTING = "formatting"
    EVIDENCE = "evidence"


class FirewallViolation(RuntimeError):
    def __init__(self, law: FirewallLaw, message: str):
        super().__init__(message)
        self.law = law


class LogicalFirewall:
    FILLER_MARKERS = (
        "sure",
        "of course",
        "absolutely",
        "happy to help",
        "certainly",
    )

    @classmethod
    def enforce_specificity(cls, packet: InterfaceProtocol, specialist: SpecialistProfile) -> None:
        if packet.header.target_node != specialist.node_id:
            raise FirewallViolation(
                FirewallLaw.SPECIFICITY,
                f"{specialist.node_id} rejected packet for target {packet.header.target_node}",
            )
        allowed_targets = packet.constraints.scope_registry_ids
        if allowed_targets and specialist.node_id not in allowed_targets:
            raise FirewallViolation(
                FirewallLaw.SPECIFICITY,
                f"{specialist.node_id} is outside the packet registry scope {allowed_targets}",
            )

    @classmethod
    def enforce_formatting(cls, packet: InterfaceProtocol) -> None:
        try:
            InterfaceProtocol.from_json(packet.to_json())
        except Exception as exc:  # pragma: no cover - defensive branch
            raise FirewallViolation(FirewallLaw.FORMATTING, f"packet failed JSON round-trip: {exc}") from exc

        if packet.constraints.no_conversational_filler:
            lowered = packet.payload.primary_content.strip().lower()
            if any(lowered.startswith(marker) for marker in cls.FILLER_MARKERS):
                raise FirewallViolation(
                    FirewallLaw.FORMATTING,
                    "packet payload begins with conversational filler, which the formatting law forbids",
                )

    @classmethod
    def enforce_evidence(cls, packet: InterfaceProtocol) -> None:
        if packet.header.bus in {"ascending", "mesh"} and packet.constraints.evidence_required and not packet.has_evidence:
            raise FirewallViolation(
                FirewallLaw.EVIDENCE,
                "specialist and mesh packets must include at least one citation or axiom",
            )

    @classmethod
    def enforce_packet(cls, packet: InterfaceProtocol, specialist: Optional[SpecialistProfile] = None) -> None:
        if specialist is not None:
            cls.enforce_specificity(packet, specialist)
        cls.enforce_formatting(packet)
        cls.enforce_evidence(packet)


def rejection_packet(trace_id: str, message: str, origin_node: str = "A.4") -> InterfaceProtocol:
    return InterfaceProtocol(
        header=Header(
            trace_id=trace_id,
            origin_node=origin_node,
            target_node="USER",
            confidence_rating=0.0,
            bus="rejection",
        ),
        payload=Payload(
            primary_content=message,
            citations=[],
            axioms=["Rejection packets preserve the formatting law but are exempt from evidence requirements."],
        ),
        constraints=Constraints(
            format="json",
            tone="analytical",
            scope_registry_ids=[],
            no_conversational_filler=True,
            require_json_block=True,
            evidence_required=False,
        ),
    )
