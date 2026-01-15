from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime

# ---- KPI PACIENTE — CONTRATO ÚNICO ----

# Referências de exames
class RefInfo(BaseModel):
    min: Optional[float] = None
    max: Optional[float] = None
    texto: Optional[str] = None

class ComparacaoInfo(BaseModel):
    penultimo_valor: Optional[Any] = None
    penultimo_data: Optional[str] = None
    trend: str
    delta: Optional[float] = None

class UltimoExame(BaseModel):
    valor: Any
    unidade: str
    flag: str
    data: Optional[str] = None
    ref: RefInfo
    comparacao: ComparacaoInfo

class LabPoint(BaseModel):
    ts: str
    valor: Any

class PontoLab(BaseModel):
    ts: str
    valor: Optional[float] = None
    unidade: Optional[str] = None
    ref_min: Optional[float] = None
    ref_max: Optional[float] = None
    ref_txt: Optional[str] = None
    exam_code: Optional[str] = None
    nome: Optional[str] = None

class HemogramaSeries(BaseModel):
    hb: List[PontoLab] = Field(default_factory=list)
    htc: List[PontoLab] = Field(default_factory=list)
    leucocitos: List[PontoLab] = Field(default_factory=list)

class GasometriaSeries(BaseModel):
    ph: List[PontoLab] = Field(default_factory=list)
    pco2: List[PontoLab] = Field(default_factory=list)
    po2: List[PontoLab] = Field(default_factory=list)
    hco3: List[PontoLab] = Field(default_factory=list)
    lactato: List[PontoLab] = Field(default_factory=list)

class LabsSeries(BaseModel):
    creatinina: List[PontoLab] = Field(default_factory=list)
    ureia: List[PontoLab] = Field(default_factory=list)
    hemograma: HemogramaSeries = Field(default_factory=HemogramaSeries)
    plaquetas: List[PontoLab] = Field(default_factory=list)
    gasometria: GasometriaSeries = Field(default_factory=GasometriaSeries)
    glicemia: List[PontoLab] = Field(default_factory=list)
    series_all: Dict[str, List[PontoLab]] = Field(default_factory=dict)
    series_ultimos7: Dict[str, List[PontoLab]] = Field(default_factory=dict)

class DoDiaItem(BaseModel):
    exam_code: str
    nome: Optional[str] = None
    tipo: Optional[str] = None
    data: str
    valor: Optional[Any] = None
    resultado: Optional[str] = None
    unidade: Optional[str] = None
    flag: str
    ref: RefInfo

class LabsPaciente(BaseModel):
    ultimos: Dict[str, UltimoExame]
    series: LabsSeries
    series_ultimos7: Dict[str, List[LabPoint]] = Field(default_factory=dict)
    do_dia: List[DoDiaItem] = Field(default_factory=list)

class LabsBlock(BaseModel):
    do_dia: List[Dict[str, Any]] = Field(default_factory=list)
    ultimos: Dict[str, Any] = Field(default_factory=dict)
    series: LabsSeries = Field(default_factory=LabsSeries)

# ---- Ventilação ----
class VentPeriodoItem(BaseModel):
    tipo: str
    inicio: Optional[str] = None
    fim: Optional[str] = None
    fonte_fim: str

class VentExtItem(BaseModel):
    ts: str

class VentEpisodio(BaseModel):
    inicio: str
    fim: Optional[str] = None
    dias: float

class VentStats(BaseModel):
    duracao_media_d: float
    duracao_max_d: float
    duracao_min_d: float

class VentJanela(BaseModel):
    dias_vent_7d: float
    dias_vent_14d: float
    dias_vent_28d: float
    vfd_28: float

class VentReint(BaseModel):
    extubacao_ts: str
    reintubacao_ts: str
    horas_ate_reintubacao: Optional[float] = None
    dentro_48h: bool

class VentilacaoPaciente(BaseModel):
    intubado_agora: bool
    tempo_total_d: float
    tempo_episodio_atual_d: Optional[float] = None
    tempo_ate_primeira_intubacao_h: Optional[float] = None
    episodios_count: int
    episodios: List[VentEpisodio] = Field(default_factory=list)
    episodios_stats: VentStats
    janela: VentJanela
    reintubacao_48h_flag: bool
    reintubacoes: List[VentReint] = Field(default_factory=list)
    periodos: List[VentPeriodoItem] = Field(default_factory=list)
    extubacoes: List[VentExtItem] = Field(default_factory=list)

