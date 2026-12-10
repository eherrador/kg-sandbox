"""Lab 2 — competency questions as executable acceptance tests.

Run:  uv run python labs/02_owl/cq.py

Each competency question (CQ) is a question the ontology must be able to
answer. Writing them first decides what the ontology needs; running them
after every change tells you whether a change broke anything. Each CQ here
has a SPARQL query over the inferred graph and the expected answer.
"""

from common import load, query, reason

CQS = [
    (
        "CQ1. Which systems process sensitive personal data, and for what purposes?",
        """SELECT DISTINCT ?system ?purpose WHERE {
               ?system a gov:SensitiveSystem ; gov:hosts ?asset .
               ?asset a gov:SensitiveDataAsset ; dpv:hasPurpose ?purpose .
           } ORDER BY ?system ?purpose""",
        5,
    ),
    (
        "CQ2. Which systems hold sensitive data on third-party infrastructure, and whose?",
        """SELECT ?system ?host WHERE {
               ?system a gov:SensitiveDataAtThirdParty ; gov:hostedBy ?host .
           } ORDER BY ?system""",
        1,
    ),
    (
        "CQ3. Which organizations share data with a high-risk recipient?",
        """SELECT ?org ?recipient WHERE {
               ?org gov:sharesDataWith ?recipient . ?recipient a gov:HighRiskRecipient .
           } ORDER BY ?org""",
        1,
    ),
    (
        "CQ4. Which organizations sell data to third parties, and from which asset?",
        """SELECT ?org ?asset WHERE {
               ?org a gov:DataSeller ; gov:operates/gov:hosts ?asset .
               ?asset dpv:hasPurpose dpv:SellDataToThirdParties .
           } ORDER BY ?org""",
        1,
    ),
    (
        "CQ5. How many distinct personal data categories does each organization handle?",
        """SELECT ?org (COUNT(DISTINCT ?cat) AS ?categories) WHERE {
               ?org gov:operates/gov:processes ?cat .
           } GROUP BY ?org ORDER BY DESC(?categories) ?org""",
        3,
    ),
    (
        "CQ6. Which data assets have no governing policy? (closed-world question)",
        """SELECT ?asset WHERE {
               ?asset a gov:DataAsset . FILTER NOT EXISTS { ?asset gov:governedBy ?p }
           } ORDER BY ?asset""",
        3,
    ),
    (
        "CQ7. How long is special-category data retained, and where?",
        """SELECT ?asset ?cat ?days WHERE {
               ?asset gov:containsData ?cat ; gov:governedBy/gov:retentionDays ?days .
               ?cat a dpv:SpecialCategoryPersonalData .
           } ORDER BY ?asset""",
        1,
    ),
    (
        "CQ8. Where is payment card data stored, by whom, and why? (data lineage)",
        """SELECT ?org ?system ?asset ?purpose WHERE {
               ?asset gov:containsData pd:PaymentCardNumber ; gov:storedIn ?system ;
                      dpv:hasPurpose ?purpose .
               ?system gov:operatedBy ?org .
           } ORDER BY ?org ?system""",
        4,
    ),
    # CQ9 returns more than pd:Location's purposes: in DPV a postal address
    # (pd:PhysicalAddress) is also typed dpv:Location. Reuse brings its
    # modeling decisions with it; read the reused hierarchy, not just the names.
    (
        "CQ9. Which purposes are served by assets containing location data?",
        """SELECT DISTINCT ?purpose WHERE {
               ?asset gov:containsData ?cat ; dpv:hasPurpose ?purpose .
               ?cat a dpv:Location .
           } ORDER BY ?purpose""",
        4,
    ),
    (
        "CQ10. Which recipients get data from more than one organization? (concentration risk)",
        """SELECT ?recipient (COUNT(DISTINCT ?org) AS ?orgs) WHERE {
               { ?org gov:sharesDataWith ?recipient }
               UNION
               { ?org gov:operates ?system . ?system gov:hostedBy ?recipient .
                 ?recipient a dpv:ThirdParty }
           } GROUP BY ?recipient HAVING (COUNT(DISTINCT ?org) > 1)""",
        1,
    ),
]


def main() -> None:
    closed, errors, _ = reason(load())
    assert not errors, errors
    failed = 0
    for title, sparql, expected in CQS:
        rows = query(closed, sparql)
        ok = len(rows) == expected
        failed += not ok
        print(f"\n{'PASS' if ok else 'FAIL'}  {title}   ({len(rows)} rows, expected {expected})")
        for row in rows:
            print("      ", " | ".join(row))
    print(f"\n{len(CQS) - failed}/{len(CQS)} competency questions answered as expected")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
