# -*- coding: utf-8 -*-
import requests
from requests.exceptions import HTTPError
from configuracao import obter_api_base

API_BASE = obter_api_base().rstrip("/")

def _get(path: str, params: dict | None = None, timeout: int = 30) -> dict:
    url = f"{API_BASE}{'' if path.startswith('/') else '/'}{path}"
    r = requests.get(url, params=params or {}, timeout=timeout)
    r.raise_for_status()
    return r.json()

# -----------------------------
# Referenciais
# -----------------------------
def carregar_setores() -> list[dict]:
    """Retorna lista de setores no formato [{'id_setor','nome'}, ...]."""
    data = _get("/kpi/setores", timeout=20)
    return data.get("setores", [])

# -----------------------------
# KPI Gestão
# -----------------------------
def obter_kpi_gestao(setor: str, inicio: str, fim: str, persistir: bool = True) -> dict:
    params = {"setor": setor, "inicio": inicio, "fim": fim, "persistir": str(persistir).lower()}
    return _get("/kpi/gestao", params=params, timeout=120)

# -----------------------------
# KPI Paciente
# -----------------------------
def obter_kpi_paciente(id_internacao: str) -> dict:
    return _get(f"/kpi/paciente/{id_internacao}", timeout=60)

def listar_ids_internados(setor: str, limit: int = 200, campo: str = "id_internacao") -> list[str]:
    """
    NOVO: retorna apenas IDs das internações abertas.
    - campo = 'id_internacao' (padrão) ou 'id_paciente'
    """
    params = {"setor": setor, "limit": limit}
    if campo in ("id_internacao", "id_paciente"):
        params["campo"] = campo
    data = _get("/kpi/pacientes/internados_ids", params, timeout=20)
    return data.get("ids", [])
