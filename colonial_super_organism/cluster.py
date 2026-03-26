from __future__ import annotations

from typing import Iterable, List, Sequence
from uuid import uuid4

from .apex import ApexOrchestrator
from .compat import RunnableLambda, RunnableParallel
from .firewall import FirewallViolation, rejection_packet
from .mesh import IntegrativeMesh
from .models import GenesisBlueprint, RunTrace, SpecialistProfile
from .specialist import SpecialistAgent
from .transport import TransportLayer


class ColonialSuperOrganismCluster:
    LIVE_CLUSTER_UNITS = {
        "apex": 4,
        "specialists": 12,
        "mesh": 4,
        "transport": 2,
        "total": 22,
    }

    LAYER0_UNITS = {
        "genesis": 1,
        "qa": 1,
    }

    def __init__(self, specialists: Sequence[SpecialistProfile | SpecialistAgent]) -> None:
        if len(specialists) != 3:
            raise ValueError("the standard live colony requires exactly 3 specialists to preserve the 22-unit topology")

        self.specialists: List[SpecialistAgent] = [
            specialist if isinstance(specialist, SpecialistAgent) else SpecialistAgent(specialist)
            for specialist in specialists
        ]
        self.apex = ApexOrchestrator()
        self.mesh = IntegrativeMesh()
        self.transport = TransportLayer()
        self.last_trace: RunTrace | None = None

    @classmethod
    def from_blueprint(cls, blueprint: GenesisBlueprint) -> "ColonialSuperOrganismCluster":
        return cls(blueprint.specialists)

    def topology(self) -> dict:
        return {
            "live_cluster": self.LIVE_CLUSTER_UNITS,
            "layer0": self.LAYER0_UNITS,
        }

    def run(self, user_request: str) -> RunTrace:
        try:
            descending_packets = self.apex.invoke(user_request, [agent.profile for agent in self.specialists])
            for packet in descending_packets:
                self.transport.descending_bus.push(packet)

            descending_queue = self.transport.descending_bus.pop_all()
            packet_map = {packet.header.target_node: packet for packet in descending_queue}
            parallel = RunnableParallel(
                {
                    agent.profile.node_id: RunnableLambda(
                        lambda packet_lookup, agent=agent: agent.invoke(packet_lookup[agent.profile.node_id])
                    )
                    for agent in self.specialists
                    if agent.profile.node_id in packet_map
                }
            )
            ascending_lookup = parallel.invoke(packet_map)
            ascending_packets = list(ascending_lookup.values())
            for packet in ascending_packets:
                self.transport.ascending_bus.push(packet)

            final_packet = self.mesh.invoke(self.transport.ascending_bus.pop_all())
        except FirewallViolation as exc:
            trace_id = getattr(self.last_trace.final_packet.header, "trace_id", str(uuid4())) if self.last_trace else str(uuid4())
            final_packet = rejection_packet(trace_id=trace_id, message=str(exc))
            descending_packets = []
            ascending_packets = []

        trace = RunTrace(
            user_request=user_request,
            descending_packets=descending_packets,
            ascending_packets=ascending_packets,
            final_packet=final_packet,
        )
        self.last_trace = trace
        return trace

    def invoke(self, user_request: str):
        return self.run(user_request).final_packet
