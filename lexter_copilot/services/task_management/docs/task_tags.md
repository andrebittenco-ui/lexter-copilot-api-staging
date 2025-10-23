# Padronização do Fluxo de Protocolo de BPC-LOAS

## 1. Introdução à Iniciativa
Esta iniciativa tem como objetivo principal padronizar e otimizar nosso processo interno para as etapas de Protocolo e Pós-Protocolo de casos de BPC-LOAS. Com o crescimento da nossa operação, a formalização deste fluxo é fundamental para garantirmos eficiência, reduzirmos o risco de erros e assegurarmos que nenhum caso fique sem o devido acompanhamento.

## Glossário de Tags
As tags são o coração deste novo processo. Elas organizam o trabalho e direcionam as tarefas para os responsáveis corretos.

| Tag | Descrição |
|-----|-----------|
| **GERID** | Exclusiva para tarefas que exigem acesso ao sistema do INSS (GERID). Somente o advogado com essa permissão deve executar essas tarefas. |
| **Advogado** | Para tarefas que exigem ação ou análise manual de um advogado, mas que não necessitam de acesso ao GERID. Inclui desde análises estratégicas (como judicialização) até contatos mais complexos com clientes para resolução de pendências. |
| **Comunicação-Cliente** | Aplicada a toda tarefa que envolve o envio de uma comunicação ao cliente através da plataforma. Serve como um registro histórico. |
| **Comunicação-Parceiro** | Aplicada a toda tarefa que envolve o envio de uma comunicação ao escritório parceiro através da plataforma. |
| **Agente** | (Versão Futura) Indica que a tarefa será executada de forma automatizada pelo nosso Agente Bot, sem necessidade de intervenção humana. |
| **Exceção-Agente** | (Versão Futura) Tag de alerta aplicada automaticamente quando o Agente Bot falha ao tentar executar uma tarefa, sinalizando que a intervenção de um advogado é necessária. |
| **AI Created** | Tag aplicada automaticamente a todas as tarefas criadas pelo sistema de IA para tracking e auditoria. |

## Versão 1: Processo com Criação Manual de Tarefas (Fase Atual)
Nesta fase, a regra principal é: o profissional que finaliza uma tarefa é o responsável por criar a(s) próxima(s) tarefa(s) do fluxo.

### 1º Estágio: Avaliar Documentos para Protocolo
Garante que apenas casos completos avancem, otimizando o processo.
- **Gatilho**: A equipe comercial informa que o Caso #[ID do Caso] está pronto para análise.
- **Ação Manual**: Um advogado da equipe cria a tarefa inicial.
- **TAREFA**: Avaliar documentação para protocolo - Caso #[ID do Caso]
- **TAGS**: Advogado
- **Como Funciona**: Um advogado se atribui à tarefa e analisa a documentação. Se houver pendências, ele cria tarefas adicionais (ex: "Cobrar documento X"). Ao confirmar que está tudo correto, ele marca a tarefa de avaliação como "Feito".

### 2º Estágio: Fazer Protocolo
Etapa focada na execução do protocolo no sistema do INSS.
- **Gatilho**: A tarefa "Avaliar documentação para protocolo" é marcada como "Feito".
- **Ação Manual**: O advogado que finalizou a etapa anterior cria a tarefa de protocolo.
- **TAREFA**: Protocolar Caso #[ID do Caso] no sistema GERID
- **TAGS**: GERID
- **Como Funciona**: O advogado com acesso ao GERID se atribui à tarefa, realiza o protocolo e marca a tarefa como "Feito".

### 3º Estágio: Pós-Protocolo e Gestão de Exigências
Fase que demanda disciplina para garantir o acompanhamento completo do caso.
- **Gatilho**: A tarefa "Protocolar Caso" é marcada como "Feito".
- **Ação Manual (Cascata)**: O advogado que protocolou o caso cria manualmente todas as tarefas de acompanhamento.

#### 1ª Tarefa a ser criada:
- **TAREFA**: Agendar perícias (médica/social) - Caso #[ID do Caso]
- **TAGS**: GERID

#### 2ª Tarefa a ser criada (após o agendamento):
- **TAREFA**: Avisar cliente sobre protocolo e agendamento de perícias
- **TAGS**: Advogado, Comunicação-Cliente

