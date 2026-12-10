"""Lab 2 — cross-check the owlrl results with HermiT, a complete OWL 2 DL reasoner.

Run (needs Java; Protégé's bundled JRE works):
    set JAVA_EXE=<Protégé folder>\\jre\\bin\\java.exe       (Windows cmd)
    $env:JAVA_EXE = "<Protégé folder>\\jre\\bin\\java.exe"  (PowerShell)
    uv run python labs/02_owl/hermit_check.py

owlready2 ships HermiT and calls it through Java. The graph (ontology +
imports + data) is merged with rdflib first, so no import resolution is needed.
"""

import os
import shutil
import tempfile
from pathlib import Path

import owlready2 as owr
from rdflib import OWL, RDF, BNode, Graph, URIRef
from rdflib.collection import Collection

from common import GOV, ID, PD, load, reason

java = os.environ.get("JAVA_EXE") or shutil.which("java")
if not java:
    raise SystemExit("Java not found: set JAVA_EXE to a java executable (Protégé's jre\\bin\\java.exe works).")
owr.JAVA_EXE = java

TMP = Path(tempfile.mkdtemp(prefix="hermit_"))
PROBE = "https://example.org/kg/probe#"


def to_world(g: Graph):
    """Serialize an rdflib graph as RDF/XML and load it into a fresh owlready2 world."""
    g = Graph() + g
    g.remove((None, OWL.imports, None))
    path = TMP / f"onto_{id(g)}.owl"
    g.serialize(path, format="xml")
    world = owr.World()
    with open(path, "rb") as f:  # a file object: owlready2 mangles file:///C:/ URIs
        onto = world.get_ontology("https://example.org/kg/merged").load(fileobj=f)
    return world, onto


def run_hermit(world) -> str | None:
    """Return None if consistent, else HermiT's complaint."""
    try:
        with world.get_ontology(PROBE):
            owr.sync_reasoner_hermit(world, infer_property_values=True, debug=0)
        return None
    except owr.OwlReadyInconsistentOntologyError as e:
        return f"INCONSISTENT ({type(e).__name__})"


def members(world, iri: str) -> list[str]:
    cls = world[iri]
    return sorted(short(x.iri) for x in cls.instances()) if cls else []


def short(iri: str) -> str:
    for ns, p in [(str(GOV), "gov:"), (str(ID), "id:"), (str(PD), "pd:"), ("https://w3id.org/dpv/owl#", "dpv:")]:
        if iri.startswith(ns):
            return p + iri[len(ns):]
    return iri


def step(title: str) -> None:
    print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")


base = load()
DEFINED = ["SensitiveDataAsset", "SensitiveSystem", "ExternallyHostedSystem",
           "SensitiveDataAtThirdParty", "HighRiskRecipient", "DataSeller"]

# --------------------------------------------------------------------------
step("1. Consistency, and the same classification as owlrl?")
# Two probe classes to ask entailment questions: "governed by some policy",
# and "NOT externally hosted" (the open-world question from demo 5).
probe = Graph() + base
has_policy, not_external = URIRef(PROBE + "HasSomePolicy"), URIRef(PROBE + "NotExternallyHosted")
r, c = BNode(), BNode()
probe.add((has_policy, RDF.type, OWL.Class))
probe.add((has_policy, OWL.equivalentClass, r))
probe.add((r, RDF.type, OWL.Restriction))
probe.add((r, OWL.onProperty, GOV.governedBy))
probe.add((r, OWL.someValuesFrom, GOV.Policy))
probe.add((not_external, RDF.type, OWL.Class))
probe.add((not_external, OWL.equivalentClass, c))
probe.add((c, RDF.type, OWL.Class))
probe.add((c, OWL.complementOf, GOV.ExternallyHostedSystem))

world, onto = to_world(probe)
print("HermiT:", run_hermit(world) or "consistent")
owlrl_closed, _, _ = reason(base)
agree = True
for name in DEFINED:
    h = members(world, GOV + name)
    o = sorted(short(str(s)) for s in owlrl_closed.subjects(RDF.type, GOV[name]) if isinstance(s, URIRef))
    agree &= h == o
    print(f"  gov:{name:<27} HermiT {h}  {'= owlrl' if h == o else '!= owlrl ' + str(o)}")
print("HermiT and owlrl agree on every defined class:", agree)

step("2. TBox classification (what a rule reasoner does not give you)")
for name in ["SensitiveDataAtThirdParty", "HighRiskRecipient", "DataSeller"]:
    parents = sorted(short(p.iri) for p in world[GOV + name].is_a if hasattr(p, "iri"))
    print(f"  gov:{name} is now under {parents}")

step("3. Open world, as entailments")
print("  entailed 'governed by some Policy' (asserted policy or not):", members(world, PROBE + "HasSomePolicy"))
systems = set(members(world, GOV + "System"))
print("  systems entailed NOT externally hosted:",
      sorted(systems & set(members(world, PROBE + "NotExternallyHosted"))) or "none")
print("  -> AlderCustomers has no asserted policy, yet HermiT entails it has one.")
print("     CedarCore is neither proven external nor proven internal. (Everything")
print("     that is not a System IS entailed not externally hosted, by disjointness.)")

# --------------------------------------------------------------------------
SCENARIOS = [
    ("Demo 6: + id:CedarFraud gov:operatedBy id:AlderRetail", (ID.CedarFraud, GOV.operatedBy, ID.AlderRetail)),
    ("Demo 7: + id:PixelAds owl:sameAs id:NimbusCloud", (ID.PixelAds, OWL.sameAs, ID.NimbusCloud)),
    ("Demo 8: + id:PixelAds gov:processes pd:EmailAddress", (ID.PixelAds, GOV.processes, PD.EmailAddress)),
]
for title, triple in SCENARIOS:
    step(title)
    g = Graph() + base
    g.add(triple)
    # Probe for sameAs: the class {id:AlderRetail}. Any other individual that
    # HermiT puts in it has been inferred owl:sameAs id:AlderRetail.
    same_alder, one_of = URIRef(PROBE + "SameAsAlderRetail"), BNode()
    g.add((same_alder, RDF.type, OWL.Class))
    g.add((same_alder, OWL.oneOf, one_of))
    Collection(g, one_of, [ID.AlderRetail])
    world, _ = to_world(g)
    verdict = run_hermit(world)
    print("  HermiT:", verdict or "consistent")
    if verdict is None:
        same = [x for x in members(world, PROBE + "SameAsAlderRetail") if x != "id:AlderRetail"]
        print("  inferred owl:sameAs id:AlderRetail:", same or "nothing")

shutil.rmtree(TMP, ignore_errors=True)
