"""Shared helpers for Lab 2: load the ontology, its imports and the data; reason."""

import time
from pathlib import Path

import owlrl
from rdflib import OWL, RDF, Graph, Namespace, URIRef
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
ONTOLOGY = ROOT / "ontology"

GOV = Namespace("https://example.org/kg/gov#")
ID = Namespace("https://example.org/kg/id/")
DPV = Namespace("https://w3id.org/dpv/owl#")
PD = Namespace("https://w3id.org/dpv/pd/owl#")
ERR = Namespace("http://www.daml.org/2002/03/agents/agent-ont#")  # owlrl's error vocabulary

PREFIXES = {"gov": GOV, "id": ID, "dpv": DPV, "pd": PD}
SHORT = {str(ns): f"{p}:" for p, ns in PREFIXES.items()}


def load() -> Graph:
    """Ontology + import modules + instance data, with no inference."""
    g = Graph()
    for path in [
        ONTOLOGY / "governance.ttl",
        ONTOLOGY / "imports" / "dpv-subset.ttl",
        ONTOLOGY / "imports" / "dcat-subset.ttl",
        HERE / "data.ttl",
    ]:
        g.parse(path, format="turtle")
    for p, ns in PREFIXES.items():
        g.bind(p, ns)
    return g


def reason(g: Graph) -> tuple[Graph, list[str], float]:
    """Run the OWL 2 RL rules to a fixpoint on a copy of g.

    Returns the closure, the inconsistency messages owlrl found, and the time.
    owlrl does not stop on an inconsistency: it records it and goes on.
    """
    closure = Graph() + g
    for p, ns in PREFIXES.items():
        closure.bind(p, ns)
    expand_all_different(closure)
    start = time.perf_counter()
    owlrl.DeductiveClosure(
        owlrl.OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False
    ).expand(closure)
    seconds = time.perf_counter() - start
    errors = sorted(str(m) for m in closure.objects(None, ERR.error))
    return closure, errors, seconds


def expand_all_different(g: Graph) -> None:
    """Rewrite each owl:AllDifferent as pairwise owl:differentFrom.

    Workaround for an off-by-one in owlrl 7.6.2 (rules eq-diff2/eq-diff3 loop
    with range(i + 1, len(members) - 1)), which never compares against the last
    member of the list: in (Low Medium High), Low = High goes unreported.
    The pairwise form is checked by rule eq-diff1, which works.
    """
    for node in list(g.subjects(RDF.type, OWL.AllDifferent)):
        for lst in list(g.objects(node, OWL.members)) + list(g.objects(node, OWL.distinctMembers)):
            members = list(Collection(g, lst))
            for i, a in enumerate(members):
                for b in members[i + 1:]:
                    g.add((a, OWL.differentFrom, b))


def short(term) -> str:
    text = str(term)
    for ns, prefix in SHORT.items():
        if isinstance(term, URIRef) and text.startswith(ns):
            return prefix + text[len(ns):]
    return text


def instances(g: Graph, cls: URIRef) -> list[str]:
    """Named members of a class (blank nodes skipped)."""
    return sorted(short(s) for s in g.subjects(RDF.type, cls) if isinstance(s, URIRef))


def query(g: Graph, sparql: str):
    return [[short(v) for v in row] for row in g.query(sparql, initNs=PREFIXES)]
