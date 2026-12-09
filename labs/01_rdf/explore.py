"""Lab 1 — the RDF model with rdflib.

Run:  uv run python labs/01_rdf/explore.py

Each step prints a heading; read the code of a step, predict the output,
then check it. Outputs are written to labs/01_rdf/out/ (git-ignored).
"""

from pathlib import Path

from rdflib import RDF, RDFS, BNode, Dataset, Graph, Literal, Namespace, URIRef

HERE = Path(__file__).parent
OUT = HERE / "out"
EX = Namespace("https://example.org/kg/schema#")
ID = Namespace("https://example.org/kg/id/")
RISK = Namespace("https://vendors.example.net/schema#")


def step(title: str) -> None:
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


PREFIXES = {
    "ex:": str(EX), "id:": str(ID), "risk:": str(RISK), "graph:": "https://example.org/kg/graph/",
    "rdf:": str(RDF), "rdfs:": str(RDFS),
}


def short(v) -> str:
    """Compact an IRI to prefix:name for printing."""
    text = str(v)
    for prefix, ns in PREFIXES.items():
        if isinstance(v, URIRef) and text.startswith(ns):
            return prefix + text[len(ns):]
    return text


def show(rows) -> None:
    for row in rows:
        print("  ", " | ".join(short(v) for v in row))


def load(*files: str) -> Graph:
    g = Graph()
    for f in files:
        g.parse(HERE / f, format="turtle")
    g.bind("ex", EX)
    g.bind("id", ID)
    g.bind("risk", RISK)
    return g


# --------------------------------------------------------------------------
step("1. Load Turtle: a graph is just a set of triples")
schema = load("schema.ttl")
data = load("data.ttl")
print(f"schema.ttl: {len(schema)} triples   data.ttl: {len(data)} triples")

# The ';' and ',' shortcuts in Turtle expand into separate triples:
print("\nAll triples about id:AlderRetail:")
for p, o in data.predicate_objects(ID.AlderRetail):
    print(f"   {data.qname(p):<20} {o!r}")

# --------------------------------------------------------------------------
step("2. The three kinds of node: IRI, literal, blank node")
hq = data.value(ID.AlderRetail, EX.headquarters)
founded = data.value(ID.AlderRetail, EX.foundedIn)
labels = list(data.objects(ID.AlderRetail, RDFS.label))
print(f"subject      {ID.AlderRetail!r:<55} -> URIRef (global identity)")
print(f"headquarters {hq!r:<55} -> BNode (local, no global name)")
print(f"foundedIn    {founded!r:<55} -> Literal, datatype {founded.datatype}")
for lbl in labels:
    print(f"label        {lbl!r:<55} -> Literal, language '{lbl.language}'")
print(f"city of the blank-node address: {data.value(hq, EX.city)}")
assert isinstance(hq, BNode) and isinstance(founded, Literal)

# --------------------------------------------------------------------------
step("3. SPARQL: which organizations process which data categories?")
q = """
SELECT ?org ?system ?category WHERE {
    ?org ex:operates ?system .
    ?system ex:processes ?category .
} ORDER BY ?org ?system ?category
"""
show(data.query(q, initNs={"ex": EX}))

# --------------------------------------------------------------------------
step("4. RDFS is not applied automatically")
g = schema + data  # union of the two triple sets
q_personal = "SELECT ?c WHERE { ?c a ex:PersonalDataCategory } ORDER BY ?c"
print("Instances of ex:PersonalDataCategory, asserted only:")
show(g.query(q_personal, initNs={"ex": EX}))
print("  -> PaymentCard and HealthRecord are missing: they are typed as the")
print("     *subclass* ex:SensitiveDataCategory, and nothing has inferred more.")

print("\nSame question with a property path (rdf:type/rdfs:subClassOf*):")
q_path = """
SELECT ?c WHERE { ?c a/rdfs:subClassOf* ex:PersonalDataCategory } ORDER BY ?c
"""
show(g.query(q_path, initNs={"ex": EX, "rdfs": RDFS}))


