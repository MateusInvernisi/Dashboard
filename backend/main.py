# backend/main.py
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from .config import API_TITLE, API_VERSION, API_DESCRIPTION

# Routers
from .routes.health import router as health_router
from .routes.kpi_gestao import router as gestao_router
from .routes.kpi_paciente import router as paciente_router
from .routes.pacientes_internados import router as internados_router
from .routes.referenciais import router as referenciais_router
from .routes.debug import router as debug_router

load_dotenv()

app = FastAPI(title=API_TITLE, version=API_VERSION, description=API_DESCRIPTION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# Middleware para anexar a versão da API em todas as respostas
@app.middleware("http")
async def add_version_header(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-API-Version"] = API_VERSION
    return resp

# Inclui as rotas
app.include_router(health_router)
app.include_router(gestao_router)
app.include_router(paciente_router)
app.include_router(internados_router)
app.include_router(referenciais_router)
app.include_router(debug_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
