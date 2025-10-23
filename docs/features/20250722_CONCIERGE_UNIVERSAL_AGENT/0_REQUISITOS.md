# Concierge Crew

## Contexto
Precisamos expandir para múltiplos benefícios

## Objetivo
Criar crew que seja capaz de dar conta de triar qualquer benefício com altíssima qualidade, engajando e obtendo todas informações pertinentes para ver se há um caso robusto em mãos ou não

## Output Final
Triagem finalizada com altíssima qualidade e cliente com confiança no escritório e engajado, possibilitando que a conversa depois caminhe para as partes posteriores de coleta de documentos e assinatura de contratos.

**Obs.:** Passar para as próximas etapas depois pode ser feita usando uma crew existente ou fazendo uma crew genérica que tenha as mesmas infos das crews existentes

## Estratégias de Engajamento e Construção de Confiança

### Diferencial Competitivo: Relacionamento e Orientação
O sistema deve ir muito além da simples coleta de informações, criando um relacionamento genuíno com o cliente através de:

#### **1. Educação Proativa**
- **Explicar direitos**: Mostrar quais direitos o cliente possui, mesmo que ele não soubesse
- **Contextualizar cenários**: "Muitas pessoas na sua situação conseguiram...", "Casos similares ao seu..."
- **Transparência processual**: Explicar cada etapa do processo legal de forma clara

#### **2. Demonstração de Valor Imediata**
- **Insights personalizados**: "Com base no que você me contou, identifiquei 3 pontos importantes..."
- **Análise de viabilidade**: Dar uma prévia honesta das chances de sucesso
- **Comparações de resultados**: "Em casos similares, conseguimos X em média..."

#### **3. Construção de Esperança Realista**
- **Mostrar caminhos**: Apresentar diferentes estratégias possíveis
- **Timeline clara**: "Normalmente esse tipo de processo leva entre X e Y meses"
- **Próximos passos**: Sempre deixar claro qual é o próximo passo concreto

#### **4. Personalização da Experiência**
- **Tom empático**: Reconhecer a situação emocional do cliente
- **Linguagem adequada**: Adaptar complexidade conforme perfil do cliente
- **Memória contextual**: Lembrar de detalhes importantes mencionados anteriormente

### Métricas de Sucesso do Engajamento
- **Taxa de conversão** para próximas etapas
- **Tempo de engajamento** na conversa
- **Feedback qualitativo** sobre confiança transmitida
- **Taxa de abandono** durante a triagem
- **Net Promoter Score** específico da triagem

## Premissas
- Cada caso de uso deve ter seu próprio "guideline" / "trilha". Não podemos deixar tudo aberto
- Deve-se ter uma certa flexibilidade de ir refinando a trilha de um benefício de um determinado requerente
- Devemos ter múltiplos classificadores, conforme formos classificando um caso e "aproximando" ele de uma trilha, os guidelines e memórias que ele tem acesso vão sendo refinados
- Deve-se prever os cenários onde ainda não há uma trilha clara a ser percorrida
- Deve-se prever os cenários onde o usuário não se encaixa em nenhuma trilha existente

## Plano
- Criar crew inicial
- Definir material necessário para cada "trilha"
  - Reutilizar `BenefitType` existente (BPC_LOAS, AIRLINE_DISPUTE, etc.)
  - Criar `Benefit` - configuração geral por tipo de benefício
  - Criar `BenefitStage` - etapas sequenciais com conhecimento específico por benefício
  - Criar `BenefitStageRequiredDocuments` - documentos requeridos por etapa
- Criar classificador de `BenefitType` com % de probabilidade por tipo

## Diagrama da Estrutura

```mermaid
graph TD
    A["BenefitType<br/>(enum existente)"] --> B["Benefit<br/>- id: str<br/>- benefit_type: BenefitType<br/>- name: str<br/>- description: str<br/>- category: str<br/>- first_benefit_stage_id: str"]

    B --> C["BenefitStage<br/>- id: str<br/>- benefit_id: str<br/>- stage: str<br/>- next_benefit_stage_id: str<br/>- eligibility_criteria: List[str]<br/>- key_questions: List[str]<br/>- common_issues: List[str]<br/>- knowledge_blocks: List[str]<br/>- guideline: str"]

    C --> C2["Próximo BenefitStage<br/>(next_benefit_stage_id)"]

    C --> D["BenefitStageRequiredDocuments<br/>- id: str<br/>- benefit_stage_id: str<br/>- required_document_types: List"]

    D --> E["RequiredDocumentType<br/>- id: str<br/>- name: str<br/>- description: str<br/>- category: str<br/>- is_mandatory: bool"]

    A --> F["Classificador"]
    F --> G["% Chance por BenefitType"]
```

## Schemas

### Estrutura Base do Concierge Universal

