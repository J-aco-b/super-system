from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Sequence

from .compat import RunnableLambda
from .firewall import LogicalFirewall
from .models import Constraints, Header, InterfaceProtocol, Payload
from .utils import clamp, dedupe_preserve_order, first_sentence


@dataclass
class MeshState:
    packets: Sequence[InterfaceProtocol]
    ranked_packets: List[InterfaceProtocol] = field(default_factory=list)
    citations: List[str] = field(default_factory=list)
    axioms: List[str] = field(default_factory=list)
    unresolved_queries: List[str] = field(default_factory=list)
    content_lines: List[str] = field(default_factory=list)
    final_content: str = ""
    primary_node: str = ""

    @property
    def constraints(self) -> Constraints:
        return self.ranked_packets[0].constraints if self.ranked_packets else self.packets[0].constraints

    @property
    def trace_id(self) -> str:
        return self.ranked_packets[0].header.trace_id if self.ranked_packets else self.packets[0].header.trace_id


class ConflictResolver:
    def invoke(self, packets: Sequence[InterfaceProtocol]) -> MeshState:
        if not packets:
            raise ValueError("Integrative Mesh requires at least one ascending packet")
        for packet in packets:
            LogicalFirewall.enforce_packet(packet)
        ranked_packets = sorted(packets, key=lambda packet: packet.header.confidence_rating, reverse=True)
        state = MeshState(packets=packets, ranked_packets=ranked_packets)
        state.primary_node = ranked_packets[0].header.origin_node.rsplit(".", 1)[0]
        return state


class MetabolicFilter:
    def invoke(self, state: MeshState) -> MeshState:
        citations: List[str] = []
        axioms: List[str] = []
        unresolved_queries: List[str] = []
        content_lines: List[str] = []
        for packet in state.ranked_packets:
            citations.extend(packet.payload.citations)
            axioms.extend(packet.payload.axioms)
            unresolved_queries.extend(packet.payload.unresolved_queries)
            content_lines.append(
                f"{packet.header.origin_node.rsplit('.', 1)[0]} ({packet.header.confidence_rating:.2f}): "
                f"{first_sentence(packet.payload.primary_content)}"
            )

        state.citations = dedupe_preserve_order(citations)
        state.axioms = dedupe_preserve_order(axioms)
        state.unresolved_queries = dedupe_preserve_order(unresolved_queries)
        state.content_lines = dedupe_preserve_order(content_lines)
        return state


class SynthesisEngine:
    def invoke(self, state: MeshState) -> MeshState:
        synthesis_lines = [
            f"primary_node={state.primary_node}",
            f"contributor_count={len(state.ranked_packets)}",
        ]
        synthesis_lines.extend(state.content_lines)
        state.final_content = "\n".join(synthesis_lines)
        return state


class FormatSkin:
    def invoke(self, state: MeshState) -> InterfaceProtocol:
        aggregate_confidence = clamp(
            sum(packet.header.confidence_rating for packet in state.ranked_packets) / len(state.ranked_packets),
            minimum=0.05,
            maximum=0.98,
        )
        final_content = self._apply_format(state)
        final_packet = InterfaceProtocol(
            header=Header(
                trace_id=state.trace_id,
                origin_node="M.4",
                target_node="USER",
                confidence_rating=aggregate_confidence,
                bus="mesh",
            ),
            payload=Payload(
                primary_content=final_content,
                citations=state.citations,
                axioms=state.axioms,
                unresolved_queries=state.unresolved_queries,
                diagnostics={"primary_node": state.primary_node},
            ),
            constraints=state.constraints.copy(
                deep=True,
                update={
                    "scope_registry_ids": [
                        packet.header.origin_node.rsplit(".", 1)[0] for packet in state.ranked_packets
                    ]
                },
            ),
        )
        LogicalFirewall.enforce_packet(final_packet)
        return final_packet

    def _apply_format(self, state: MeshState) -> str:
        requested_format = state.constraints.format
        if requested_format == "json":
            return json.dumps(
                {
                    "primary_node": state.primary_node,
                    "contributor_count": len(state.ranked_packets),
                    "contributions": state.content_lines,
                },
                indent=2,
            )
        if requested_format == "table":
            rows = ["| node | confidence | contribution |", "| --- | --- | --- |"]
            for packet in state.ranked_packets:
                rows.append(
                    "| {node} | {confidence:.2f} | {content} |".format(
                        node=packet.header.origin_node.rsplit(".", 1)[0],
                        confidence=packet.header.confidence_rating,
                        content=first_sentence(packet.payload.primary_content).replace("|", "/"),
                    )
                )
            return "\n".join(rows)
        if requested_format == "latex":
            items = "\n".join(
                "\\item {} ({:.2f}) {}".format(
                    packet.header.origin_node.rsplit(".", 1)[0],
                    packet.header.confidence_rating,
                    first_sentence(packet.payload.primary_content),
                )
                for packet in state.ranked_packets
            )
            return "\\begin{itemize}\n" + items + "\n\\end{itemize}"
        if requested_format == "plain":
            return state.final_content
        markdown_lines = ["## Integrative Mesh Output", "", f"Primary node: `{state.primary_node}`", ""]
        markdown_lines.extend(f"- {line}" for line in state.content_lines)
        return "\n".join(markdown_lines)


class IntegrativeMesh:
    def __init__(self) -> None:
        self.conflict_resolver = ConflictResolver()
        self.metabolic_filter = MetabolicFilter()
        self.synthesis_engine = SynthesisEngine()
        self.format_skin = FormatSkin()
        self.pipeline = (
            RunnableLambda(self.conflict_resolver.invoke)
            | RunnableLambda(self.metabolic_filter.invoke)
            | RunnableLambda(self.synthesis_engine.invoke)
            | RunnableLambda(self.format_skin.invoke)
        )

    def invoke(self, packets: Sequence[InterfaceProtocol]) -> InterfaceProtocol:
        return self.pipeline.invoke(list(packets))
