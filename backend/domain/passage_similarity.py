"""Rank short, multilingual migration passages with character-level TF-IDF."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from domain.markdown_sections import digest


def _similarities(context, sections):
    documents = [section["heading"] + "\n" + section["passage"] for section in sections]
    indexer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
    index = indexer.fit_transform(documents)
    return cosine_similarity(indexer.transform([context]), index)[0]


def match(context, sections, *, limit=6):
    if not sections:
        return []
    candidates = []
    for section, similarity in zip(sections, _similarities(context, sections), strict=True):
        if similarity <= 0:
            continue
        candidates.append({
            "section_id": section["id"], "path": section["path"], "fragment": section["fragment"],
            "heading": section["heading"], "score": round(float(similarity), 7),
            "source_revision": section["source_revision"], "passage_sha256": section["passage_sha256"],
            "document_sha256": section["document_sha256"], "attested": bool(section["checked_by"]),
        })
    return sorted(candidates, key=lambda row: (-row["score"], row["path"], row["fragment"]))[:limit]


def rescore(context, sections):
    """Refit word weights on the given corpus and score every passage, ties included."""
    if not sections:
        return {}
    return {
        section["id"]: round(float(similarity), 7)
        for section, similarity in zip(sections, _similarities(context, sections), strict=True)
    }


def corpus_version(sections):
    """Fingerprint the exact corpus behind a scoring run."""
    basis = "\n".join(
        f"{section['id']}:{section['passage_sha256']}"
        for section in sorted(sections, key=lambda row: row["id"])
    )
    return digest(basis)