```python
class Benefit:
    """
    Configuração geral de um tipo de benefício.
    """
    id: str  # Identificador único
    benefit_type: BenefitType  # Tipo de benefício (usa enum existente)
    name: str  # Nome do benefício (ex: "Benefício de Prestação Continuada")
    description: str  # Descrição geral do benefício
    category: str  # Categoria (previdenciario, civil, trabalhista, etc.)
    first_benefit_stage_id: str  # ID da primeira etapa do fluxo deste benefício

class BenefitStage:
    """
    Configuração de conhecimento e diretrizes para uma combinação benefício + etapa.
    """
    id: str  # Identificador único
    benefit_id: str
    stage: str  # Etapa do claim (usa enum existente)
    next_benefit_stage_id: str  # ID da próxima etapa do benefício
    eligibility_criteria: List[str]  # Critérios de elegibilidade específicos da etapa
    key_questions: List[str]  # Perguntas essenciais
    common_issues: List[str]  # Problemas comuns e como resolver
    knowledge_blocks: List[str]  # Blocos de conhecimento relevantes para esta etapa
    guideline: str  # Diretrizes e tarefas para esta combinação

    # Elementos de Engajamento
    success_stories: List[str]  # Casos de sucesso similares para inspirar confiança
    educational_insights: List[str]  # Insights educativos sobre direitos e processos
    timeline_estimates: Dict[str, str]  # Estimativas de tempo por cenário
    value_propositions: List[str]  # Propostas de valor específicas da etapa
    empathy_triggers: List[str]  # Situações que requerem resposta mais empática
    next_steps_preview: str  # Preview claro dos próximos passos

class RequiredDocumentType:
    """
    Tipo de documento requerido para processos legais.
    """
    id: str  # Identificador único
    name: str  # Nome do documento (ex: "CPF", "Laudo Médico")
    description: str  # Para que serve o documento
    category: str  # Categoria (identification, medical, financial, etc.)
    is_mandatory: bool  # Obrigatório ou opcional

class BenefitStageRequiredDocuments:
    """
    Documentos requeridos para uma combinação específica de benefício + etapa.
    """
    id: str  # Identificador único
    benefit_stage_id: str  # ID do Benefit Stage
    required_document_types: List[RequiredDocumentType]  # Documentos necessários
```

## Cenários de Conversa

### Fluxo: Do Primeiro Contato à Trilha Específica com Engajamento

| **Mensagem** | **Contexto Agente** | **Classificação** | **Resposta Engajada** |
|--------------|---------------------|-------------------|----------------------|
| "Oi, tudo bem?" | **Memória**: Lista todos Benefits + descrições<br/>**Threshold**: 70% | Nenhum benefício identificado | **Acolhimento**: "Oi! Tudo bem sim, obrigado. Sou o assistente jurídico da [Escritório] e estou aqui para te ajudar a entender seus direitos. Como posso te auxiliar hoje?" |
| "Tive problema com compra de imóvel" | **Memória**: Lista todos Benefits<br/>**Análise**: Palavras-chave "imóvel", "problema" | **Civil**: 60%<br/>**Trabalhista**: 20%<br/>**Previdenciário**: 20% | **Educação + Empatia**: "Entendo, problemas com imóveis podem ser muito estressantes. Quero te tranquilizar: existem várias proteções legais para compradores. Pode me contar um pouco mais sobre o que aconteceu?" |
| "Comprei apartamento mas tem vícios ocultos" | **Memória**: Lista todos Benefits<br/>**Análise**: "vícios ocultos", "apartamento" | **Civil**: 85%<br/>**Indenização**: 80% | **THRESHOLD ATINGIDO** + **Demonstração de Valor**<br/>→ "Vícios ocultos são uma situação muito comum e você tem direitos bem definidos! Em casos similares ao seu, conseguimos tanto a correção dos problemas quanto indenização por danos morais. Me conta mais detalhes..." |
| "O banheiro está vazando desde que mudei" | **Contexto**: BenefitStage civil_001<br/>**success_stories**: "Cliente com problema similar conseguiu R$ 15mil + reparo"<br/>**timeline_estimates**: "3-6 meses para resolução" | **Civil - Vícios**: 95% | **Insight + Próximos Passos**: "Esse tipo de vazamento é considerado vício oculto grave. Primeiro, você comunicou a construtora? Independente da resposta, já posso adiantar que você tem direito a reparo + indenização. Vamos organizar seu caso passo a passo." |

### Exemplo de Resposta com Elementos de Engajamento

**Situação**: Cliente com problema trabalhista (demissão sem justa causa)

```
🤖 Entendo que perder o emprego é uma situação muito difícil, especialmente quando você sente que foi injusto.

📚 SEUS DIREITOS: Como você foi demitido sem justa causa, você tem direito a:
• Aviso prévio (trabalhado ou indenizado)
• 13º salário proporcional
• Férias + 1/3 vencidas e proporcionais
• FGTS + multa de 40%
• Seguro-desemprego

💡 OPORTUNIDADE: Com base no que você me contou sobre as horas extras não pagas, podemos questionar outras verbas também. Em casos similares, conseguimos em média 2-3 salários a mais.

⏱️ TIMELINE: Normalmente conseguimos resolver em 4-6 meses, sendo que 80% dos casos nem precisam ir para audiência.

🎯 PRÓXIMO PASSO: Vou fazer algumas perguntas específicas para dimensionar seu caso completo. Pode me falar quanto tempo você trabalhou na empresa?
```

