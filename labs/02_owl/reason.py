"""Lab 2 — what an OWL reasoner gives you, and the traps.

Run:  uv run python labs/02_owl/reason.py

Each demo starts from the asserted graph, sometimes adds one triple, runs the
OWL 2 RL reasoner (owlrl) and shows what changed. Predict, then read.
"""

from rdflib import OWL, RDF, Graph, URIRef

from common import DPV, GOV, ID, ONTOLOGY, PD, instances, load, query, reason, short


def step(title: str) -> None:
    print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")


def show(rows) -> None:
    for row in rows:
        print("  ", " | ".join(row) if isinstance(row, list) else row)


def same_as(g: Graph, node: URIRef) -> list[str]:
    return sorted(short(o) for o in g.objects(node, OWL.sameAs) if o != node)


base = load()

# --------------------------------------------------------------------------
step("1. Load and reason")
closed, errors, secs = reason(base)
print(f"asserted: {len(base)} triples   after OWL 2 RL: {len(closed)} triples   ({secs:.1f}s)")
print(f"inconsistencies: {errors or 'none'}")

# --------------------------------------------------------------------------
step("2. Classification: defined classes are filled by the reasoner")
for cls in [GOV.SensitiveDataAsset, GOV.SensitiveSystem, GOV.ExternallyHostedSystem,
            GOV.SensitiveDataAtThirdParty, GOV.HighRiskRecipient, GOV.DataSeller]:
    print(f"  {short(cls):<30} asserted {len(instances(base, cls))}  inferred {instances(closed, cls)}")
print("""
  Why BirchEHR is 'sensitive data at a third party', step by step:
    BirchEHR hosts BirchPatientRecords, which contains pd:HealthRecord
    -> processes pd:HealthRecord                     (property chain)
    pd:HealthRecord is SpecialCategoryPersonalData   (DPV, punned individual)
    -> ... which is SensitivePersonalData             (subClassOf)
    -> BirchEHR is a SensitiveSystem                  (equivalentClass)
    BirchEHR hostedBy NimbusCloud, a dpv:ThirdParty   -> ExternallyHostedSystem
    -> both                                           -> SensitiveDataAtThirdParty""")

# --------------------------------------------------------------------------
step("3. Property characteristics: chain, inverse, subproperty")
print("gov:processes was never asserted. From the chain hosts ∘ containsData:")
show(query(closed, "SELECT ?s ?c WHERE { ?s gov:processes ?c } ORDER BY ?s ?c")[:6])
print("   ...")
print("\ngov:operatedBy was never asserted. From owl:inverseOf gov:operates:")
show(query(closed, "SELECT ?s ?o WHERE { ?s gov:operatedBy ?o } ORDER BY ?s"))
print("\ndpv:hasRecipient, the DPV property, now answers for our sharesDataWith:")
show(query(closed, "SELECT ?s ?o WHERE { ?s dpv:hasRecipient ?o } ORDER BY ?s ?o"))
print("\nSystems were never typed in data.ttl; rdfs:domain did it:", instances(closed, GOV.System))

# --------------------------------------------------------------------------
step("4. Extend, don't edit: payment cards are sensitive in OUR ontology")
dpv_only, _, _ = reason(Graph().parse(ONTOLOGY / "imports" / "dpv-subset.ttl", format="turtle"))
sensitive_card = (PD.PaymentCardNumber, RDF.type, DPV.SensitivePersonalData)
print(f"  DPV alone:  pd:PaymentCardNumber is SensitivePersonalData? {sensitive_card in dpv_only}")
print(f"  With gov:   {sensitive_card in closed}"
      "   (pd:PaymentCardNumber a gov:RegulatedFinancialData ⊑ dpv:SensitivePersonalData)")
print("  That one local statement is why AlderCustomers, BirchInvoices and the")
print("  Cedar assets count as sensitive. DPV itself is untouched.")

# --------------------------------------------------------------------------
step("5. Open World Assumption: a missing fact is unknown, not false")
no_policy = query(closed, """
    SELECT ?a WHERE { ?a a gov:DataAsset . FILTER NOT EXISTS { ?a gov:governedBy ?p } }
    ORDER BY ?a""")
