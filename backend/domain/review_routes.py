"""Rank passages for retired URLs and record maintainer link confirmations."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import ranking_jobs, substitutions
from domain.contracts import Confirmation

router = APIRouter(tags=["候选链接复证"])


@router.post("/retirements/{link_code}/ranking", status_code=202)
def shortlist(link_code: str, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return ranking_jobs.request_ranking(conn, link_code)


@router.post("/retirements/{link_code}/confirmation", status_code=201)
def confirmation(link_code: str, body: Confirmation, actor=Depends(allow("admin"))):
    with transaction() as conn:
        return substitutions.confirm(conn, link_code, body, actor["username"])
