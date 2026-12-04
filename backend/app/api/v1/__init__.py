from fastapi import APIRouter

from app.api.v1 import (
    ai,
    analytics,
    anomalies,
    approvals,
    auth,
    dashboards,
    data_sources,
    devices,
    knowledge,
    prompts,
    reports,
    telemetry,
    workflows,
    workspaces,
    ws_telemetry,
)

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(workspaces.router)
api_v1_router.include_router(devices.router)
api_v1_router.include_router(data_sources.router)
api_v1_router.include_router(telemetry.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(anomalies.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(workflows.router)
api_v1_router.include_router(ws_telemetry.router)
api_v1_router.include_router(dashboards.router)
api_v1_router.include_router(ai.router)
api_v1_router.include_router(approvals.router)
api_v1_router.include_router(prompts.router)
api_v1_router.include_router(knowledge.router)
