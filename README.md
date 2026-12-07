# kg-sandbox

A hands-on sandbox for building a small knowledge graph from start to finish on **public data**. It covers:
- RDF and OWL ontology modeling
- SHACL validation and SPARQL
- property graphs with Neo4j and Cypher
- entity resolution
- LLM extraction guided by an ontology

**Domain: enterprise data governance.** Which organizations and systems hold which categories of data, for what purpose, and shared with which third parties. It reuses W3C vocabularies such as DCAT, DPV and PROV-O.

## Labs

| # | Topic | Folder |
|---|---|---|
| 1 | RDF, RDFS, Turtle, rdflib | `labs/01_rdf` |
| 2 | OWL ontology design, competency questions, reasoning | `labs/02_owl` |
| 3 | SPARQL and SHACL validation | `labs/03_sparql_shacl` |
| 4 | Neo4j, Cypher, RDF ↔ LPG (n10s), query tuning | `labs/04_neo4j` |
| 5 | Entity resolution: blocking, Fellegi-Sunter (Splink), clustering, metrics | `labs/05_entity_resolution` |
| 6 | Ontology-guided LLM extraction with SHACL feedback | `labs/06_extraction` |
| 7 | End-to-end pipeline and write-up | `labs/07_pipeline` |

## Setup

Requires [uv](https://docs.astral.sh/uv/). Everything runs in a project-local virtual environment (`.venv`), isolated from the system Python.

```bash
uv sync          # create .venv and install the locked dependencies
uv run python labs/01_rdf/<script>.py
```

Dependencies are added lab by lab with `uv add <package>`.

## Data

Only public data is used. Raw downloads go in `data/raw/` and are not committed; each lab documents where its data comes from.

## License

MIT
