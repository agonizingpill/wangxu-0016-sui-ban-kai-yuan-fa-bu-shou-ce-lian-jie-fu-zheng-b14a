"""Persist only maintainer-confirmed results from the correct link's ranking job."""
from core.errors import DomainError
from domain.branch_registry import require_maintainer
from domain.guide_index import get_section
from domain.release_register import lock_draft
from domain.replacement_rules import ensure_target
from domain.retired_links import get_link


def confirm(conn, link_code, approval, actor):
    link = get_link(conn, link_code)
    release, branch = lock_draft(conn, link["release_code"])
    require_maintainer(branch, actor)
    section = get_section(conn, approval.section_id)
    ensure_target(conn, release, link, section)
    job = conn.execute("SELECT kind,status,result FROM jobs WHERE id=%s", (approval.ranking_job,)).fetchone()
    if not job or job["kind"] != "rank_handbook_passages" or job["status"] != "succeeded":
        raise DomainError(409, "A succeeded shortlist job is required")
    result = job["result"]
    if result["link_code"] != link_code or not any(
        candidate["section_id"] == section["id"] and candidate["document_sha256"] == section["document_sha256"]
        for candidate in result["candidates"]
    ):
        raise DomainError(409, "This verified anchor was outside the retired link's shortlist")

    return conn.execute(
        """
        INSERT INTO link_substitutions(link_code,section_id,ranking_job,confirmed_by,rationale)
        VALUES (%s,%s,%s,%s,%s)
        ON CONFLICT (link_code) DO UPDATE SET
            section_id=excluded.section_id,ranking_job=excluded.ranking_job,
            confirmed_by=excluded.confirmed_by,rationale=excluded.rationale,confirmed_at=now()
        RETURNING *
        """,
        (link_code, section["id"], approval.ranking_job, actor, approval.rationale),
    ).fetchone()


def selected(conn, link_code):
    return conn.execute("SELECT * FROM link_substitutions WHERE link_code=%s", (link_code,)).fetchone()
