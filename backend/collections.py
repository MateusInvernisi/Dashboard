from typing import Dict, List
from .utils.common import resolve_col

# Mapa centralizado de coleções (ordem = prioridade)
COLLECTIONS: Dict[str, List[str]] = {
    "ESTADAS_SETOR":          ["cti.estadas_setor", "estadas_setor"],
    "INTERNACOES":            ["cti.internacoes", "internacoes"],
    "PACIENTE_DIA":           ["cti.paciente_dia_setor", "paciente_dia_setor"],
    "ANTIBIOTICOS_USO":       ["cti.antibioticos_uso", "antibioticos_uso"],
    "ANTIBIOTICO_PERIODOS":   ["cti.antibiotico_periodos", "antibiotico_periodos"],

    "VENTILACAO":             ["cti.ventilacao", "ventilacao"],
    "LAB_RESULTS":            ["cti.lab_results", "lab_results", "labs"],
    "LAB_EXAM_CATALOG":       ["cti.lab_exam_catalog", "lab_exam_catalog"],

    "KPI_GESTAO":             ["cti.kpi_cti_gestao", "kpi_cti_gestao"],
    "PACIENTES":              ["cti.pacientes", "pacientes"],
}

def col(db, key: str) -> str:
    """
    Retorna o nome de coleção resolvido no banco, conforme a chave em COLLECTIONS.
    """
    candidates = COLLECTIONS.get(key)
    if not candidates:
        raise KeyError(f"Chave de coleção desconhecida: {key}")
    return resolve_col(db, candidates)
