# How Does This Work?

This document is a focused onboarding guide for engineers joining the `colonial-super-organism` project. It is based only on the approved file set and is intended to explain how the system works in practice, not to restate every implementation detail.

## Scope

Primary references used in this document:

- [README.md](/Users/jshpiler/Documents/super-system/README.md)
- [pyproject.toml](/Users/jshpiler/Documents/super-system/pyproject.toml)
- [colonial_super_organism/cli.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cli.py)
- [colonial_super_organism/layer0.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/layer0.py)
- [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py)
- [colonial_super_organism/apex.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/apex.py)
- [colonial_super_organism/specialist.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/specialist.py)
- [colonial_super_organism/mesh.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/mesh.py)
- [colonial_super_organism/models.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/models.py)
- [colonial_super_organism/firewall.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/firewall.py)
- [tests/test_cluster.py](/Users/jshpiler/Documents/super-system/tests/test_cluster.py)
- [tests/test_models.py](/Users/jshpiler/Documents/super-system/tests/test_models.py)

## 1. Project Purpose

At a high level, this project is an offline Python scaffold for a structured multi-agent system called a "Colonial Super-Organism." The system accepts a project brief or user request, routes work to a fixed set of specialists, enforces protocol rules on inter-agent packets, and synthesizes a final response for the user.

The implementation is intentionally architectural. It does not connect to external models or tools directly. Instead, it models the control flow, packet contracts, routing logic, synthesis logic, and validation boundaries that a fuller system could later plug into.

The purpose is best understood by combining:

- [README.md](/Users/jshpiler/Documents/super-system/README.md), which defines the intended topology and usage modes
- [colonial_super_organism/cli.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cli.py), which exposes those modes
- [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py), which executes the live workflow

## 2. High-Level Architecture

The system has two major phases:

- Layer 0, implemented in [colonial_super_organism/layer0.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/layer0.py)
- Live run, implemented across [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py), [colonial_super_organism/apex.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/apex.py), [colonial_super_organism/specialist.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/specialist.py), and [colonial_super_organism/mesh.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/mesh.py)

Conceptually:

1. Layer 0 turns a project brief into a blueprint of specialists and runs QA over that blueprint.
2. The live cluster takes a user request plus a blueprint.
3. Apex analyzes the request and emits descending packets addressed to relevant specialists.
4. Specialists receive, validate, transform, and return ascending packets.
5. Mesh ranks and synthesizes those ascending packets into one final packet for the user.

All of that is mediated by a shared packet protocol defined in [colonial_super_organism/models.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/models.py) and guarded by firewall checks in [colonial_super_organism/firewall.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/firewall.py).

## 3. The 22-Unit Topology and Layer 0 vs Live Run

The 22-unit topology is described in [README.md](/Users/jshpiler/Documents/super-system/README.md) and encoded directly in [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py).

### Live topology

[colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py) defines:

- `apex`: 4 units
- `specialists`: 12 units
- `mesh`: 4 units
- `transport`: 2 units
- `total`: 22 units

In implementation terms, the live cluster object is not instantiating 22 Python objects. Instead, it models those logical parts using a smaller set of classes:

- one `ApexOrchestrator`
- exactly three `SpecialistAgent` instances
- one `IntegrativeMesh`
- one `TransportLayer`

The "12 specialist units" come from the design idea that each of the 3 specialists effectively represents a 4-sub-unit specialist block. That interpretation is reinforced by [colonial_super_organism/specialist.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/specialist.py), where a specialist contains four stages: `Receptor`, `Engine`, `Auditor`, and `Encoder`.

### Layer 0 topology

[colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py) also defines a separate Layer 0 topology:

- `genesis`: 1 unit
- `qa`: 1 unit

Those correspond to the two main classes in [colonial_super_organism/layer0.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/layer0.py):

- `GenesisArchitect`
- `QASimulator`

### Difference between Layer 0 and live run

