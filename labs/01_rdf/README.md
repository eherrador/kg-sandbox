# Lab 1 — RDF, RDFS, Turtle and rdflib

**Goal:** understand the RDF data model well enough to explain, with a running example, what a triple is, why IRIs matter for integration, and what RDFS does (and does not) give you.

**Read first:** W3C [RDF 1.1 Primer](https://www.w3.org/TR/rdf11-primer/) (sections 2–5) and skim [RDF Schema 1.1](https://www.w3.org/TR/rdf-schema/) (classes, `subClassOf`, `domain`, `range`).

## Files

| File | What it is |
|---|---|
| `schema.ttl` | A minimal RDFS vocabulary: Organization, ThirdParty, System, DataCategory (+ subclasses), Purpose and their properties |
| `data.ttl` | Source A, an internal data inventory: 3 fictional companies, 6 systems, 5 data categories, 5 purposes |
| `source_vendor_register.ttl` | Source B, a vendor risk register written by another team, partly reusing the same IRIs |
| `explore.py` | The guided walkthrough, in 8 steps |

All companies are fictional and all IRIs live under `example.org` / `example.net`.

## Run

```bash
uv run python labs/01_rdf/explore.py
```

Outputs (N-Triples, JSON-LD, Turtle, TriG) go to `labs/01_rdf/out/`, which is git-ignored.

## The 8 steps

1. **Load Turtle.** A graph is a *set* of triples; `;` and `,` are only shorthand.
2. **Node kinds.** IRI (global identity), literal (typed `xsd:gYear` or language-tagged `@en`/`@es`), blank node (local address with no global name).
3. **SPARQL.** A basic graph pattern is a join over shared variables.
4. **RDFS is not automatic.** Asking for `ex:PersonalDataCategory` misses instances of its subclass until you infer, or use the property path `a/rdfs:subClassOf*`.
5. **RDFS inference by hand.** Four entailment rules (rdfs2, rdfs3, rdfs9, rdfs11) as SPARQL `CONSTRUCT`, iterated to a fixpoint. `id:NimbusCloud` is never typed, yet it ends up as a ThirdParty and an Organization. **The trap:** domain and range *infer*, they do not *validate*: a third party that "processes" data silently becomes a System.
6. **Integration.** Merging source B is just a union of triples. The shared IRI for Nimbus Cloud joins for free; Pixel Ads has a different IRI in each source and does not join.
7. **Named graphs.** A `Dataset` keeps each source in its own graph, so you can ask *who said what* (provenance).
8. **Serialization.** The same triples in N-Triples, JSON-LD, Turtle and TriG.

## Exercises (do these yourself)

1. **Predict before you run.** Before step 5, write down how many triples inference will add and which new `rdf:type` statements you expect. Compare.
2. **Extend the data.** Add a fourth company with two systems, a new data category `id:Geolocation` (personal) and a new third party. Make sure your new triples join with existing nodes (reuse IRIs where appropriate).
3. **Fix the Pixel Ads join.** Add one triple to `source_vendor_register.ttl` linking `vr:00042` to `id:PixelAds` with `owl:sameAs`. Does step 6 now return the risk tier? Why not? (Hint: rdflib does not reason over `owl:sameAs`. Write the query, or a fifth rule, that makes it work.)
4. **Write three queries:**
   - systems that process a *sensitive* category and are hosted by a third party
   - organizations that share data with a vendor whose risk tier is `high` (after exercise 3)
   - per organization, the number of distinct data categories it handles (`GROUP BY` + `COUNT(DISTINCT ...)`)
5. **Blank nodes.** Parse `data.ttl` twice into the same graph. How many address nodes do you get, and why? What does that tell you about using blank nodes for things you need to merge across sources?
6. **Look at the outputs.** Open `out/inferred.nt` and `out/inferred.jsonld`. Which one would you hand to a web developer, and which one to `sort | uniq`?

## You should be able to answer

- **What is a triple?** Subject–predicate–object, where subject and predicate are IRIs (the subject may be a blank node), and the object is an IRI, a blank node or a literal. A graph is a set of them.
- **How does RDF differ from a relational table?** There is no fixed schema per row; every fact is an edge. Adding a new attribute or relationship is just another triple, with no `ALTER TABLE`. Identity is global (IRIs), not local to a table's primary key, and the schema (RDFS/OWL) is itself data in the same graph.
- **What happens to a "join" across two sources when both use the same IRI?** There is nothing to join: loading both is a set union, and the shared node connects them (step 6). When they use *different* IRIs for the same thing, you are back to entity resolution and need an explicit link (`owl:sameAs`, or a mapping), which is step 6's Pixel Ads case and Lab 5.

Follow-up questions worth having an answer for: *RDFS domain/range vs. constraints* (step 5's trap → SHACL); *why not blank nodes everywhere* (exercise 5); *named graphs for provenance and access control* (step 7).
