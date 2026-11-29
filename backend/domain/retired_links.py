"""Capture source heading evidence from the release's retirement queue."""
from core.errors import DomainError
from domain.release_register import lock_draft


def record(conn, release_code, link, actor):
    lock_draft(conn, release_code)
    if not link.context.strip():
        raise DomainError(422, "Retired link needs meaningful migration context")
    return conn.execute(
        """
        INSERT INTO retired_links(code,release_code,locale,old_path,old_fragment,context,recorded_by)
        VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *
        """, (link.code, release_code, link.locale, link.old_path, link.old_fragment, link.context.strip(), actor),
    ).fetchone()


def get_link(conn, code):
    result = conn.execute("SELECT * FROM retired_links WHERE code=%s", (code,)).fetchone()
    if result is None:
        raise DomainError(404, "Retired link not found")
    return result


def list_for_release(conn, release_code):
    return conn.execute(
        """
        SELECT l.*,s.section_id AS selected_section
        FROM retired_links l LEFT JOIN link_substitutions s ON s.link_code=l.code
        WHERE l.release_code=%s ORDER BY l.locale,l.old_path,l.old_fragment
        """, (release_code,),
    ).fetchall()


def retired_targets(conn, release_code, locale):
    rows = conn.execute(
        "SELECT old_path,old_fragment FROM retired_links WHERE release_code=%s AND locale=%s",
        (release_code, locale),
    ).fetchall()
    return {(row["old_path"], row["old_fragment"]) for row in rows}
