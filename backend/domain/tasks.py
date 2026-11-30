"""Dispatch durable offline handbook recommendation tasks."""
from core.errors import DomainError
from domain.ranking_jobs import rank


def run(conn, kind, payload):
    if kind != "rank_handbook_passages":
        raise DomainError(422, "Unknown handbook release job")
    return rank(conn, payload["link_code"], payload.get("corpus"))
