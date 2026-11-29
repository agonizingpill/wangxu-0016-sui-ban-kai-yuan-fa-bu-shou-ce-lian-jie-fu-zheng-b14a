"""Accept locally inspected export checks bound to exact content and fragment lines."""
from core.errors import DomainError
from domain.branch_registry import find_branch
from domain.guide_index import get_section


def attest(conn, section_id, proof, actor):
    before = get_section(conn, section_id)
    find_branch(conn, before["branch"], lock=True)
    section = get_section(conn, section_id)
    if not section["is_current"]:
        raise DomainError(409, "Only the branch's current guide revision can be attested")
    if (
        proof.observed_sha256 != section["document_sha256"]
        or proof.observed_fragment != section["fragment"]
        or proof.observed_line != section["line_number"]
    ):
        raise DomainError(409, "Offline export witness disagrees with the digest, fragment or heading line")
    return conn.execute(
        """
        INSERT INTO anchor_attestations(section_id,export_ref,confirmed_line,checked_by)
        VALUES (%s,%s,%s,%s) RETURNING *
        """, (section_id, proof.export_ref, proof.observed_line, actor),
    ).fetchone()
