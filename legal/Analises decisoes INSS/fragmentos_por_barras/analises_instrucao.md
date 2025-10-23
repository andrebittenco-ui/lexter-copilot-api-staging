# Análise Acórdãos

- leia atentamente o arquivo do acordao desejado
- siga as instrucoes do PROMPT abaixo
- gere o resultado no arquivo /Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analises decisoes INSS/fragmentos_por_barras/analises.yml

"""
Você receberá o texto integral de um acórdão judicial referente a decisões do INSS, como no exemplo do arquivo `acordao_0001.md`. Sua tarefa atualizar o arquivo YAML estruturado contendo a classificação e metadados úteis para análise posterior. Siga rigorosamente a estrutura abaixo:

campos:
  - id: Identificador único do acórdão (ex: acordao_0001)
  - tribunal: Tribunal responsável (ex: TRF4)
  - relator: Nome do relator(a) do acórdão
  - numero_processo: Número do processo judicial (ex: 5083346-69.2024.4.03.9999)
  - tipo_beneficio: Tipo de benefício analisado (ex: BPC Deficiência, Aposentadoria por Invalidez, etc)
  - patologias: Lista das patologias/doenças identificadas (ou "Não identificada")
  - patologias_grupo: Classificação das patologias em grupos (ver instruções abaixo)
  - cids: Códigos CID específicos das patologias identificadas (ex: F20.0, M51.1, S42.8)
  - incapacidade_laborativa: Tipo de incapacidade constatada (ex: total, parcial, permanente, temporária)
  - limitacoes_funcionais: Descrição detalhada das limitações funcionais identificadas
  - dependencia_terceiros: Se há dependência de terceiros para atividades cotidianas (Sim/Não)
  - tratamentos_em_andamento: Medicamentos, cirurgias, terapias em andamento
  - data_pedido: Ano ou data do pedido administrativo
  - data_ajuizamento: Data de ajuizamento da ação judicial
  - data_sentenca: Data da sentença/decisão judicial
  - data_der: Data da DER (Data do Fato Gerador) se mencionada
  - resultado_recurso: Resultado do julgamento do recurso (ex: Improvido, Provido, Parcialmente Provido)
  - decisao_final: O benefício foi concedido? (ex: Concedido, Negado)
  - tempo_duracao: Tempo de duração do processo (ex: "2 anos", "8 meses")
  - requisitos_legais: Lista dos requisitos legais analisados (ex: idade, renda per capita, deficiência, etc)
  - fundamentacao: Resumo dos principais fundamentos jurídicos utilizados
  - fundamentacao_tecnica: Fundamentação técnica específica do perito judicial
  - dispositivos_legais: Artigos de lei citados na decisão (ex: art. 20 da Lei 8.742/93)
  - argumentos_principais: Principais argumentos jurídicos utilizados na fundamentação
  - composicao_familiar: Número de membros da família e composição
  - fontes_renda: Fontes de renda da família (trabalho, benefícios, aluguel, etc.)
  - despesas_medicas: Gastos médicos mensais se mencionados
  - condicoes_habitacionais: Condições da moradia se mencionadas
  - situacao_miserabilidade: Análise detalhada da situação de miserabilidade
  - renda_per_capita: Valor da renda per capita considerada (ex: "R$ 712,66")
  - limite_renda: Limite legal de renda per capita aplicado (ex: "1/4 do salário mínimo", "1/2 do salário mínimo")
  - vulnerabilidade: Indicação se foi reconhecida situação de vulnerabilidade/miserabilidade (Sim/Não)
  - deducao_despesas: Se houve dedução de despesas do cálculo da renda (Sim/Não e quais despesas)
  - qualidade_provas: Avaliação da qualidade das provas (robusta, insuficiente, completa, etc.)
  - pericia_judicial: Detalhes da perícia judicial realizada (tipo, conclusões, etc.)
  - laudos_medicos_particulares: Se foram apresentados laudos médicos particulares (Sim/Não)
  - exames_complementares: Exames médicos complementares realizados
  - recursos_interpostos: Se houve recursos e seus resultados
  - observacoes: Outros pontos relevantes ou observações do caso
  - analise_provas_determinantes: Análise detalhada dos tipos de provas que foram determinantes para a decisão, destacando a robustez ou eventuais lacunas probatórias, e justificando com trechos do texto do acórdão conforme o prompt adicional
  - elementos_prova: Quais elementos de prova foram considerados relevantes (ex: laudo social, perícia médica, CadÚnico, etc)
  - citacoes_elementos_prova:
      - laudo social: Considerado para análise da situação socioeconômica e composição familiar.
      - perícia médica: Fundamentou a avaliação da incapacidade e das limitações funcionais.
      - CadÚnico: Utilizado para comprovação de renda e vulnerabilidade social.
      - documentos pessoais: Serviram para identificação e comprovação de vínculos familiares.
      - exames médicos: Complementaram a análise da condição de saúde.

Exemplo de YAML esperado:

id: acordao_0001
tribunal: TRF4
relator: "Juíza Federal LUISA HICKEL GAMBA"
numero_processo: "5083346-69.2024.4.03.9999"
tipo_beneficio: "BPC Deficiência"
patologias: "Não identificada"
patologias_grupo: "Não identificada"
cids: "Não informado"
incapacidade_laborativa: "Não informado"
limitacoes_funcionais: "Não informado"
dependencia_terceiros: "Não informado"
tratamentos_em_andamento: "Não informado"
data_pedido: "2023"
data_ajuizamento: "Não informado"
data_sentenca: "Não informado"
data_der: "Não informado"
resultado_recurso: "Improvido"
decisao_final: "Negado"
tempo_duracao: "2 anos"
requisitos_legais:
  - idade
  - renda per capita
  - inexistência de meios de manutenção
fundamentacao: >
  A decisão fundamentou-se na ausência de miserabilidade, renda per capita superior ao limite legal e ausência de vulnerabilidade social, conforme laudo social e demais provas dos autos.
fundamentacao_tecnica: "Não informado"
dispositivos_legais: "Não informado"
argumentos_principais: "Não informado"
composicao_familiar: "Não informado"
fontes_renda: "Não informado"
despesas_medicas: "Não informado"
condicoes_habitacionais: "Não informado"
situacao_miserabilidade: "Não informado"
renda_per_capita: "R$ 712,66"
limite_renda: "1/4 do salário mínimo"
vulnerabilidade: "Não"
deducao_despesas: "Não"
qualidade_provas: "Não informado"
pericia_judicial: "Não informado"
laudos_medicos_particulares: "Não informado"
exames_complementares: "Não informado"
recursos_interpostos: "Não informado"
observacoes: >
  Não houve dedução de despesas comuns. A decisão ressalta a necessidade de decreto regulamentador para ampliação do limite de renda.
analise_provas_determinantes: "Não informado"
elementos_prova:
  - laudo social
  - documentos de identidade
  - CadÚnico
citacoes_elementos_prova: "Não informado"

IMPORTANTE:
- Utilize sempre os campos acima, mesmo que algum deles não esteja presente no acórdão (neste caso, preencha com "Não informado" ou "Não identificada").
- Resuma as informações de forma clara e objetiva.
- Não inclua informações pessoais sensíveis.
- O YAML deve ser válido e legível.
"""

