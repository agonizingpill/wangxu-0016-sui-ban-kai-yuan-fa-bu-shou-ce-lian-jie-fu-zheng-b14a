"""Store versioned guide exports, parsed passages and the current branch-local head."""
from core.errors import DomainError
from domain.branch_registry import find_branch
from domain.markdown_sections import digest, extract, normalize

SECTION_QUERY = """
SELECT s.*, d.branch,d.locale,d.path,d.source_revision,d.document_sha256,
       d.id = (SELECT max(h.id) FROM guide_documents h WHERE h.branch=d.branch
               AND h.locale=d.locale AND h.path=d.path) AS is_current,
       a.checked_by,a.export_ref,a.confirmed_line
FROM guide_sections s JOIN guide_documents d ON d.id=s.document_id
LEFT JOIN anchor_attestations a ON a.section_id=s.id
"""


def install(conn, guide):
    find_branch(conn, guide.branch, lock=True)
    markdown = normalize(guide.markdown)
    parts = extract(markdown)
    checksum = digest(markdown)
    existing = conn.execute(
        """
        SELECT id,document_sha256 FROM guide_documents
        WHERE branch=%s AND locale=%s AND path=%s AND source_revision=%s
        """, (guide.branch, guide.locale, guide.path, guide.source_revision),
    ).fetchone()
    if existing:
        if existing["document_sha256"] != checksum:
            raise DomainError(409, "Stored source revision has different Markdown")
        return {"document_id": existing["id"], "document_sha256": checksum, "reused": True}
    head = conn.execute(
        """
        SELECT source_revision FROM guide_documents WHERE branch=%s AND locale=%s AND path=%s
        ORDER BY id DESC LIMIT 1
        """, (guide.branch, guide.locale, guide.path),
    ).fetchone()
    if (head["source_revision"] if head else None) != guide.expected_previous_revision:
        raise DomainError(409, "Expected previous revision disagrees with the current guide")
    document = conn.execute(
        """
        INSERT INTO guide_documents(branch,locale,path,source_revision,markdown,document_sha256)
        VALUES (%s,%s,%s,%s,%s,%s) RETURNING id
        """, (guide.branch, guide.locale, guide.path, guide.source_revision, markdown, checksum),
    ).fetchone()
    for part in parts:
        conn.execute(
            """
            INSERT INTO guide_sections(document_id,fragment,heading,passage,line_number,passage_sha256)
            VALUES (%s,%s,%s,%s,%s,%s)
            """, (document["id"], part["fragment"], part["heading"], part["passage"],
                  part["line_number"], part["passage_sha256"]),
        )
    return {"document_id": document["id"], "document_sha256": checksum, "reused": False}


def get_section(conn, section_id):
    found = conn.execute(SECTION_QUERY + " WHERE s.id=%s", (section_id,)).fetchone()
    if found is None:
        raise DomainError(404, "Guide passage not found")
    return found


def sections_by_ids(conn, section_ids):
    ids = sorted({int(section_id) for section_id in section_ids})
    if not ids:
        return []
    return conn.execute(
        SECTION_QUERY + " WHERE s.id = ANY(%s) ORDER BY d.path,s.fragment", (ids,),
    ).fetchall()


def current_sections(conn, branch, locale):
    return conn.execute(
        SECTION_QUERY + """
        WHERE d.branch=%s AND d.locale=%s AND NOT EXISTS(
            SELECT 1 FROM guide_documents newer WHERE newer.branch=d.branch
            AND newer.locale=d.locale AND newer.path=d.path AND newer.id>d.id
        )
        ORDER BY d.path,s.fragment LIMIT 500
        """, (branch, locale),
    ).fetchall()
