from __future__ import annotations

from typing import List

from .firewall import FirewallLaw, FirewallViolation
from .models import (
    Constraints,
    GenesisBlueprint,
    Header,
    InterfaceProtocol,
    Payload,
    QACaseResult,
    QAReport,
    SpecialistProfile,
)
from .utils import dedupe_preserve_order, extract_significant_words, normalize_text, split_task_tokens


DEFAULT_MODE_CATALOG = [
    ("analysis", "Analysis Specialist"),
    ("validation", "Validation Specialist"),
    ("formatting", "Formatting Specialist"),
]

MODE_KEYWORDS = {
    "analysis": ["analyze", "map", "decompose"],
    "validation": ["validate", "verify", "audit"],
    "formatting": ["format", "markdown", "json", "table", "latex"],
}


class GenesisArchitect:
    def generate(self, project_brief: str, target_specialists: int = 3) -> GenesisBlueprint:
        scope_map = self._scope_analyzer(project_brief)
        raw_specialists = self._node_architect(scope_map, target_specialists=target_specialists)
        audited_specialists = self._boundary_auditor(raw_specialists)
        compiled_specialists = self._dna_compiler(audited_specialists)
        return GenesisBlueprint(project_brief=project_brief, specialists=compiled_specialists)

    def _scope_analyzer(self, project_brief: str) -> List[str]:
        clauses = split_task_tokens(project_brief)
        return clauses[:3]

    def _node_architect(self, clauses: List[str], target_specialists: int) -> List[SpecialistProfile]:
        specialists: List[SpecialistProfile] = []
        for index in range(target_specialists):
            clause = clauses[index] if index < len(clauses) else ""
            mode, default_name = DEFAULT_MODE_CATALOG[index % len(DEFAULT_MODE_CATALOG)]
            focus = normalize_text(clause).rstrip(". ") if clause else f"{mode} responsibility for {normalize_text(' '.join(clauses)).rstrip('. ')}"
            keywords = dedupe_preserve_order(extract_significant_words(focus, limit=6) + MODE_KEYWORDS[mode])[:6]
            specialists.append(
                SpecialistProfile(
                    node_id=f"S.{index + 1}",
                    name=default_name,
                    focus=focus,
                    keywords=keywords,
                    axioms=[],
                    mode=mode,
                    prompt="",
                )
            )
        return specialists

    def _boundary_auditor(self, specialists: List[SpecialistProfile]) -> List[SpecialistProfile]:
        audited: List[SpecialistProfile] = []
        reserved_keywords = set()
        for specialist in specialists:
            unique_keywords = [keyword for keyword in specialist.keywords if keyword not in reserved_keywords]
            if not unique_keywords:
                unique_keywords = extract_significant_words(f"{specialist.focus} {specialist.mode}", limit=4)
            reserved_keywords.update(unique_keywords)
            audited.append(
                specialist.copy(
                    update={
                        "keywords": dedupe_preserve_order(unique_keywords),
                    }
                )
            )
        return audited

    def _dna_compiler(self, specialists: List[SpecialistProfile]) -> List[SpecialistProfile]:
        compiled: List[SpecialistProfile] = []
        for specialist in specialists:
            specialist_axioms = [
                "Operate only within the assigned registry scope.",
                "Return only interface-protocol JSON through the transport layer.",
                "Include at least one explicit axiom whenever citations are unavailable.",
            ]
            if specialist.mode == "validation":
                specialist_axioms.append("Challenge unsupported claims before certifying them.")
            elif specialist.mode == "formatting":
                specialist_axioms.append("Do not introduce new claims while improving structure.")
            else:
                specialist_axioms.append("Prefer atomic decomposition over blended conclusions.")

            prompt = (
                f"You are {specialist.node_id} {specialist.name}. "
                f"Focus: {specialist.focus}. "
                f"Keywords: {', '.join(specialist.keywords)}. "
                "Honor the specificity, formatting, and evidence firewall laws."
            )
            compiled.append(
                specialist.copy(
                    update={
                        "axioms": dedupe_preserve_order(specialist_axioms),
                        "prompt": prompt,
                    }
                )
            )
        return compiled


