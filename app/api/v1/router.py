from fastapi import APIRouter

from app.api.v1.endpoints import auth, health, users, groups, spaces, reservations, categories, objects, loans, invitations, guest_pass, access_events, incidents, reports, alerts, addresses

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/api/v1", tags=["auth"])
api_router.include_router(users.router, prefix="/api/v1", tags=["users"])
api_router.include_router(groups.router, prefix="/api/v1", tags=["groups"])
api_router.include_router(spaces.router, prefix="/api/v1", tags=["spaces"])
api_router.include_router(reservations.router, prefix="/api/v1", tags=["reservations"])
api_router.include_router(categories.router, prefix="/api/v1", tags=["categories"])
api_router.include_router(objects.router, prefix="/api/v1", tags=["objects"])
api_router.include_router(loans.router, prefix="/api/v1", tags=["loans"])
api_router.include_router(invitations.router, prefix="/api/v1", tags=["invitations"])
api_router.include_router(guest_pass.router, prefix="/api/v1", tags=["guest-pass"])
api_router.include_router(access_events.router, prefix="/api/v1", tags=["access-events"])
api_router.include_router(incidents.router, prefix="/api/v1", tags=["incidents"])
api_router.include_router(reports.router, prefix="/api/v1", tags=["reports"])
api_router.include_router(alerts.router, prefix="/api/v1", tags=["alerts", "views"])
api_router.include_router(addresses.router, prefix="/api/v1", tags=["addresses"])