# --------------------------------------------------------------------------
step("5. RDFS inference by hand: forward-chaining four rules to a fixpoint")
RULES = {
    "rdfs2  domain":      "CONSTRUCT { ?s a ?c } WHERE { ?p rdfs:domain ?c . ?s ?p ?o }",
    "rdfs3  range":       "CONSTRUCT { ?o a ?c } WHERE { ?p rdfs:range ?c . ?s ?p ?o . FILTER(!isLiteral(?o)) }",
    "rdfs9  subClassOf":  "CONSTRUCT { ?s a ?sup } WHERE { ?sub rdfs:subClassOf ?sup . ?s a ?sub }",
    "rdfs11 transitive":  "CONSTRUCT { ?a rdfs:subClassOf ?c } WHERE { ?a rdfs:subClassOf ?b . ?b rdfs:subClassOf ?c }",
}


def rdfs_closure(graph: Graph) -> Graph:
    closed = Graph() + graph
    rounds = 0
    while True:
        rounds += 1
        before = len(closed)
        for rule in RULES.values():
            for triple in closed.query(rule, initNs={"rdfs": RDFS}):
                closed.add(triple)
        if len(closed) == before:
            print(f"fixpoint after {rounds} rounds: {len(graph)} -> {len(closed)} triples")
            return closed


inferred = rdfs_closure(g)
print("\nInstances of ex:PersonalDataCategory, after inference:")
show(inferred.query(q_personal, initNs={"ex": EX}))
print("\nWhat do we now know about id:NimbusCloud (never typed in data.ttl)?")
show(sorted((c,) for c in inferred.objects(ID.NimbusCloud, RDF.type)))

# The classic trap: RDFS domain/range *infer*, they do not *validate*.
oops = Graph() + g
oops.add((ID.PixelAds, EX.processes, ID.Email))  # a third party "processes" data
oops_closed = rdfs_closure(oops)
print("\nAfter adding  id:PixelAds ex:processes id:Email , PixelAds is a:")
show(sorted((c,) for c in oops_closed.objects(ID.PixelAds, RDF.type)))
print("  -> no error: RDFS concluded that PixelAds is a System. Catching this")
print("     needs a constraint language (SHACL, Lab 3), not RDFS.")

# --------------------------------------------------------------------------
step("6. Integrating a second source: the 'join' is just a shared IRI")
merged = rdfs_closure(load("schema.ttl", "data.ttl", "source_vendor_register.ttl"))
q_risk = """
SELECT ?org ?tp ?tier WHERE {
    ?org ex:sharesDataWith ?tp .
    OPTIONAL { ?tp risk:riskTier ?tier }
} ORDER BY ?org ?tp
"""
print("Who shares data with which third party, and that vendor's risk tier:")
show(merged.query(q_risk, initNs={"ex": EX, "risk": RISK}))
print("  -> NimbusCloud gets its tier: both sources used the same IRI, so the")
print("     graphs merged with no mapping and no join key.")
print("  -> PixelAds has no tier: source B called it vr:00042. Same company,")
print("     different IRI. Linking them (owl:sameAs) is entity resolution, Lab 5.")

# --------------------------------------------------------------------------
step("7. Named graphs: keep track of which source said what")
ds = Dataset()
for name, f in [("inventory", "data.ttl"), ("vendor-register", "source_vendor_register.ttl")]:
    ds.graph(URIRef(f"https://example.org/kg/graph/{name}")).parse(HERE / f, format="turtle")
q_prov = """
SELECT ?g ?s ?p ?o WHERE {
    GRAPH ?g {
        { id:NimbusCloud ?p ?o . BIND(id:NimbusCloud AS ?s) }
        UNION
        { ?s ?p id:NimbusCloud . BIND(id:NimbusCloud AS ?o) }
    }
} ORDER BY ?g ?s ?p
"""
print("Every statement mentioning id:NimbusCloud, with the graph it came from:")
show(ds.query(q_prov, initNs={"id": ID}))

# --------------------------------------------------------------------------
step("8. Serialize: the same triples, different syntaxes")
OUT.mkdir(exist_ok=True)
for fmt, ext in [("nt", "nt"), ("json-ld", "jsonld"), ("turtle", "ttl")]:
    path = OUT / f"inferred.{ext}"
    inferred.serialize(path, format=fmt, encoding="utf-8")
    print(f"  {path.relative_to(HERE.parent.parent)}  ({fmt})")
ds.serialize(OUT / "sources.trig", format="trig")
print(f"  {(OUT / 'sources.trig').relative_to(HERE.parent.parent)}  (trig, keeps named graphs)")
print("\nN-Triples is one triple per line: the plainest view of what a graph is.")
