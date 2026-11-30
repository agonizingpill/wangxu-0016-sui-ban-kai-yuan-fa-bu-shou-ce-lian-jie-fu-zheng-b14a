"""Shortlist contemporaneous passages for a named retired release link."""
from core.jobs import enqueue
from domain.guide_index import current_sections, sections_by_ids
from domain.passage_similarity import corpus_version, match
from domain.release_register import lock_draft
from domain.retired_links import get_link, retired_targets


def eligible_corpus(conn, release, locale):
    """Same-branch, same-locale head passages not retired by this release."""
    retired = retired_targets(conn, release["code"], locale)
    return [
        section for section in current_sections(conn, release["branch"], locale)
        if (section["path"], section["fragment"]) not in retired
    ]


def request_ranking(conn, link_code):
    link = get_link(conn, link_code)
    release, _ = lock_draft(conn, link["release_code"])
    corpus = eligible_corpus(conn, release, link["locale"])
    return enqueue(conn, "rank_handbook_passages", {
        "link_code": link_code,
        "corpus": [section["id"] for section in corpus],
    })


def rank(conn, link_code, corpus_ids=None):
    link = get_link(conn, link_code)
    release, _ = lock_draft(conn, link["release_code"])
    if corpus_ids is None:
        sections = eligible_corpus(conn, release, link["locale"])
    else:
        sections = sections_by_ids(conn, corpus_ids)
    return {
        "link_code": link_code, "branch": release["branch"], "locale": link["locale"],
        "method": "character_tfidf_cosine", "eligible_passages": len(sections),
        "corpus_sha256": corpus_version(sections),
        "candidates": match(link["context"], sections),
    }
