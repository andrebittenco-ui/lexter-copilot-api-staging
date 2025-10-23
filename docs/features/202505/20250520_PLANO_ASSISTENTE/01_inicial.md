# Pseudo Roadmap de Data

## Objetivo

Pensar em qual seria a estrutura ou requisitos para rodar 1000 processos em 5 benefícios diferentes de cabo a rabo.

## Agrupamento

### 1. Capacidade Conversacional - Estilo
- Personalidade e Tom de Voz
- Timing e Cadência
- Análise de Sentimento
- Conhecimento Especializado

### 2. Capacidade Conversacional - Memória
- Detecção de Intenção
- Memória Conversacional

### 3. Capacidade Conversacional - Fluxo
- Automação de Processos
- Gestão de Fluxo
- Recuperação de Erros

### 4. Controle de Qualidade e Melhoria Contínua
- Classificações e Tags
- Colheita de Feedback humano

## Assets
/prompts
/guidelines
    /beneficio_xpto
        /materiais_de_suprte
    /beneficio_abc_
        /materiais_de_suprte
    /geral
        /materiais_de_suporte
/personas
/tecnicas_de_conversacao
/outors
    /classificacao_tipo_de_conversa
    /classificacao_perfil_usuario

## Tools & Actions
- Enviar arquivos
- Enviar para assinatura
- Enviar notificação no Slack
- Ler templates
- Baixar DOCX
- Gerar relatório
- Gerar DOCX
- `lexter-whatsapp-server-bsp` (E depois do `legal-core`)
    - Listar `Chat(s)`
    - Ler Notas
    - Escrever Notas
    - Ler mensages de um chat
    - Enviar Mensagem, inclusive com Anexos
    - Atualizar Chat / Claim
    - Ler applicants

## Automações

### Triggers
- Toda mensagem recebida (hoje eh controlado pelo `lexter-whatsapp-server-bsp`)
- Cron Job diario

### Jobs
#### Atendimento ao Usuário
- Responder mensagem de usuario com IA Ativa
- Enviar follow ups (desligado)
- Escalonamento inteligente para humanos
- Personalização de respostas baseada em histórico

#### Classificação e Análise
- Classificar abandonados
- Classificar tipo de caso de BPC
- Análise de sentimento das conversas
- Detecção de padrões de problemas recorrentes

#### Monitoramento e Relatórios
- Geração de resumos diários de interações
- Monitoramento de SLAs e métricas de atendimento

#### Melhoria Contínua
- Atualização automática de base de conhecimento
- Treinamento contínuo do modelo com feedback

## Processos Internos

- Otimização de Funil
    - Criar e Otimizar Jobs de Analise
    - Realizar analises e otimizar assets (prompts, materiais de referencia, etc...)
- Atuar em processos manuais
- Otimização do skill_predict para usar todos os assets e gerar a melhor resposta
    - Ler os arquivos certos e partes certas
    - Com ou sem planejamento, checklist dinamico, etc...
    - Definir principais metadados (tecnicas, exemplos, etc...)
    - Executar acoes de output
- Criar tools nao existentes
- Criar e otimizar estratégias de otimização (?)

No final, tudo sao Jobs, onde a IA passa por LLMs e Tools. Queremos ter a estrutura onde essa arquitetura inteira evolua o mais rapido posssível
