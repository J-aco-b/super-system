from colonial_super_organism.cluster import ColonialSuperOrganismCluster
from colonial_super_organism.layer0 import GenesisArchitect, QASimulator


def test_cluster_runs_standard_22_unit_flow():
    blueprint = GenesisArchitect().generate(
        "Analyze deployment readiness, validate weak points, and format the final response cleanly."
    )
    cluster = ColonialSuperOrganismCluster.from_blueprint(blueprint)
    trace = cluster.run("Analyze the rollout, validate the risks, and return markdown.")

    assert len(trace.descending_packets) >= 1
    assert len(trace.ascending_packets) >= 1
    assert trace.final_packet.header.bus == "mesh"
    assert trace.final_packet.header.target_node == "USER"
    assert trace.final_packet.has_evidence


def test_layer0_generation_and_qa_pass():
    blueprint = GenesisArchitect().generate(
        "Map release constraints, test governance integrity, and present the outcome for review."
    )
    report = QASimulator().run(blueprint)

    assert len(blueprint.specialists) == 3
    assert report.overall_passed is True
    assert any("safe to deploy" in recommendation.lower() for recommendation in report.recommendations)
