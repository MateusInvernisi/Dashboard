# streamlit/servicos/api.py
from __future__ import annotations

import requests
import streamlit as st
from urllib.parse import quote

# Importa util da autenticação
from servicos.auth import API_BASE, headers_auth, is_authenticated, logout

# Exporte somente estes símbolos (garante que o import ache os nomes)
__all__ = [
    "carregar_setores",
    "listar_ids_internados",
    "obter_kpi_paciente",
    "obter_kpi_gestao",
]

# Sessão HTTP compartilhada
_session = requests.Session()
_session.headers.update({"Accept": "application/json"})
_DEF_TIMEOUT = 20


def _merge_headers(extra: dict | None = None) -> dict:
    """Mescla Authorization com headers extras."""
    h = dict(headers_auth())
    if extra:
        h.update(extra)
    return h


def _request(method: str, path: str, *, params=None, timeout: int = _DEF_TIMEOUT):
    """Wrapper GET/POST… enviando sempre o Authorization e tratando 401."""
    if not is_authenticated():
        # falha cedo se não tiver token
        raise RuntimeError("Não autenticado.")
    url = f"{API_BASE}{path}"
    r = _session.request(method, url, params=params, headers=_merge_headers(), timeout=timeout)
    if r.status_code == 401:
        # token inválido/expirado: encerra sessão e rerun
        st.warning("Sessão expirada ou não autorizada. Faça login novamente.")
        logout()
    r.raise_for_status()
    return r


# -----------------------------
# Referenciais
# -----------------------------
def carregar_setores():
    """
    GET /kpi/setores -> {setores:[{id_setor,nome}]}
    Retorna lista ([] se vazio).
    """
    resp = _request("GET", "/kpi/setores")
    data = resp.json() or {}
    return data.get("setores", [])


# -----------------------------
# KPI Paciente
# -----------------------------
def listar_ids_internados(setor: str = "", limit: int = 50):
    """
    GET /kpi/pacientes/internados?setor&limit -> {pacientes:[...]}
    """
    params = {"limit": limit}
    if setor:
        params["setor"] = setor
    resp = _request("GET", "/kpi/pacientes/internados", params=params)
    data = resp.json() or {}
    return data.get("pacientes", [])


def obter_kpi_paciente(id_internacao: str):
    """
    GET /kpi/paciente/{id}
    """
    safe_id = quote(str(id_internacao), safe="")
    resp = _request("GET", f"/kpi/paciente/{safe_id}", timeout=30)
    return resp.json()


# -----------------------------
# KPI Gestão
# -----------------------------
def obter_kpi_gestao(setor: str, inicio: str, fim: str, persistir: bool = False):
    """
    GET /kpi/gestao?setor&inicio&fim&persistir
    """
    params = {
        "setor": setor,
        "inicio": inicio,
        "fim": fim,
        "persistir": str(persistir).lower(),
    }
    resp = _request("GET", "/kpi/gestao", params=params, timeout=60)
    return resp.json()
