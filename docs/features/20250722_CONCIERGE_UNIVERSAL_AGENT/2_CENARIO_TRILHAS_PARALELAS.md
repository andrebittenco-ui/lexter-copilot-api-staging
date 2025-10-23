# Cenário Avançado: Múltiplas Trilhas Paralelas

## Contexto
Baseado no cenário de mudança de trilha, exploramos como o sistema pode gerenciar múltiplas trilhas ativas simultaneamente, refletindo a prática jurídica real onde casos frequentemente envolvem múltiplas áreas do direito.

## Caso: Assédio + Auxílio-Doença (Trilhas Paralelas)

### Timeline com Múltiplas Trilhas Ativas

| **#** | **Mensagem do Usuário** | **Classificações** | **Estado do Sistema** | **Ação do Agente** |
|-------|-------------------------|--------------------|-----------------------|-------------------|
| 1-4 | *[Conversa inicial sobre assédio]* | **Trabalhista**: 90% | **Trilha Única**: trabalhista_assedio | *[Coleta evidências de assédio]* |
| 5 | "Isso começou depois que pedi afastamento médico por depressão" | **Trabalhista**: 75%<br/>**Previdenciário**: 85% | **⚠️ MÚLTIPLAS TRILHAS DETECTADAS** | "Entendi! Você tem dois problemas conectados. Posso te ajudar com ambos?" |
| 6 | "A empresa negou o afastamento e disse que eu estava 'inventando'" | **Trabalhista**: 80%<br/>**Previdenciário**: 90% | **TRILHAS PARALELAS ATIVADAS**<br/>🎯 Primary: previdenciario_auxilio<br/>🔗 Secondary: trabalhista_assedio | **PROPOSTA DE ESTRATÉGIA INTEGRADA**<br/>"Perfeito! Vou te ajudar com uma estratégia em duas frentes: 1) Garantir seu auxílio-doença (urgente) 2) Processo trabalhista (usando o auxílio como evidência). Concorda?" |
| 7 | "Sim, faz sentido. Por onde começamos?" | **Estratégia**: Aceita | **TRILHAS PARALELAS ATIVAS**<br/>📍 Current Focus: previdenciario_auxilio<br/>🔄 Background: trabalhista_assedio | **COORDENAÇÃO DE TRILHAS**<br/>"Vamos começar pelo auxílio-doença porque é mais urgente. Você já deu entrada no INSS? Enquanto isso, vou preparar a estratégia trabalhista em paralelo." |

## Estados Técnicos: Sistema Multi-Trilha

### Estrutura de Estado Expandida
```python
class MultiTrackAgentState(BaseModel):
    """Estado do agente com suporte a múltiplas trilhas ativas."""

    # Trilha principal (foco atual)
    primary_track: BenefitTrack

    # Trilhas secundárias (em background)
    secondary_tracks: List[BenefitTrack] = []

    # Coordenação entre trilhas
    track_relationships: Dict[str, TrackRelationship] = {}

    # Contexto compartilhado entre trilhas
    shared_context: Dict[str, Any] = {}

    # Estratégia integrada
    integrated_strategy: Optional[IntegratedStrategy] = None

class BenefitTrack(BaseModel):
    """Uma trilha específica de benefício."""
    track_id: str
    benefit_type: BenefitType
    current_stage: str
    confidence: float
    status: TrackStatus  # ACTIVE, BACKGROUND, PAUSED, COMPLETED
    collected_info: Dict[str, Any] = {}
    priority: int = 1  # 1 = highest priority

class TrackRelationship(BaseModel):
    """Relacionamento entre duas trilhas."""
    type: RelationshipType  # COMPLEMENTARY, COMPETITIVE, SEQUENTIAL
    strength: float  # 0.0 a 1.0
    description: str
    shared_evidence: List[str] = []

class IntegratedStrategy(BaseModel):
    """Estratégia coordenada para múltiplas trilhas."""
    name: str
    description: str
    execution_order: List[StrategyStep]
    expected_timeline: str
    success_metrics: Dict[str, Any]
```

