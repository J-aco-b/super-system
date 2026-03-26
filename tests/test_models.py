from pydantic import ValidationError

from colonial_super_organism.firewall import FirewallLaw, FirewallViolation, LogicalFirewall
from colonial_super_organism.models import Constraints, Header, InterfaceProtocol, Payload, SpecialistProfile


def test_ascending_packets_require_evidence():
    try:
        InterfaceProtocol(
            header=Header(origin_node="S.1.F", target_node="M.1", confidence_rating=0.8, bus="ascending"),
            payload=Payload(primary_content="scope=test"),
            constraints=Constraints(),
        )
    except ValidationError:
        pass
    else:  # pragma: no cover - safety assertion
        raise AssertionError("ascending packets without evidence should fail validation")


def test_interface_protocol_json_round_trip():
    packet = InterfaceProtocol(
        header=Header(origin_node="A.4", target_node="S.1", confidence_rating=0.7, bus="descending"),
        payload=Payload(primary_content="analyze the control plane", task_tokens=["analyze the control plane"]),
        constraints=Constraints(scope_registry_ids=["S.1"]),
    )
    raw_json = packet.to_json()
    restored = InterfaceProtocol.from_json(raw_json)
    assert restored.header.target_node == "S.1"
    assert restored.payload.primary_content == "analyze the control plane"


def test_specificity_firewall_rejects_wrong_target():
    specialist = SpecialistProfile(
        node_id="S.1",
        name="Analysis Specialist",
        focus="analysis scope",
        keywords=["analysis", "scope"],
        axioms=["stay in scope"],
        mode="analysis",
        prompt="strict prompt",
    )
    packet = InterfaceProtocol(
        header=Header(origin_node="A.4", target_node="S.2", confidence_rating=0.7, bus="descending"),
        payload=Payload(primary_content="analysis scope", task_tokens=["analysis scope"]),
        constraints=Constraints(scope_registry_ids=["S.2"]),
    )
    try:
        LogicalFirewall.enforce_packet(packet, specialist=specialist)
    except FirewallViolation as exc:
        assert exc.law == FirewallLaw.SPECIFICITY
    else:  # pragma: no cover - safety assertion
        raise AssertionError("specificity firewall should reject a mis-targeted packet")
