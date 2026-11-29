"""Register supported documentation branches and their accountable maintainers."""
from core.errors import DomainError


def find_branch(conn, code, *, lock=False):
    sql = "SELECT * FROM handbook_branches WHERE code=%s"
    if lock:
        sql += " FOR UPDATE"
    row = conn.execute(sql, (code,)).fetchone()
    if row is None:
        raise DomainError(404, "Supported handbook branch not found")
    return row


def register(conn, branch):
    maintainer = conn.execute(
        "SELECT 1 FROM users WHERE username=%s AND active AND role='admin'", (branch.maintainer,),
    ).fetchone()
    if not maintainer:
        raise DomainError(409, "The maintainer must be an active release administrator")
    return conn.execute(
        "INSERT INTO handbook_branches(code,product,maintainer) VALUES (%s,%s,%s) RETURNING *",
        (branch.code, branch.product, branch.maintainer),
    ).fetchone()


def require_maintainer(branch, actor):
    if actor != branch["maintainer"]:
        raise DomainError(403, "The support branch maintainer must authorize this action")