### Estado Exemplo: Trilhas Paralelas Ativas
```python
agent_state = {
    "primary_track": {
        "track_id": "previdenciario_auxilio_001",
        "benefit_type": "DISABILITY_AID",
        "current_stage": "medical_evidence_collection",
        "confidence": 0.90,
        "status": "ACTIVE",
        "priority": 1,
        "collected_info": {
            "medical_condition": "depression",
            "work_related": True,
            "has_medical_report": True,
            "inss_denied": True
        }
    },
    "secondary_tracks": [{
        "track_id": "trabalhista_assedio_001",
        "benefit_type": "TRABALHISTA",
        "current_stage": "evidence_documentation",
        "confidence": 0.80,
        "status": "BACKGROUND",
        "priority": 2,
        "collected_info": {
            "harassment_duration": "6 months",
            "witnesses": True,
            "evidence_emails": True,
            "hr_aware": True,
            "started_after_medical_request": True  # 🔗 CONEXÃO!
        }
    }],
    "track_relationships": {
        "previdenciario_auxilio_001_trabalhista_assedio_001": {
            "type": "COMPLEMENTARY",
            "strength": 0.95,
            "description": "Assédio iniciou após pedido médico - evidência de retaliação",
            "shared_evidence": [
                "medical_report_date",
                "harassment_start_date",
                "employer_response_to_medical_request"
            ]
        }
    },
    "shared_context": {
        "employer_name": "Empresa XYZ",
        "employment_start_date": "2020-01-01",
        "medical_condition_onset": "2023-12-01",
        "medical_request_date": "2024-01-15",
        "harassment_start_date": "2024-01-20",  # 🚨 5 dias depois!
        "key_timeline": "Assédio iniciou 5 dias após pedido médico"
    },
    "integrated_strategy": {
        "name": "Estratégia Dupla: Auxílio + Indenização",
        "description": "Usar vitória no auxílio-doença para fortalecer caso trabalhista",
        "execution_order": [
            {
                "step": 1,
                "action": "Conseguir auxílio-doença via INSS",
                "timeline": "30-60 dias",
                "impact_on_other_tracks": "Fortalece nexo causal do assédio"
            },
            {
                "step": 2,
                "action": "Processar empresa por assédio moral",
                "timeline": "90-180 dias",
                "evidence_from_step1": "Decisão favorável do INSS comprova nexo trabalho-doença"
            }
        ],
        "expected_timeline": "6-12 meses para resolução completa",
        "success_metrics": {
            "primary_goal": "Auxílio-doença concedido",
            "secondary_goal": "Indenização por danos morais",
            "combined_value": "Renda mensal + indenização única"
        }
    }
}
```

## Lógica de Coordenação de Trilhas

### 1. Detecção de Relacionamentos
```python
def detect_track_relationships(tracks: List[BenefitTrack]) -> Dict[str, TrackRelationship]:
    """Detecta relacionamentos entre trilhas ativas."""
    relationships = {}

    for i, track1 in enumerate(tracks):
        for track2 in tracks[i+1:]:
            relationship = analyze_track_relationship(track1, track2)
            if relationship.strength > 0.5:  # Relacionamento significativo
                key = f"{track1.track_id}_{track2.track_id}"
                relationships[key] = relationship

    return relationships

def analyze_track_relationship(track1: BenefitTrack, track2: BenefitTrack) -> TrackRelationship:
    """Analisa o relacionamento entre duas trilhas."""

    # Exemplo: Trabalhista + Previdenciário
    if (track1.benefit_type == "TRABALHISTA" and
        track2.benefit_type == "DISABILITY_AID"):

        # Verifica se há timeline suspeito
        if ("harassment_start_date" in track1.collected_info and
            "medical_request_date" in track2.collected_info):

            return TrackRelationship(
                type="COMPLEMENTARY",
                strength=0.95,
                description="Possível retaliação por questão médica",
                shared_evidence=["timeline", "employer_response", "medical_evidence"]
            )

    return TrackRelationship(type="INDEPENDENT", strength=0.0, description="Sem relação detectada")
```