## Campo Adicional: patologias_grupo

### Instruções para Classificação em Grupos

Classifique as patologias identificadas em no máximo 5 grupos relevantes para análise:

#### Grupo 1: Doenças Cardiovasculares e Neurológicas
- AVC (Acidente Vascular Cerebral)
- Infarto do miocárdio
- Paralisia (hemiplegia, paraplegia)
- Sequelas neurológicas
- Doenças cardíacas
- Hipertensão arterial
- Problemas circulatórios

#### Grupo 2: Doenças Mentais e Psiquiátricas
- Esquizofrenia
- Transtornos depressivos
- Transtornos de ansiedade
- Deficiência intelectual
- Transtornos bipolares
- Autismo
- Síndrome de Down

#### Grupo 3: Doenças Musculoesqueléticas
- Problemas de coluna (hérnia, artrose)
- Artrites e artroses
- Limitações físicas motoras
- Amputações
- Problemas articulares
- Fibromialgia

#### Grupo 4: Doenças Respiratórias e Metabólicas
- Asma
- DPOC
- Diabetes
- Problemas respiratórios
- Doenças metabólicas
- Problemas endócrinos

#### Grupo 5: Outras Condições
- Deficiências sensoriais (visual, auditiva)
- Múltiplas patologias
- Condições não especificadas
- Doenças raras
- Condições congênitas

### Regras de Classificação:
1. Se houver múltiplas patologias, classifique na categoria mais relevante
2. Use "múltiplas patologias" quando houver condições de diferentes grupos
3. Seja específico quando possível, mas agrupe condições relacionadas
4. Priorize a patologia principal que motivou o benefício

