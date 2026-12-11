"""Searcher agent backend: Europe PMC REST API (free, no key needed).

Docs: https://europepmc.org/RestfulWebService
"""
from __future__ import annotations

from dataclasses import dataclass

import time

import requests

from .text import split_sentences, strip_html

EPMC_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


@dataclass
class Paper:
    pmid: str
    title: str
    abstract: str
    year: str = ""
    journal: str = ""
    doi: str = ""

    @property
    def sentences(self) -> list[str]:
        return split_sentences(self.abstract)

    @property
    def url(self) -> str:
        return f"https://pubmed.ncbi.nlm.nih.gov/{self.pmid}/"


class EuropePMC:
    def __init__(self, timeout: float = 45.0, retries: int = 3, session: requests.Session | None = None):
        self.timeout = timeout
        self.session = session or requests.Session()
        self.retries = retries

    def search(self, query: str, n: int = 5) -> list[Paper]:
        # Restrict to PubMed records that have an abstract.
        q = f"({query}) AND SRC:MED AND HAS_ABSTRACT:Y"
        params = {"query": q, "format": "json", "resultType": "core", "pageSize": n}
        for attempt in range(self.retries):
            try:
                r = self.session.get(EPMC_URL, params=params, timeout=self.timeout)
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == self.retries - 1:
                    raise
                time.sleep(2 ** attempt)
        papers = []
        for hit in r.json().get("resultList", {}).get("result", []):
            abstract = strip_html(hit.get("abstractText", ""))
            if not hit.get("pmid") or not abstract:
                continue
            papers.append(
                Paper(
                    pmid=str(hit["pmid"]),
                    title=strip_html(hit.get("title", "")).rstrip("."),
                    abstract=abstract,
                    year=str(hit.get("pubYear", "")),
                    journal=(hit.get("journalInfo") or {}).get("journal", {}).get("title", ""),
                    doi=hit.get("doi", ""),
                )
            )
        return papers