print("The ontology says every DataAsset is governedBy some Policy.")
print(f"{len(no_policy)} assets have no policy. Reasoner inconsistencies:", errors or "none")
print("\nWhich ones? That is a closed-world question, so ask SPARQL (FILTER NOT EXISTS):")
show(no_policy)
print("  -> OWL reads the axiom as 'a policy exists, we just do not know which'.")
print("     It infers, it does not validate. 'Report assets with no policy' is a")
print("     closed-world check: SPARQL or SHACL sh:minCount 1 (Lab 3).")
print("\nAlso unknown, not false: CedarCore is hostedBy CedarBank. Is it externally hosted?")
print("  ExternallyHostedSystem members:", instances(closed, GOV.ExternallyHostedSystem))
print("  -> not classified, but not proven internal either: nothing says CedarBank")
print("     is not a third party. Absence of proof is not proof of absence.")

# --------------------------------------------------------------------------
step("6. No unique name assumption: a functional property merges individuals")
g6 = Graph() + base
g6.add((ID.CedarFraud, GOV.operatedBy, ID.AlderRetail))  # a data entry mistake
c6, e6, _ = reason(g6)
print("Add: id:CedarFraud gov:operatedBy id:AlderRetail   (CedarBank already operates it)")
print("  operatedBy is functional, so the reasoner concludes:")
print(f"  id:AlderRetail owl:sameAs {same_as(c6, ID.AlderRetail)}")
print(f"  inconsistencies: {e6 or 'none'}")
print("  -> OWL does not assume two names mean two things. Instead of an error,")
print("     a retailer and a bank silently become one. A database with a UNIQUE constraint")
print("     would have rejected the row; OWL needs owl:differentFrom to object.")

# --------------------------------------------------------------------------
step("7. owl:sameAs is dangerous: it copies every property both ways")
g7 = Graph() + base
g7.add((ID.PixelAds, OWL.sameAs, ID.NimbusCloud))  # a bad entity-resolution link
c7, e7, _ = reason(g7)
print("Add: id:PixelAds owl:sameAs id:NimbusCloud   (a wrong match from entity resolution)")
print(f"  NimbusCloud is now a HighRiskRecipient? "
      f"{(ID.NimbusCloud, RDF.type, GOV.HighRiskRecipient) in c7}")
print(f"  BirchHealth now 'shares data with' PixelAds? "
      f"{(ID.BirchHealth, GOV.sharesDataWith, ID.PixelAds) in c7}")
print(f"  triples: {len(closed)} -> {len(c7)}")
print("  inconsistencies:")
show(e7 or ["none"])
print("  -> riskTier is functional, so Low and High must be the same individual,")
print("     but they are declared AllDifferent: here the error is caught. Without")
print("     that axiom the bad link would spread silently. For uncertain matches,")
print("     use skos:closeMatch or a custom 'candidate match' property instead.")
print("  (Caught only thanks to common.expand_all_different: owlrl 7.6.2 has an")
print("   off-by-one that skips the last AllDifferent member. Test your axioms.)")

# --------------------------------------------------------------------------
step("8. Disjointness turns Lab 1's silent trap into an error")
g8 = Graph() + base
g8.add((ID.PixelAds, GOV.processes, PD.EmailAddress))
c8, e8, _ = reason(g8)
print("Add: id:PixelAds gov:processes pd:EmailAddress")
print(f"  PixelAds is now typed: {sorted(short(t) for t in c8.objects(ID.PixelAds, RDF.type) if isinstance(t, URIRef))}")
print("  inconsistencies:")
show(e8 or ["none"])
print("  -> in Lab 1 (RDFS) this silently made PixelAds a System. Here the domain")
print("     still types it a System, but System is disjoint with LegalEntity.")
print("     Note it is still inference: OWL finds a contradiction, it does not say")
print("     which triple is wrong. Reporting the bad row is SHACL's job.")