Layer 0 is preparatory and offline. It designs the specialist lineup and validates that lineup before use.

The live run is operational. It assumes a blueprint already exists, then uses that blueprint to process a specific user request and generate a final packet addressed to `USER`.

## 4. Entry Points and CLI Flow

The main user-facing interface is [colonial_super_organism/cli.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cli.py).

It exposes two subcommands:

- `layer0`
- `run`

### `layer0` command

The `layer0` command requires `--brief` and optionally writes:

- blueprint JSON via `--blueprint-out`
- QA report JSON via `--qa-out`

Its flow is:

1. Build a blueprint with `GenesisArchitect.generate(...)` from [colonial_super_organism/layer0.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/layer0.py)
2. Run QA with `QASimulator.run(...)` from [colonial_super_organism/layer0.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/layer0.py)
3. Optionally persist both outputs to disk
4. Print a JSON object containing both

### `run` command

The `run` command requires `--request` and accepts either:

- `--blueprint` pointing to a saved blueprint JSON file
- `--brief` to generate a blueprint on the fly

Its flow is:

1. Load or generate a `GenesisBlueprint`
2. Build a cluster with `ColonialSuperOrganismCluster.from_blueprint(...)` from [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py)
3. Execute `cluster.run(request)`
4. Print either the full trace or just the final packet

### Entry-point uncertainty

The approved list includes [colonial_super_organism/main.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/main.py), but the repository structure previously surfaced an executable package entry file named `__main__.py`, not `main.py`. The CLI flow itself is still clear because [colonial_super_organism/cli.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cli.py) contains the actual command handling logic.

## 5. End-to-End Execution Flow

This is the operational path a new engineer should keep in their head.

### A. Blueprint creation

In [colonial_super_organism/layer0.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/layer0.py), `GenesisArchitect.generate(...)` does four things:

1. `_scope_analyzer` splits the project brief into a small set of clauses
2. `_node_architect` creates specialist profiles from those clauses
3. `_boundary_auditor` removes overlapping keyword assignments across specialists
4. `_dna_compiler` injects axioms and a generated prompt for each specialist

The output is a `GenesisBlueprint` defined in [colonial_super_organism/models.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/models.py).

### B. Blueprint QA

Still in [colonial_super_organism/layer0.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/layer0.py), `QASimulator.run(...)` runs three families of checks:

- edge-case generation
- routing simulation
- logic stress test

This is important because the QA process does not only inspect data statically. It also exercises live cluster behavior and specialist behavior using the generated blueprint.

### C. Live request routing

In [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py), `run(...)` begins by sending the user request and specialist registry to `ApexOrchestrator.invoke(...)` in [colonial_super_organism/apex.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/apex.py).

`ApexOrchestrator` performs:

1. semantic cleanup of the raw request
2. task token extraction
3. specialist routing based on keyword and focus matching
4. formatting and tone constraint extraction
5. input firewall validation
6. creation of descending `InterfaceProtocol` packets

The result is a small set of descending packets, each targeted at a specific specialist node such as `S.1`.

### D. Specialist execution

Each routed specialist is run in parallel by [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py).

Each `SpecialistAgent` in [colonial_super_organism/specialist.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/specialist.py) runs a four-step pipeline:

1. `Receptor` validates inbound packet specificity and general packet integrity
2. `Engine` derives draft content, unresolved queries, and axiom usage
3. `Auditor` computes confidence
4. `Encoder` turns the draft into an ascending packet targeted at `M.1`

The specialist stage does not appear to perform external retrieval or deep reasoning. Instead, it constructs structured outputs from the routed request, matched keywords, and specialist profile configuration.

### E. Transport and synthesis

[colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py) pushes descending and ascending packets through transport buffers, then passes the ascending set to `IntegrativeMesh.invoke(...)` in [colonial_super_organism/mesh.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/mesh.py).

The mesh pipeline:

1. validates and ranks packets by confidence
2. collects citations, axioms, unresolved queries, and one-line contribution summaries
3. builds synthesized content
4. renders final output in the requested format
5. emits one final mesh packet addressed to `USER`

### F. Rejection path

If Apex or later stages raise a `FirewallViolation`, [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py) catches it and produces a rejection packet via `rejection_packet(...)` in [colonial_super_organism/firewall.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/firewall.py).

That means invalid requests fail into a protocol-compliant rejection response rather than crashing the whole run path.

## 6. Role of Each Approved Module

### [README.md](/Users/jshpiler/Documents/super-system/README.md)

Defines the project narrative, the 22-unit mental model, quick-start commands, and the intent behind optional LangChain compatibility.

### [pyproject.toml](/Users/jshpiler/Documents/super-system/pyproject.toml)

Defines packaging, Python version, base dependency on `pydantic`, optional `langchain-core`, and pytest configuration.

### [colonial_super_organism/cli.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cli.py)

Main command dispatcher. It is the clearest place to understand how a user moves between Layer 0 generation and live execution.

### [colonial_super_organism/layer0.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/layer0.py)

Owns blueprint generation and QA simulation. This file explains how specialists are invented from a brief and how the system tests its own configuration before use.

### [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py)

Owns the live runtime orchestration. It is the hub that links all major modules together.

### [colonial_super_organism/apex.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/apex.py)

Owns request preprocessing, routing, and constraint extraction. This is the "front door" of live execution.

### [colonial_super_organism/specialist.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/specialist.py)

Owns per-specialist processing. It is where a descending packet becomes a structured ascending response.

### [colonial_super_organism/mesh.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/mesh.py)

Owns aggregation and output formatting. This is the "last mile" that converts several specialist outputs into one user-facing result.

### [colonial_super_organism/models.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/models.py)

Defines the core data structures. If an engineer wants to know what the system considers valid state, this is the first implementation file to read.

### [colonial_super_organism/firewall.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/firewall.py)

Defines the policy layer: specificity, formatting, and evidence. It is the main guardrail module.

### [tests/test_cluster.py](/Users/jshpiler/Documents/super-system/tests/test_cluster.py)

Shows the intended happy-path expectations for both the live cluster and Layer 0 QA.

### [tests/test_models.py](/Users/jshpiler/Documents/super-system/tests/test_models.py)

Shows the most important low-level protocol guarantees: evidence requirements, JSON round-trip stability, and specificity rejection.

## 7. Packet/Data Model and Invariants

The packet contract lives in [colonial_super_organism/models.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/models.py).

### Core protocol objects

The central object is `InterfaceProtocol`, composed of:

- `Header`
- `Payload`
- `Constraints`

Together, those define what moves between components.

### Header

`Header` includes:

- packet and trace identifiers
- origin and target nodes
- confidence rating
- timestamp
- bus type

Important invariants:

- `origin_node` and `target_node` must be non-empty normalized strings
- `confidence_rating` must be between `0.0` and `1.0`
- the bus must be one of a fixed literal set such as `descending`, `ascending`, `mesh`, `genesis`, `qa`, or `rejection`

### Payload

`Payload` carries:

- `primary_content`
- `citations`
- `axioms`
- `unresolved_queries`
- `task_tokens`
- `registry_hints`
- `diagnostics`
- `attributes`

Important invariants:

- `primary_content` must be non-empty
- list-like string fields are normalized and cannot contain blanks
- several list fields are deduplicated while preserving order

### Constraints

`Constraints` captures output and protocol expectations, including:

- format
- tone
- optional word limit
- allowed registry scope
- whether conversational filler is forbidden
- whether JSON-block style discipline is required
- whether evidence is required

Important invariants:

- `tone` must be non-empty
- `word_limit`, when present, must be positive
- scope registry IDs cannot contain blank strings

### Interface-level invariant

`InterfaceProtocol` itself enforces one of the most important rules in the system:

- if `evidence_required` is true and the packet bus is `ascending` or `mesh`, then the payload must contain at least one citation or axiom

This means evidence is not just a convention. It is part of model validation.

### Specialist and blueprint models

[colonial_super_organism/models.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/models.py) also defines:

- `SpecialistProfile`
- `SpecialistDraft`
- `GenesisBlueprint`
- `QACaseResult`
- `QAReport`
- `RunTrace`

Important invariants here include:

- specialist node IDs must start with `S.`
- specialist names and focus text must be non-empty
- blueprint specialist IDs must be unique
- a blueprint must contain at least one specialist

## 8. Firewall Rules and Validation Logic

The enforcement layer lives in [colonial_super_organism/firewall.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/firewall.py).

It defines three laws:

- `SPECIFICITY`
- `FORMATTING`
- `EVIDENCE`

### Specificity

Specificity ensures packets are routed only to the correct specialist and remain within the allowed registry scope.

When a specialist receives a packet, `LogicalFirewall.enforce_specificity(...)` checks:

- packet target matches the specialist node ID
- if scope restrictions exist, the specialist is inside that scope

This protects against cross-specialist leakage or misrouting.

### Formatting

Formatting is broader than just presentation. In implementation, it includes:

- packet must survive JSON serialization and deserialization
- payload content must not begin with conversational filler if `no_conversational_filler` is enabled

This reflects a design preference for terse, machine-clean protocol traffic rather than chatty prose between components.

### Evidence

Evidence ensures that specialist and mesh packets carry some support. If citations are unavailable, axioms can satisfy the requirement.

This is enforced in two places:

- directly by `InterfaceProtocol` validation in [colonial_super_organism/models.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/models.py)
- by `LogicalFirewall.enforce_evidence(...)` in [colonial_super_organism/firewall.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/firewall.py)

### Rejection packet behavior

`rejection_packet(...)` in [colonial_super_organism/firewall.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/firewall.py) constructs a protocol-valid rejection response with:

- bus = `rejection`
- target = `USER`
- evidence requirement disabled
- one explanatory axiom

That keeps failures inside the same envelope format as successful responses.

## 9. How Specialist Outputs Are Synthesized

Synthesis is implemented in [colonial_super_organism/mesh.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/mesh.py).

### Step 1: Resolve conflicts and rank

`ConflictResolver` validates every incoming ascending packet and sorts them by confidence. The highest-confidence packet determines the primary node and also supplies the base constraints for the final response.

### Step 2: Aggregate evidence and issues

`MetabolicFilter` collects and deduplicates:

- citations
- axioms
- unresolved queries
- one-line contribution summaries

This means synthesis is less about semantic merging and more about structured ranking plus aggregation.

### Step 3: Build synthesized content

`SynthesisEngine` produces a concise internal representation that includes:

- primary node
- contributor count
- each contribution line

### Step 4: Render in requested format

`FormatSkin` converts the synthesized state into one of several output formats driven by `Constraints.format`:

- `json`
- `table`
- `latex`
- `plain`
- default `markdown`

It also computes aggregate confidence as the mean of specialist confidence ratings, clamped into a bounded range.

### What synthesis does not do

Based on [colonial_super_organism/mesh.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/mesh.py), synthesis does not appear to perform deep contradiction resolution, semantic reconciliation, or reasoning over citations. It mostly ranks, summarizes, and reformats specialist outputs.

## 10. Dependencies and Optional LangChain Compatibility

Dependency setup is defined in [pyproject.toml](/Users/jshpiler/Documents/super-system/pyproject.toml) and described in [README.md](/Users/jshpiler/Documents/super-system/README.md).

### Required dependency

The only required runtime dependency is:

- `pydantic>=1.10,<2`

That makes sense because the project relies heavily on Pydantic model validation for protocol correctness.

### Optional dependency

Optional support exists for:

- `langchain-core>=0.3,<1`

Although the implementation detail of the compatibility layer is not covered here, the approved sources clearly indicate the design intent:

- the system is built around LangChain-style runnable pipelines
- if LangChain support is installed, the project can use that style directly
- otherwise it still runs in offline mode

From an onboarding perspective, the important point is that the project architecture is runnable-pipeline oriented even when external LangChain support is absent.

## 11. How Tests Reveal Expected Behavior

The tests are small but informative.

### [tests/test_cluster.py](/Users/jshpiler/Documents/super-system/tests/test_cluster.py)

This file demonstrates the core happy path:

- a generated blueprint should produce exactly 3 specialists
- the cluster should emit at least one descending packet and at least one ascending packet
- the final packet should come from the mesh stage
- the final target should be `USER`
- the final result should satisfy the evidence requirement

It also shows that Layer 0 QA is expected to pass for a reasonable brief and that QA recommendations may explicitly say the specialists are safe to deploy.

### [tests/test_models.py](/Users/jshpiler/Documents/super-system/tests/test_models.py)

This file reveals three foundational guarantees:

1. Ascending packets without evidence should fail validation.
2. Protocol packets should survive JSON round-trip encoding.
3. Mis-targeted packets should be rejected under the specificity law.

These tests are especially useful because they show what is considered non-negotiable behavior rather than optional implementation detail.

## 12. Assumptions, Edge Cases, and Limitations

### Assumptions

- The standard live topology requires exactly 3 specialists, as enforced by [colonial_super_organism/cluster.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cluster.py).
- Specialist routing is lexical and profile-driven, not model-driven.
- Evidence can be satisfied by axioms even when there are no citations.
- Output format and tone are inferred from plain text in the user request, not from a separate schema or strict parser.

### Edge cases handled explicitly

- Empty or non-routable requests can trigger firewall rejection in [colonial_super_organism/apex.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/apex.py).
- Conflicting word-limit instructions in a request can trigger a formatting firewall violation in [colonial_super_organism/apex.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/apex.py).
- Mis-targeted specialist packets are rejected by [colonial_super_organism/firewall.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/firewall.py).
- Evidence-free ascending or mesh packets are invalid per [colonial_super_organism/models.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/models.py).

### Practical limitations

- The live cluster uses fixed topology assumptions and does not seem designed for arbitrary specialist counts.
- Routing is based on keyword overlap and focus text, so it may be brittle for subtle or ambiguous requests.
- Specialist output generation is heuristic and template-like; it does not appear to consult external sources or tools.
- Mesh synthesis is mostly aggregation and formatting rather than true conflict resolution.
- QA is valuable but narrow; the current tests do not cover many failure modes, serialization edge cases, or complex formatting scenarios.

## 13. Clearly Labeled Uncertainties

### Uncertainty: entry file naming

The approved file list includes [colonial_super_organism/main.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/main.py), but the repository structure previously surfaced `__main__.py` as the package entry file. Because this document stayed within the approved analysis set for detailed reading, [colonial_super_organism/cli.py](/Users/jshpiler/Documents/super-system/colonial_super_organism/cli.py) is treated as the authoritative source for CLI behavior.

### Uncertainty: LangChain fallback mechanics

[README.md](/Users/jshpiler/Documents/super-system/README.md) and [pyproject.toml](/Users/jshpiler/Documents/super-system/pyproject.toml) make the optional compatibility story clear, but the exact runtime fallback mechanics are outside the approved files used for detailed analysis here. The architectural conclusion is reliable; the lower-level implementation path is intentionally not expanded beyond what those approved sources support.

### Uncertainty: semantic ambition versus current implementation

The project framing suggests a rich multi-agent architecture, but the current approved implementation reads as a deterministic scaffold rather than a production-grade agent system. That is not necessarily a flaw, but new engineers should understand that the code currently models the shape and guarantees of the system more than it models deep autonomous intelligence.