### 2. Priorização Dinâmica
```python
def update_track_priorities(state: MultiTrackAgentState) -> MultiTrackAgentState:
    """Atualiza prioridades baseado em urgências e relacionamentos."""

    # Regras de priorização
    for track in [state.primary_track] + state.secondary_tracks:

        # Urgência temporal
        if track.benefit_type == "DISABILITY_AID":
            track.priority = max(track.priority - 2, 1)  # Mais urgente

        # Prazo prescricional
        elif track.benefit_type == "TRABALHISTA":
            # Verifica se está próximo de prescrever
            if days_until_prescription(track) < 90:
                track.priority = 1  # Máxima urgência

    # Reordena trilhas por prioridade
    all_tracks = [state.primary_track] + state.secondary_tracks
    all_tracks.sort(key=lambda x: x.priority)

    state.primary_track = all_tracks[0]
    state.secondary_tracks = all_tracks[1:]

    return state
```

### 3. Geração de Contexto Integrado
```python
def generate_integrated_prompt(state: MultiTrackAgentState) -> str:
    """Gera prompt que considera todas as trilhas ativas."""

    primary = state.primary_track
    secondary = state.secondary_tracks

    prompt = f"""
🎯 TRILHA PRINCIPAL: {primary.benefit_type}
Etapa atual: {primary.current_stage}
Confiança: {primary.confidence:.0%}

"""

    if secondary:
        prompt += "🔗 TRILHAS SECUNDÁRIAS:\n"
        for track in secondary:
            prompt += f"- {track.benefit_type} (background, {track.confidence:.0%})\n"

    # Adiciona relacionamentos
    if state.track_relationships:
        prompt += "\n⚡ CONEXÕES IDENTIFICADAS:\n"
        for rel_id, relationship in state.track_relationships.items():
            if relationship.strength > 0.7:
                prompt += f"- {relationship.description} (força: {relationship.strength:.0%})\n"

    # Estratégia integrada
    if state.integrated_strategy:
        prompt += f"\n📋 ESTRATÉGIA INTEGRADA: {state.integrated_strategy.name}\n"
        prompt += f"{state.integrated_strategy.description}\n"

    return prompt
```

## Exemplos de Respostas do Agente

### Resposta Coordenada (Trilhas Paralelas)
```
🎯 **ESTRATÉGIA DUPLA IDENTIFICADA**

Analisando seu caso, vejo duas questões conectadas:

**1. AUXÍLIO-DOENÇA (Prioridade 1 - Urgente)**
- Você tem direito ao benefício
- A empresa não pode negar algo que é direito seu
- Vamos protocolar no INSS imediatamente

**2. PROCESSO TRABALHISTA (Paralelo)**
- O timing é suspeito: assédio começou APÓS seu pedido médico
- Isso pode ser retaliação (crime!)
- Vamos documentar tudo para usar depois

**VANTAGEM DA ESTRATÉGIA DUPLA:**
✅ Se o INSS conceder o auxílio → comprova que sua condição é real
✅ Isso fortalece MUITO o processo contra a empresa
✅ Resultado: Renda mensal + indenização por danos morais

**PRÓXIMOS PASSOS:**
1. Foco no auxílio-doença (30-60 dias)
2. Paralelamente, coleto evidências do assédio
3. Após vitória no INSS → processo trabalhista

Concorda com essa estratégia integrada?
```

## Benefícios da Abordagem Multi-Trilha

### ✅ **Para o Cliente**
- Estratégia mais robusta e realista
- Maximiza chances de sucesso em ambas as frentes
- Aproveita sinergias entre casos relacionados
- Timeline mais eficiente

### ✅ **Para o Escritório**
- Demonstra expertise jurídica avançada
- Aumenta valor percebido pelo cliente
- Maior probabilidade de honorários em múltiplos casos
- Diferenciação competitiva

### ✅ **Para o Sistema**
- Mais próximo da realidade jurídica
- Aproveitamento inteligente de informações coletadas
- Redução de retrabalho
- Melhor experiência do usuário

## Métricas de Sucesso Multi-Trilha

1. **Taxa de Identificação de Relacionamentos**: > 85%
2. **Aceitação de Estratégias Integradas**: > 80%
3. **Redução de Tempo de Triagem**: > 40% (vs. trilhas sequenciais)
4. **Satisfação do Cliente**: > 95% (estratégia mais completa)
5. **Conversão em Casos**: > 70% para trilha principal + > 50% para secundárias