#### 3ª Tarefa a ser criada:
- **TAREFA**: Passar orientações sobre a perícia
- **TAGS**: Advogado, Comunicação-Cliente

#### Lidando com Exigências (Ex: comprovar biometria):
- **Gatilho**: Uma exigência é identificada (por e-mail ou no GERID).
- **Ação Manual**: O responsável pela verificação cria uma nova tarefa.
- **TAREFA**: Cumprir Exigência: Apresentar comprovante de biometria - Caso #[ID do Caso]
- **TAGS**: GERID (se a comprovação for via sistema) ou Advogado (se precisar primeiro contatar o cliente)

## Versão 2: Processo com Criação de Tarefas Automatizada (Versão Futura)
Esta é a evolução do nosso processo, onde o sistema assume a criação de tarefas, liberando a equipe para focar na execução.

### 1º Estágio: Avaliar Documentos para Protocolo
Garante que apenas casos completos avancem, otimizando o processo.
- **Gatilho**: O status do caso é alterado para "Análise Jurídica" pelo comercial.
- **Ação Automática**: O sistema cria a tarefa inicial.
- **TAREFA**: Avaliar documentação para protocolo - Caso #[ID do Caso]
- **TAGS**: Advogado

### 2º Estágio: Fazer Protocolo
Etapa focada na execução do protocolo no sistema do INSS.
- **Gatilho**: A tarefa "Avaliar documentação para protocolo" é marcada como "Feito".
- **Ação Automática**: O sistema cria a tarefa de protocolo.
- **TAREFA**: Protocolar Caso #[ID do Caso] no sistema GERID
- **TAGS**: GERID

### 3º Estágio: Pós-Protocolo e Gestão de Exigências
Aqui a automação brilha, executando as tarefas de rotina e liberando a equipe, enquanto o sistema permanece pronto para tratar novas demandas do INSS.
- **Gatilho**: A tarefa "Protocolar Caso" do estágio 2 é marcada como "Feito".
- **Ação Automática (Cascata)**: A plataforma cria uma série de tarefas subsequentes:

#### Primeira tarefa criada:
- **TAREFA**: Agendar perícias (médica/social) - Caso #[ID do Caso]
- **TAGS**: GERID

#### Após a conclusão da tarefa acima (e inserção das datas no sistema):
- **TAREFA**: Avisar cliente sobre protocolo e agendamento de perícias
- **TAGS**: Agente, Comunicação-Cliente
- **TAREFA**: Passar orientações sobre a perícia médica (agendada para uma data próxima à perícia)
- **TAGS**: Agente, Comunicação-Cliente

#### Lidando com Exigências (Ex: comprovar biometria):
- **Gatilho**: Uma exigência é identificada (por e-mail ou em uma verificação periódica no GERID).
- **Ação (Manual ou semi-automática)**: O responsável pela verificação cria uma nova tarefa.
- **Exemplo de Tarefa de Exigência**:
  - **TAREFA**: Cumprir Exigência: Apresentar comprovante de biometria - Caso #[ID do Caso]
  - **STATUS**: A fazer
  - **TAGS**: GERID (se a comprovação for via sistema) ou Advogado (se precisar primeiro contatar o cliente para obter o documento).

### 4º Estágio: Gerenciando Exceções (Intervenção Humana)
Nosso sistema de segurança para quando a automação precisa de ajuda.
- **Gatilho**: O Agente Bot falha ao tentar executar uma tarefa (ex: não consegue interpretar a resposta de um cliente).
- **Ação Automática do Agente**: O Agente Bot é programado para modificar a tarefa em que falhou e pedir ajuda.
- **Exemplo de Modificação de Tarefa**:
  - **Tarefa Original**: "Passar orientações sobre a perícia" com as tags Agente, Comunicação-Cliente.
  - **Ação**: O Agente remove a própria tag e adiciona as tags de alerta.
  - **Tarefa Modificada (Tags Finais)**: Exceção-Agente, Advogado, Comunicação-Cliente.

- **Como Funciona**: A tarefa aparece instantaneamente na fila de exceções da equipe jurídica. Um advogado assume, entra no fluxo da conversa para resolver o problema e marca a tarefa como "Feito".
