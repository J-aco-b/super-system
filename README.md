# Colonial Super-Organism

An offline Python scaffold for the 22-unit Colonial Super-Organism architecture described in the attached log.

The live cluster is modeled as:

- `4` Apex units
- `3` Specialists x `4` sub-units each
- `4` Integrative Mesh units
- `2` Transport buses

That yields the standard `22-unit` live colony. Layer 0 stays offline and adds:

- `G.1` Genesis Architect
- `G.2` QA Simulator

The project is built around LangChain-style runnables. If `langchain-core` is installed, the code uses it automatically. Otherwise it falls back to a tiny local compatibility layer so the scaffold still runs offline.

## Quick Start

Generate a Layer 0 blueprint and QA report:

```bash
python -m colonial_super_organism layer0 \
  --brief "Design, verify, and present a release governance workflow." \
  --blueprint-out blueprint.json \
  --qa-out qa_report.json
```

Run a live 22-unit cluster from a project brief and user request:

```bash
python -m colonial_super_organism run \
  --brief "Design, verify, and present a release governance workflow." \
  --request "Analyze the rollout plan, validate the weak points, and return markdown." \
  --trace
```

Install real LangChain support later if you want:

```bash
pip install .[langchain]
```
