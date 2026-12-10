# Lab 2 — OWL and ontology design

**Goal:** design a small OWL ontology the way you would in a real project: start from competency questions, reuse standard vocabularies, extend them without editing them, and see what a reasoner infers and where it misleads you.

**Read first:**
- [OWL 2 Primer](https://www.w3.org/TR/owl2-primer/), sections 4–6 (classes, properties, restrictions) and 9 (profiles)
- [OWL 2 Profiles](https://www.w3.org/TR/owl2-profiles/), the introduction: why EL, QL and RL exist
- [DPV 2](https://w3id.org/dpv), the Data Privacy Vocabulary: skim the purposes and personal data taxonomies
- Noy & McGuinness, *Ontology Development 101* (Stanford), the method in 7 steps

## Files

| File | What it is |
|---|---|
| `../../ontology/governance.ttl` | The ontology: classes, properties, axioms and defined classes |
| `../../ontology/imports/*.ttl` | Extracted slices of DPV and DCAT (generated, do not edit) |
| `../../ontology/catalog-v001.xml` | Lets Protégé resolve the `owl:imports` to the local files |
| `build_imports.py` | Downloads DPV and DCAT and extracts the reused terms (MIREOT style) |
| `data.ttl` | Instance data: the Lab 1 companies, now with data assets and policies |
| `common.py` | Loading and reasoning helpers (owlrl, OWL 2 RL) |
| `reason.py` | 8 demos of what the reasoner infers, and the traps |
| `cq.py` | 10 competency questions as executable acceptance tests |
| `hermit_check.py` | Cross-checks the owlrl results with HermiT (OWL 2 DL), via owlready2 |

## Run

```bash
uv run python labs/02_owl/build_imports.py   # only needed to regenerate ontology/imports/
uv run python labs/02_owl/reason.py
uv run python labs/02_owl/cq.py              # exits 1 if any CQ fails

# HermiT needs Java; the JRE bundled with Protégé works
$env:JAVA_EXE = "<Protégé folder>\jre\bin\java.exe"
uv run python labs/02_owl/hermit_check.py
```

**What HermiT confirms:**
- Same members as owlrl for all 6 defined classes.
- Plus the TBox classification a rule reasoner does not give you: `SensitiveDataAtThirdParty` is placed under both `SensitiveSystem` and `ExternallyHostedSystem`.
- Demo 5 as entailments: every asset is entailed to have *some* policy, and no system is entailed *not* externally hosted.
- Demo 6: `CedarBank owl:sameAs AlderRetail`, with no error.
- Demos 7 and 8: inconsistent. HermiT catches demo 7 natively, which confirms that the `AllDifferent` miss is an owlrl bug, not a modeling error.

## Design decisions (and why)

1. **Competency questions first.** `cq.py` lists the 10 questions the ontology must answer. Each class and property exists because a CQ needs it. The CQs then become a regression test.
2. **Reuse before inventing.** Personal data categories, purposes and roles come from **DPV** (`pd:HealthRecord`, `dpv:Marketing`, `dpv:ThirdParty`, …). `gov:DataAsset` is a `dcat:Dataset`. Our own properties are declared as subproperties of DPV's (`gov:sharesDataWith ⊑ dpv:hasRecipient`), so a DPV-aware tool understands our data.
3. **Extend, don't edit.** DPV does not mark payment card numbers as sensitive; we do, through our own class `gov:RegulatedFinancialData ⊑ dpv:SensitivePersonalData`. DPV has no "patient care" purpose; we add `gov:PatientCare ⊑ dpv:ServiceProvision`. The reused files are never changed.
4. **Modularity.** Reused terms live in separate import modules extracted with their superclass chain (MIREOT): 21 DPV terms become 235 triples, instead of the 16,000 of the full DPV. The reasoner runs in under a second.
5. **Punning, as DPV does.** In DPV-OWL a data category such as `pd:HealthRecord` is both a class and an individual. We use it as an individual (`asset gov:containsData pd:HealthRecord`), which keeps the data simple and still lets the reasoner use DPV's hierarchy.
6. **Defined classes for the governance questions.** `SensitiveSystem`, `SensitiveDataAtThirdParty`, `HighRiskRecipient` and `DataSeller` are defined with `owl:equivalentClass`. Nobody types an individual as one of them; the reasoner does.
7. **Stay (almost) in OWL 2 RL.** RL is the profile that rule engines and triple stores (GraphDB, Stardog, RDFox) materialize at scale. The only non-RL axiom is deliberate (demo 5).

## The 8 demos in `reason.py`

| # | Shows | Takeaway |
|---|---|---|
| 1 | ~500 asserted → ~1,600 triples after inference | materialization has a cost; know your profile |
| 2 | defined classes get filled | the "beyond taxonomy" part: classification from axioms |
| 3 | property chain, inverse, subproperty, domain | `processes` and `operatedBy` are never asserted |
| 4 | extend DPV locally | payment cards become sensitive only in our ontology |
| 5 | **open world** | a missing policy is *unknown*, not an error |
| 6 | **no unique name assumption** | a functional property merges a retailer and a bank, silently |
| 7 | **`owl:sameAs` is dangerous** | a bad match copies every property; `AllDifferent` catches it |
| 8 | disjointness | Lab 1's silent RDFS trap becomes an inconsistency |

**A real finding:** owlrl 7.6.2 has an off-by-one in rules eq-diff2/eq-diff3 (`range(i + 1, len(zis) - 1)`), so it never compares the last member of an `owl:AllDifferent` list. Demo 7 only detects the contradiction because `common.expand_all_different` rewrites `AllDifferent` as pairwise `owl:differentFrom`. Lesson: test the axioms you rely on; a reasoner is software.

## Protégé (do this by hand)

1. Install [Protégé Desktop 5.6](https://protege.stanford.edu/) (the Windows bundle includes Java).
2. Do the **Pizza tutorial** (Manchester, "A Practical Guide to Building OWL Ontologies Using Protégé"), at least up to defined classes and the reasoner. It is the classic, and most OWL vocabulary you will hear comes from it.
3. Open `ontology/governance.ttl`. The catalog file resolves the imports, so the DPV terms appear in the class tree.
4. Bring in the data: *Refactor → Merge ontologies*, and pick `labs/02_owl/data.ttl`.
5. *Reasoner → HermiT → Start reasoner.* Check:
   - the inferred class hierarchy: `SensitiveDataAtThirdParty` appears under both `SensitiveSystem` and `ExternallyHostedSystem`
   - *Individuals by class*: `id:BirchEHR` under `SensitiveDataAtThirdParty`, shown in yellow (inferred)
   - *Explain* (the `?` next to an inferred fact): compare it with the step-by-step explanation in demo 2
6. Add `id:PixelAds gov:processes pd:EmailAddress` and restart the reasoner: HermiT reports the ontology as inconsistent, as owlrl did in demo 8.

HermiT is a full OWL 2 DL reasoner. It classifies the class hierarchy too, which a rule reasoner like owlrl only does partly. On this ontology both give the same instance answers.

## Exercises

1. **Add a CQ before you model.** "Which organizations share data with a recipient located outside the EU?" Write it in `cq.py` with its expected answer, watch it fail, then extend the ontology and data until it passes.
2. **Break the CQs on purpose.** Remove `owl:propertyChainAxiom` from `gov:processes`. Which CQs fail, and why?
3. **Close the world locally.** CedarCore is hosted by CedarBank, but the reasoner cannot conclude it is *not* externally hosted. Which single axiom would make that provable? (Hint: disjointness between `gov:Organization` and `dpv:ThirdParty`. Is that disjointness true in the real world? What about a company that is both a customer and a vendor?)
4. **Profiles.** Which axioms in `governance.ttl` are outside OWL 2 EL? Outside QL? (Use the profiles document's tables.)
5. **Reuse critically.** Find two more places where DPV's hierarchy surprised you, like `PhysicalAddress` being a `dpv:Location` (see CQ9).

## You should be able to answer

- **Taxonomy vs. ontology.** A taxonomy is a hierarchy of terms (`subClassOf`, or SKOS `broader`). An ontology adds typed relationships, restrictions, axioms and therefore inference: `SensitiveDataAtThirdParty` is not in any hierarchy you wrote, it follows from the definitions (demo 2).
- **OWA vs. CWA, and why OWL does not validate.** OWL assumes the world is open: a missing fact is unknown, so "every asset has a policy" makes the reasoner assume an unknown policy, not raise an error (demo 5). With no unique names, two names may be one thing (demo 6). OWL only fails on a *contradiction* (demo 8). Validation ("this record must have a policy") is a closed-world question for SHACL or SPARQL (Lab 3). You use both: OWL to infer, SHACL to validate.
- **When is `owl:sameAs` dangerous?** Always, if the match is not certain: it is symmetric and transitive and copies every property, so a wrong link merges facts, risk tiers, sharing relations and errors across the two entities (demo 7). Entity resolution output should land as a reviewed *candidate* link (or `skos:closeMatch`), and only become `owl:sameAs` above a confidence threshold or after review.
- **How do you design an ontology from scratch?** Scope and competency questions → reuse existing vocabularies (DPV, DCAT, PROV-O, schema.org, SKOS) → model the minimal classes and properties the CQs need → add axioms only when they buy an inference or catch an error → pick a profile that your store can reason in → test with the CQs and a reasoner → keep imports modular and version the ontology.