class QASimulator:
    def run(self, blueprint: GenesisBlueprint) -> QAReport:
        cases: List[QACaseResult] = []
        cases.extend(self._edge_case_generator(blueprint))
        cases.extend(self._routing_simulation(blueprint))
        cases.extend(self._logic_stress_test(blueprint))
        recommendations = self._diagnostic_report(blueprint, cases)
        return QAReport(
            project_brief=blueprint.project_brief,
            overall_passed=all(case.passed for case in cases),
            cases=cases,
            recommendations=recommendations,
        )

    def _edge_case_generator(self, blueprint: GenesisBlueprint) -> List[QACaseResult]:
        cases: List[QACaseResult] = []
        for specialist in blueprint.specialists:
            packet = InterfaceProtocol(
                header=Header(
                    origin_node="A.4",
                    target_node=specialist.node_id,
                    confidence_rating=0.8,
                    bus="descending",
                ),
                payload=Payload(
                    primary_content=specialist.focus,
                    task_tokens=[specialist.focus],
                    registry_hints=[specialist.node_id],
                ),
                constraints=Constraints(scope_registry_ids=[specialist.node_id], evidence_required=True),
            )
            cases.append(
                QACaseResult(
                    name="edge_case_generation",
                    passed=bool(packet.payload.task_tokens),
                    detail="Constructed a strict descending packet for specialist stress tests.",
                    specialist_id=specialist.node_id,
                )
            )
        return cases

    def _routing_simulation(self, blueprint: GenesisBlueprint) -> List[QACaseResult]:
        from .cluster import ColonialSuperOrganismCluster

        cluster = ColonialSuperOrganismCluster.from_blueprint(blueprint)
        routing_request = ". ".join(specialist.focus for specialist in blueprint.specialists)
        trace = cluster.run(routing_request)
        passed = len(trace.descending_packets) >= 1 and trace.final_packet.header.bus != "rejection"
        return [
            QACaseResult(
                name="routing_simulation",
                passed=passed,
                detail=f"Routed {len(trace.descending_packets)} descending packets through the live colony.",
            )
        ]

    def _logic_stress_test(self, blueprint: GenesisBlueprint) -> List[QACaseResult]:
        from .specialist import SpecialistAgent

        cases: List[QACaseResult] = []
        agents = [SpecialistAgent(specialist) for specialist in blueprint.specialists]
        for specialist, agent in zip(blueprint.specialists, agents):
            valid_packet = InterfaceProtocol(
                header=Header(
                    origin_node="A.4",
                    target_node=specialist.node_id,
                    confidence_rating=0.8,
                    bus="descending",
                ),
                payload=Payload(
                    primary_content=specialist.focus,
                    task_tokens=split_task_tokens(specialist.focus),
                    registry_hints=[specialist.node_id],
                ),
                constraints=Constraints(scope_registry_ids=[specialist.node_id], evidence_required=True),
            )
            result = agent.invoke(valid_packet)
            passed = result.header.bus == "ascending" and result.has_evidence and result.header.target_node == "M.1"
            cases.append(
                QACaseResult(
                    name="logic_stress_test",
                    passed=passed,
                    detail="Specialist returned an evidence-bearing ascending packet.",
                    specialist_id=specialist.node_id,
                )
            )

            wrong_target = valid_packet.copy(deep=True)
            wrong_target.header.target_node = "S.999"
            try:
                agent.invoke(wrong_target)
                wrong_target_passed = False
                detail = "Specificity firewall failed to reject a mis-targeted packet."
            except FirewallViolation as exc:
                wrong_target_passed = exc.law == FirewallLaw.SPECIFICITY
                detail = "Specificity firewall rejected a mis-targeted packet as expected."
            cases.append(
                QACaseResult(
                    name="specificity_firewall",
                    passed=wrong_target_passed,
                    detail=detail,
                    specialist_id=specialist.node_id,
                )
            )
        return cases

    def _diagnostic_report(self, blueprint: GenesisBlueprint, cases: List[QACaseResult]) -> List[str]:
        recommendations: List[str] = []
        all_passed = all(case.passed for case in cases)
        if not all_passed:
            recommendations.append("Revisit any failing Specialist prompts before deploying the live colony.")
        for specialist in blueprint.specialists:
            if len(specialist.keywords) < 2:
                recommendations.append(
                    f"{specialist.node_id} has a narrow keyword signature; add more scope language for stronger routing."
                )
        if all_passed:
            recommendations.append("Layer 0 QA passed. The generated specialists are structurally safe to deploy.")
        return dedupe_preserve_order(recommendations)
