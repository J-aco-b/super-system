from __future__ import annotations

from typing import List

from .firewall import LogicalFirewall
from .models import InterfaceProtocol


class PacketBus:
    def __init__(self, expected_bus: str) -> None:
        self.expected_bus = expected_bus
        self._buffer: List[str] = []

    def push(self, packet: InterfaceProtocol) -> None:
        if packet.header.bus != self.expected_bus:
            raise ValueError(f"{self.expected_bus} bus cannot carry {packet.header.bus} packets")
        LogicalFirewall.enforce_formatting(packet)
        self._buffer.append(packet.to_json())

    def pop_all(self) -> List[InterfaceProtocol]:
        packets = [InterfaceProtocol.from_json(raw_json) for raw_json in self._buffer]
        self._buffer.clear()
        return packets


class TransportLayer:
    def __init__(self) -> None:
        self.descending_bus = PacketBus("descending")
        self.ascending_bus = PacketBus("ascending")
