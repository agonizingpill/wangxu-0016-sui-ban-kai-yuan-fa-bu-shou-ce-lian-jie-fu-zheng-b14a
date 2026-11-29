"""Shortlist contemporaneous passages for a named retired release link."""
from core.jobs import enqueue
from domain.guide_index import current_sections
from domain.passage_similarity import match
from domain.release_register import lock_draft
from domain.retired_links import get_link, retired_targets


def request_ranking(conn, link_code):
    link = get_link(conn, link_code)
    lock_draft(conn, link["release_code"])
    return enqueue(conn, "rank_handbook_passages", {"link_code": link_code})


def rank(conn, link_code):
    link = get_link(conn, link_code)
    release, _ = lock_draft(conn, link["release_code"])
    retired = retired_targets(conn, release["code"], link["locale"])
    sections = [
        section for section in current_sections(conn, release["branch"], link["locale"])
        if (section["path"], section["fragment"]) not in retired
    ]
    return {
        "link_code": link_code, "branch": release["branch"], "locale": link["locale"],
        "method": "character_tfidf_cosine", "eligible_passages": len(sections),
        "candidates": match(link["context"], sections),
    }
