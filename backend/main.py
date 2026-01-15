from fastapi import FastAPI, Depends, Request
from .routes.health import router as health_router
from .routes.auth import router as auth_router
from .routes.kpi_gestao import router as gestao_router
from .routes.kpi_paciente import router as paciente_router
from .routes.pacientes_internados import router as internados_router
from .routes.referenciais import router as referenciais_router
from .config import API_VERSION
# from .routes.debug import router as debug_router   # opcional
from .deps import get_current_user

app = FastAPI(title="KPIs CTI API")

@app.middleware("http")
async def add_version_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-API-Version"] = API_VERSION
    return response

# Público
app.include_router(health_router)
app.include_router(auth_router)

# Protegido (exige Bearer token)
app.include_router(gestao_router,        dependencies=[Depends(get_current_user)])
app.include_router(paciente_router,      dependencies=[Depends(get_current_user)])
app.include_router(internados_router,    dependencies=[Depends(get_current_user)])
app.include_router(referenciais_router,  dependencies=[Depends(get_current_user)])
# app.include_router(debug_router, dependencies=[Depends(get_current_user)])
