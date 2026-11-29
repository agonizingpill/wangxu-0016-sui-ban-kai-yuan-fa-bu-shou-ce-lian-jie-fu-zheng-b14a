"""Manage immutable release coordinates and lock drafts before publication writes."""
from core.errors import DomainError
from domain.branch_registry import find_branch
from domain.contracts import ReleaseState


def register(conn, release, actor):
    find_branch(conn, release.branch, lock=True)
    return conn.execute(
        "INSERT INTO handbook_releases(code,branch,version,created_by) VALUES (%s,%s,%s,%s) RETURNING *",
        (release.code, release.branch, release.version, actor),
    ).fetchone()


def get_release(conn, code):
    row = conn.execute(
        """
        SELECT r.*, CASE WHEN m.release_code IS NULL THEN 'draft' ELSE 'published' END AS state
        FROM handbook_releases r LEFT JOIN release_manifests m ON m.release_code=r.code
        WHERE r.code=%s
        """, (code,),
    ).fetchone()
    if row is None:
        raise DomainError(404, "Handbook release not found")
    return row


def lock_draft(conn, code):
    initial = get_release(conn, code)
    branch = find_branch(conn, initial["branch"], lock=True)
    current = get_release(conn, code)
    if current["state"] == ReleaseState.PUBLISHED:
        raise DomainError(409, "Published release manifest is immutable")
    return current, branch


def list_releases(conn):
    return conn.execute(
        """
        SELECT r.*,m.sha256 AS manifest_sha256,COUNT(l.code) AS retired_link_count
        FROM handbook_releases r LEFT JOIN release_manifests m ON m.release_code=r.code
        LEFT JOIN retired_links l ON l.release_code=r.code
        GROUP BY r.code,m.sha256 ORDER BY r.branch,r.code LIMIT 100
        """
    ).fetchall()
