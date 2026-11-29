"""Mount the guide catalog, migrations and release sign-off APIs."""
from fastapi import APIRouter

from domain import catalog_routes, release_routes, review_routes

router = APIRouter()
for subrouter in (catalog_routes.router, release_routes.router, review_routes.router):
    router.include_router(subrouter)