### Estados do Agente com Foco em Relacionamento

#### **Fase 1: Acolhimento e Descoberta (< 70%)**
- **Contexto**: Lista de todos os `Benefit` + `educational_insights` gerais
- **Ações**:
  - Acolhimento empático
  - Perguntas abertas para coletar informações
  - Educação sobre direitos básicos
  - Demonstração de competência através de insights
- **Objetivo**: Identificar problema + Estabelecer confiança

#### **Fase 2: Trilha Específica + Construção de Valor (≥ 70%)**
- **Contexto**: `BenefitStage` ativo + `success_stories` + `timeline_estimates`
- **Ações**:
  - Perguntas do `key_questions` da etapa atual
  - Compartilhamento de casos de sucesso similares
  - Explicação clara de direitos específicos
  - Preview dos próximos passos
- **Objetivo**: Qualificar caso + Demonstrar valor + Criar expectativa positiva

## Implementação Prática do Engajamento

### Exemplo de Contexto por Fase com Elementos de Relacionamento

```python
# Fase 1 - Acolhimento e Descoberta
agent_context = {
    "benefits": [all_benefits],  # Lista completa
    "classification_threshold": 0.7,
    "current_probabilities": {"civil": 0.6, "trabalhista": 0.2},
    "engagement_mode": "discovery",
    "empathy_level": "high",  # Reconhecer situação emocional
    "education_focus": "general_rights"  # Educar sobre direitos básicos
}

# Fase 2 - Trilha Ativa com Construção de Valor
agent_context = {
    "active_benefit": benefit_civil,
    "current_stage": benefit_stage_001,
    "key_questions": ["Você comunicou a construtora?", "Há quanto tempo descobriu?"],
    "success_stories": ["Cliente similar conseguiu R$ 15mil", "Caso parecido resolvido em 4 meses"],
    "timeline_estimate": "3-6 meses",
    "value_proposition": "Reparo + indenização + danos morais",
    "next_stage_id": "civil_002",
    "engagement_mode": "value_building",
    "confidence_level": "high"  # Transmitir segurança sobre o caso
}
```

### Triggers de Engajamento por Situação

| **Situação Detectada** | **Trigger de Engajamento** | **Resposta Automática** |
|------------------------|----------------------------|-------------------------|
| Cliente ansioso/preocupado | `empathy_triggers: ["ansiedade", "preocupação"]` | "Entendo sua preocupação, é normal se sentir assim. Vou te explicar exatamente como podemos te ajudar..." |
| Cliente duvidando de ter direitos | `educational_insights: ["direitos_básicos"]` | "Muitas pessoas não sabem, mas você tem direitos bem definidos nessa situação..." |
| Cliente perguntando sobre tempo | `timeline_estimates` | "Com base na nossa experiência, casos como o seu normalmente levam X tempo, e aqui está o que acontece em cada etapa..." |
| Cliente questionando viabilidade | `success_stories` + `value_propositions` | "Em casos similares ao seu, conseguimos [resultado específico]. Deixe me analisar seu caso especificamente..." |

### Diretrizes de Tom e Linguagem

#### **Sempre Fazer:**
- ✅ Reconhecer a situação emocional do cliente
- ✅ Explicar direitos de forma educativa
- ✅ Dar exemplos concretos de casos similares
- ✅ Ser transparente sobre prazos e expectativas
- ✅ Mostrar próximos passos claramente
- ✅ Usar linguagem acessível (evitar juridiquês)

#### **Nunca Fazer:**
- ❌ Criar falsas expectativas
- ❌ Garantir resultados específicos
- ❌ Usar linguagem técnica desnecessária
- ❌ Ignorar o aspecto emocional da situação
- ❌ Ser apenas transacional (pergunta → resposta)
- ❌ Deixar o cliente sem próximo passo claro

### Métricas de Acompanhamento do Relacionamento

```python
class EngagementMetrics:
    """
    Métricas para acompanhar qualidade do relacionamento construído
    """
    session_duration: int  # Tempo total de engajamento
    questions_answered: int  # Quantas perguntas o cliente fez (indica interesse)
    value_demonstrations: int  # Quantas vezes mostramos valor/casos de sucesso
    education_moments: int  # Quantas vezes educamos sobre direitos
    confidence_indicators: List[str]  # Frases que indicam confiança ("entendi", "faz sentido")
    next_step_clarity_score: float  # Quão claro ficou o próximo passo (0-10)
    conversion_likelihood: float  # Probabilidade de conversão baseada no engajamento
```
