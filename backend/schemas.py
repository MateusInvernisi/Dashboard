# backend/schemas.py
from typing import List, Dict, Optional, Any
from pydantic import BaseModel

# -------------- Health --------------
class HealthResponse(BaseModel):
    status: str
    db: str
    version: str
    detail: Optional[str] = None

# -------------- Referenciais (Setores) --------------
class SetorItem(BaseModel):
    id_setor: str
    nome: str

class SetoresResponse(BaseModel):
    setores: List[SetorItem]

# -------------- KPI Gestão --------------
class Periodo(BaseModel):
    inicio: str  # ISO-8601
    fim: str     # ISO-8601

class CoorteInfo(BaseModel):
    criterio: str
    pacientes_no_periodo: int

class LosPeriodoSetor(BaseModel):
    media_d: float
    mediana_d: float
    p90_d: float
    pacientes_no_periodo: int

class LosPorAltaNoPeriodo(BaseModel):
    media_d: float
    mediana_d: float
    p90_d: float
    quantidade_saidas: int

class Mortalidade(BaseModel):
    obitos: int
    saidas: int
    taxa: float

class Readmissao48h(BaseModel):
    readmissoes: int
    altas: int
    taxa: float

class Reintubacao48h(BaseModel):
    reintubacoes: int
    extubacoes: int
    taxa: float

class DestinoAltaItem(BaseModel):
    destino: str
    quantidade: int
    percentual: float

class GeralKpi(BaseModel):
    los_periodo_setor: LosPeriodoSetor
    los_por_alta_no_periodo: LosPorAltaNoPeriodo
    mortalidade: Mortalidade
    readmissao_48h: Readmissao48h
    reintubacao_48h: Reintubacao48h
    destino_alta: List[DestinoAltaItem]

class AntibioticoRankingItem(BaseModel):
    antibiotico: str
    dot_total_d: float
    pacientes_expostos: int

class AntibioticoDotItem(BaseModel):
    antibiotico: str
    dot_total_d: float

class AntibioticosKpi(BaseModel):
    ranking: List[AntibioticoRankingItem]
    dot_por_antibiotico: List[AntibioticoDotItem]

class TempoAteIntubacaoH(BaseModel):
    media_h: float
    mediana_h: float
    p90_h: float
    quantidade_intubados: int

class TempoVentPeriodo(BaseModel):
    media_d: float
    mediana_d: float
    p90_d: float
    quantidade_ventilados: int

class ProporcaoPacVent(BaseModel):
    pacientes_ventilados: int
    total_pacientes: int
    percentual: float

class UtilizacaoCVC(BaseModel):
    cvc_days: int
    patient_days: int
    percentual: float

class PacientesComCVC(BaseModel):
    pacientes: int
    total_pacientes: int
    percentual: float

class UtilizacaoFoley(BaseModel):
    foley_days: int
    patient_days: int
    percentual: float

class PacientesComFoley(BaseModel):
    pacientes: int
    total_pacientes: int
    percentual: float

class UtilizacaoArtLine(BaseModel):
    art_line_days: int
    patient_days: int
    percentual: float

class PacientesComArtLine(BaseModel):
    pacientes: int
    total_pacientes: int
    percentual: float

class DispositivosKpi(BaseModel):
    tempo_ate_intubacao_h: TempoAteIntubacaoH
    tempo_ventilacao_no_periodo: TempoVentPeriodo
    proporcao_pacientes_ventilados: ProporcaoPacVent
    utilizacao_cvc: UtilizacaoCVC
    pacientes_com_cvc: PacientesComCVC
    utilizacao_foley: UtilizacaoFoley
    pacientes_com_foley: PacientesComFoley
    utilizacao_art_line: UtilizacaoArtLine
    pacientes_com_art_line: PacientesComArtLine

class GestaoKPIResponse(BaseModel):
    periodo: Periodo
    id_setor: str
    coorte: CoorteInfo
    geral: GeralKpi
    antibioticos: AntibioticosKpi
    dispositivos: DispositivosKpi

# -------------- KPI Paciente --------------
class VentPeriodoItem(BaseModel):
    tipo: str
    inicio: Optional[str] = None
    fim: Optional[str] = None
    fonte_fim: str

class VentExtItem(BaseModel):
    ts: str

class VentilacaoPaciente(BaseModel):
    tempo_total_d: float
    tempo_ate_primeira_intubacao_h: Optional[float] = None
    periodos: List[VentPeriodoItem]
    extubacoes: List[VentExtItem]
    reintubacao_48h_flag: bool

class DispPeriodo(BaseModel):
    inicio: Optional[str] = None
    fim: Optional[str] = None
    fonte_fim: str
    tipo_raw: str

class DispositivosPaciente(BaseModel):
    cvc: List[DispPeriodo]
    foley: List[DispPeriodo]
    art_line: List[DispPeriodo]
    outros: List[DispPeriodo]

class AntibioticoDotPaciente(BaseModel):
    antibiotico: str
    dot_dias: float

class PeriodoAB(BaseModel):
    inicio: str
    fim: str

class LinhaTempoAB(BaseModel):
    antibiotico: str
    periodos: List[PeriodoAB]

class AntibioticosPaciente(BaseModel):
    dot_por_antibiotico: List[AntibioticoDotPaciente]
    linhas_do_tempo: List[LinhaTempoAB]

class UltimoExame(BaseModel):
    valor: Any
    unidade: str
    flag: str
    data: Optional[str] = None

class LabPoint(BaseModel):
    ts: str
    valor: Any

class HemogramaSeries(BaseModel):
    hb: List[LabPoint] = []
    htc: List[LabPoint] = []
    leucocitos: List[LabPoint] = []

class GasometriaSeries(BaseModel):
    ph: List[LabPoint] = []
    pco2: List[LabPoint] = []
    po2: List[LabPoint] = []
    hco3: List[LabPoint] = []
    lactato: List[LabPoint] = []

class LabsSeries(BaseModel):
    creatinina: List[LabPoint] = []
    ureia: List[LabPoint] = []
    hemograma: HemogramaSeries
    plaquetas: List[LabPoint] = []
    gasometria: GasometriaSeries
    glicemia: List[LabPoint] = []

class LabsPaciente(BaseModel):
    ultimos: Dict[str, UltimoExame]
    series: LabsSeries

class PacienteKPIResponse(BaseModel):
    id_internacao: str
    id_setor: str
    id_paciente: str
    admissao_ts: str
    alta_ts: Optional[str] = None
    status: str
    tempo_total_internacao_d: float
    ventilacao: VentilacaoPaciente
    dispositivos: DispositivosPaciente
    antibioticos: AntibioticosPaciente
    labs: LabsPaciente

# -------------- Lista de internados --------------
class PacienteInternadoItem(BaseModel):
    id_internacao: str
    id_paciente: Optional[str] = None
    admissao_ts: Optional[str] = None
    nome: Optional[str] = None

class PacientesInternadosResponse(BaseModel):
    pacientes: List[PacienteInternadoItem]
