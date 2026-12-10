"""Lab 2 â€” extract the slices of DPV and DCAT that the ontology reuses.

Run:  uv run python labs/02_owl/build_imports.py

Importing all of DPV (~13k triples) would make every reasoner run slow and
every ProtÃ©gÃ© view noisy. Instead this follows the MIREOT idea (Minimum
Information to Reference an External Ontology Term): keep each reused term,
its labels and its full chain of superclasses, and nothing else.

Downloads go to data/raw/vocab/ (git-ignored); the extracted modules are
written to ontology/imports/ and committed, with their source and license.
"""

import urllib.request
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph, Literal, URIRef
from rdflib.namespace import DCTERMS, SKOS

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "vocab"
IMPORTS = ROOT / "ontology" / "imports"

DPV = "https://w3id.org/dpv/owl#"
PD = "https://w3id.org/dpv/pd/owl#"
DCAT = "http://www.w3.org/ns/dcat#"

SOURCES = {
    # local file name: URL (DPV is served by content negotiation)
    "dpv_owl.ttl": "https://w3id.org/dpv/owl",
    "dpv_pd_owl.ttl": "https://w3id.org/dpv/pd/owl",
    "dcat3.ttl": "https://www.w3.org/ns/dcat3.ttl",
}

MODULES = {
    "dpv-subset": {
        "files": ["dpv_owl.ttl", "dpv_pd_owl.ttl"],
        "source": "W3C Data Privacy Vocabulary (DPV) 2.3, OWL serialization: "
                  "https://w3id.org/dpv/owl and https://w3id.org/dpv/pd/owl",
        "license": "https://www.w3.org/copyright/document-license-2023/",
        "seeds": [DPV + t for t in [
            # entities and roles
            "Organisation", "ThirdParty",
            # personal data
            "PersonalData", "SensitivePersonalData", "SpecialCategoryPersonalData",
            # purposes
            "Purpose", "Marketing", "PaymentManagement", "FraudPreventionAndDetection",
            "SellProductsToDataSubject", "SellDataToThirdParties", "ServiceProvision",
            # properties
            "hasPurpose", "hasPersonalData", "hasRecipient",
        ]] + [PD + t for t in [
            "EmailAddress", "PhysicalAddress", "BrowsingBehaviour",
            "PaymentCardNumber", "HealthRecord", "Location",
        ]],
    },
    "dcat-subset": {
        "files": ["dcat3.ttl"],
        "source": "W3C Data Catalog Vocabulary (DCAT) Version 3: https://www.w3.org/ns/dcat3.ttl",
        "license": "https://www.w3.org/copyright/document-license-2023/",
        "seeds": [DCAT + "Dataset"],
    },
}

KEEP_TYPES = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, RDFS.Class, RDF.Property}
# Terms from the core W3C vocabularies are referenced, never extracted.
BUILTIN = (
    "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "http://www.w3.org/2000/01/rdf-schema#",
    "http://www.w3.org/2002/07/owl#",
    "http://www.w3.org/2004/02/skos/core#",
    "http://www.w3.org/2001/XMLSchema#",
)


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        path = RAW / name
        if path.exists():
            continue
        print(f"downloading {url}")
        req = urllib.request.Request(url, headers={"Accept": "text/turtle"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            path.write_bytes(resp.read())


def extract(src: Graph, seeds: list[str]) -> Graph:
    out = Graph()
    todo = [URIRef(s) for s in seeds]
    seen: set[URIRef] = set()
    while todo:
        term = todo.pop()
        if term in seen or str(term).startswith(BUILTIN):
            continue
        seen.add(term)
        if (term, None, None) not in src:
            raise SystemExit(f"term not found in source vocabulary: {term}")
        for t in src.objects(term, RDF.type):
            out.add((term, RDF.type, t))
            if t not in KEEP_TYPES:     # punned individual: keep its class too
                todo.append(t)
        for sup in src.objects(term, RDFS.subClassOf):
            # Skip anonymous restrictions, and superclasses from the built-in
            # vocabularies: DPV states dpv:Location rdfs:subClassOf rdfs:Class,
            # which is not OWL 2 DL and trips up DL reasoners such as HermiT.
            if isinstance(sup, URIRef) and not str(sup).startswith(BUILTIN):
                out.add((term, RDFS.subClassOf, sup))
                todo.append(sup)
        for sup in src.objects(term, RDFS.subPropertyOf):
            out.add((term, RDFS.subPropertyOf, sup))
            todo.append(sup)
        label = src.value(term, SKOS.prefLabel) or src.value(term, RDFS.label)
        if label is not None:
            out.add((term, RDFS.label, label))  # ProtÃ©gÃ© shows rdfs:label
        definition = src.value(term, SKOS.definition)
        if definition is not None:
            out.add((term, SKOS.definition, definition))
    return out


def main() -> None:
    download()
    IMPORTS.mkdir(parents=True, exist_ok=True)
    for name, spec in MODULES.items():
        src = Graph()
        for f in spec["files"]:
            src.parse(RAW / f, format="turtle")
        module = extract(src, spec["seeds"])
        onto = URIRef(f"https://example.org/kg/imports/{name}")
        module.add((onto, RDF.type, OWL.Ontology))
        module.add((onto, DCTERMS.source, Literal(spec["source"])))
        module.add((onto, DCTERMS.license, URIRef(spec["license"])))
        module.add((onto, RDFS.comment, Literal(
            "MIREOT-style extract generated by labs/02_owl/build_imports.py. "
            "Do not edit by hand; edit the seed list and regenerate.")))
        for prefix, ns in [("dpv", DPV), ("pd", PD), ("dcat", DCAT), ("skos", "http://www.w3.org/2004/02/skos/core#"), ("dct", "http://purl.org/dc/terms/")]:
            module.bind(prefix, ns)
        path = IMPORTS / f"{name}.ttl"
        module.serialize(path, format="turtle", encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: {len(spec['seeds'])} seeds -> {len(module)} triples")


if __name__ == "__main__":
    main()
