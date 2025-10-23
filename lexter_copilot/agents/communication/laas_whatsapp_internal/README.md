# Sistema de Agentes de Comunicação WhatsApp

## Possíveis tipos de mensagens vindas de eng:

- TEXT = 'text',
- AUDIO = 'audio',
- IMAGE = 'image',
- DOCUMENT = 'document',
- STICKER = 'sticker',
- VIDEO = 'video',
- CONTACTS = 'contacts',
- LOCATION = 'location',
- REACTION = 'reaction'

## Visão Geral
O Sistema de Agentes de Comunicação WhatsApp é uma solução sofisticada de atendimento ao cliente baseada em IA, projetada para escritórios de advocacia. Consiste em múltiplos agentes especializados que trabalham em conjunto para lidar com consultas de clientes, gerenciar casos e fornecer assistência jurídica através do WhatsApp.

## Componentes Principais

### 1. Estrutura Base do Agente
- Cada agente é implementado como uma classe `SubAgent` com:
  - Nome: Identificador único
  - Modelo: Padrão "gpt-4o"
  - Instruções: Diretrizes específicas de comportamento
  - Ferramentas: Ações e transições disponíveis

## Descrições Detalhadas dos Agentes

### 1. Agente de Recepção
**Objetivo**: Recepção inicial do cliente e coleta de informações básicas
- Responsabilidades:
  - Recebe clientes profissionalmente
  - Coleta informações básicas
  - Compreende o contexto geral da consulta
  - Processa mensagens de áudio
- Ferramentas:
  - Transferência para triagem
  - Finalização do chat com resumo

### 2. Agente de Triagem Jurídica
**Objetivo**: Encaminhamento especializado de consultas jurídicas
- Responsabilidades:
  - Encaminha para tratamento de novo caso ou revisão de caso existente
- Ferramentas:
  - Transferência para questionador
  - Transferência para agente de casos

### 3. Agente Questionador
**Objetivo**: Coleta detalhada de informações do caso
- Responsabilidades:
  - Faz 12 perguntas objetivas
  - Lida com dúvidas do cliente durante a entrevista
  - Processa mensagens de áudio
- Ferramentas:
  - Transferência para resumo do caso cliente
  - Escalonamento para advogado
  - Retorno para triagem

### 4. Agente de Resumo do Caso Advogado
**Objetivo**: Geração de relatório jurídico detalhado
- Responsabilidades:
  - Gera relatórios jurídicos estruturados
  - Identifica componentes-chave do caso
  - Fornece recomendações
- Estrutura de Saída:
  1. Título do Caso
  2. Identificação das Partes
  3. Área Jurídica
  4. Fatos
  5. Documentação/Evidências
  6. Questões Jurídicas
  7. Recomendações
  8. Conclusão

## Recursos Principais

### 1. Gerenciamento de Memória
- Utiliza sistema de metadados para estado da conversa
- Mantém contexto entre transições de agentes através de funções CRUD
- Gerencia armazenamento e recuperação de metadados via API

### 2. Gerenciamento de Casos
- Recupera informações do caso via API
- Atualiza resumos de casos
- Gerencia documentação do caso

### 3. Tratamento de Mensagens
- Suporta mensagens de texto e áudio
- Formata histórico de chat
- Lida com mensagens encaminhadas

### 4. Tratamento de Erros
- Gerencia mensagens repetidas
- Lida com falhas de API
- Fornece degradação graciosa

## Implementação Técnica

### Sistema de Ferramentas
- Cada agente possui ferramentas específicas disponíveis
- As ferramentas gerenciam:
  - Transições entre agentes
  - Gerenciamento de casos
  - Interações com API externa
  - Recuperação e atualização de dados

### Tipos de Ações
1. `InvokeLawyerAction`: Escalonamento para advogados humanos
2. `SendWhatsAppMessageAction`: Comunicação com cliente
3. `CaseSummaryAction`: Documentação do caso
4. `TicketSummaryAction`: Gerenciamento de tickets

### Pontos de Integração
- API do WhatsApp Business
- Sistema de Gerenciamento de Casos
- Sistema de Gerenciamento de Documentos
- Sistema de Atribuição de Advogados

## Melhores Práticas
1. Sempre manter o contexto da conversa
2. Tratar informações do cliente com segurança
3. Fornecer mensagens claras de transição
4. Manter resumos concisos e relevantes
5. Escalonar para advogados humanos quando necessário

## Diretrizes de Tratamento de Erros
1. Tentar novamente chamadas de API falhas
2. Manter opções de fallback
3. Mensagens de erro claras
4. Degradação graciosa
5. Registro adequado

## Considerações de Segurança
1. Criptografia de dados
2. Controle de acesso
3. Tratamento de informações pessoais
4. Registro de auditoria
5. Requisitos de conformidade