# ---- Dispositivos (retro + KPI) ----
class EpisodioDisp(BaseModel):
    inicio: Optional[str] = None
    fim: Optional[str] = None
    dias: Optional[float] = 0.0

class DispositivoPorTipo(BaseModel):
    tipo: Optional[str] = None
    episodios: List[EpisodioDisp] = Field(default_factory=list)
    dias_encerrados: float = 0.0
    dias_em_uso_agora: float = 0.0
    em_uso_agora: bool = False

class DispositivosPizza(BaseModel):
    encerrados_dias: float = 0.0
    em_uso_dias: float = 0.0

class DispositivosKPI(BaseModel):
    pizza: DispositivosPizza
    por_tipo: List[DispositivoPorTipo] = Field(default_factory=list)

class DispPeriodo(BaseModel):
    inicio: Optional[str] = None
    fim: Optional[str] = None
    fonte_fim: str
    tipo_raw: str

class DispositivosPaciente(BaseModel):
    cvc: List[DispPeriodo] = Field(default_factory=list)
    foley: List[DispPeriodo] = Field(default_factory=list)
    art_line: List[DispPeriodo] = Field(default_factory=list)
    outros: List[DispPeriodo] = Field(default_factory=list)

class DispEpisodio(BaseModel):
    inicio: str
    fim: Optional[str] = None
    dias: float

class DispPorTipo(BaseModel):
    tipo: str
    em_uso_agora: bool
    dias_total: float
    dias_encerrados: float
    dias_em_uso_agora: float
    episodios: List[DispEpisodio] = Field(default_factory=list)

class DispPizza(BaseModel):
    em_uso_dias: float
    encerrados_dias: float

class DispositivosKpi(BaseModel):
    pizza: DispPizza
    por_tipo: List[DispPorTipo] = Field(default_factory=list)

# ---- Antibióticos (retro + KPI) ----
class AntibioticoDotPaciente(BaseModel):
    antibiotico: str
    dot_dias: float

class PeriodoAB(BaseModel):
    inicio: str
    fim: Optional[str] = None

class LinhaTempoAB(BaseModel):
    antibiotico: str
    periodos: List[PeriodoAB] = Field(default_factory=list)

class AntibioticosPaciente(BaseModel):
    dot_por_antibiotico: List[AntibioticoDotPaciente] = Field(default_factory=list)
    linhas_do_tempo: List[LinhaTempoAB] = Field(default_factory=list)

class ConcomitanciaItem(BaseModel):
    par: List[str] = Field(default_factory=list)
    dias: int

class ABResumo(BaseModel):
    dot_total_dias: int
    lot_dias: int
    dias_com_2oumais: int
    max_concomitantes: int
    first_ab_ts: Optional[str] = None
    last_ab_ts: Optional[str] = None
    tempo_ate_primeiro_ab_h: Optional[float] = None
    dias_desde_ultimo_ab: Optional[float] = None

class ABPorClasse(BaseModel):
    classe: str
    dot_dias: int

class ABCalItem(BaseModel):
    data: str
    antibioticos: List[str] = Field(default_factory=list)

class AntibioticosKpi(BaseModel):
    resumo: ABResumo
    por_antibiotico_dot: List[AntibioticoDotPaciente] = Field(default_factory=list)
    por_classe: List[ABPorClasse] = Field(default_factory=list)
    concomitancia: Dict[str, Any]
    calendario_30d: List[ABCalItem] = Field(default_factory=list)

# ---- Paciente (header)
class PacienteInfo(BaseModel):
    nome: Optional[str] = None
    sexo: Optional[str] = None
    data_nascimento: Optional[str] = None

class PacienteMeta(BaseModel):
    versao: str
    gerado_em: datetime

class PacienteKPIResponse(BaseModel):
    id_internacao: str
    id_setor: str
    id_paciente: str
    paciente_info: Optional[PacienteInfo] = None
    admissao_ts: str
    alta_ts: Optional[str] = None
    status: str
    tempo_total_internacao_d: float

    ventilacao: VentilacaoPaciente
    dispositivos: DispositivosPaciente
    dispositivos_kpi: DispositivosKpi
    antibioticos: AntibioticosPaciente
    antibioticos_kpi: AntibioticosKpi
    labs: LabsPaciente
    meta: Optional[PacienteMeta] = None
