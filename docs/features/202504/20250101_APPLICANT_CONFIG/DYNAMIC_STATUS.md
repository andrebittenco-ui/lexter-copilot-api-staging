Triagem inicial:
    - Objetivo: Identificar confirmar o tipo de demanda
    - Tendo o tipo de demanda, listar requisitos minimos
    - Trocar mensagens ate dar um check to todos requisitos minimos

```OBJETIVOS
# Objetivos:
- Triagem Inicial:
    - BPC Loas
    - Por autismo
    - Por deficiência
```

Requisitos minimos
```LOAS.md
# Guia de Triagem para BPC/LOAS - Por Dr. Ricardo Santos, Especialista em Direito Previdenciário

## Tipos de BPC/LOAS
1. Por Idade (65+ anos)
2. Por Deficiência
   - Física
   - Mental
   - Intelectual
   - Sensorial
   - Autismo
   - Outras

## Requisitos Universais
- Renda familiar per capita inferior a 1/4 do salário mínimo
- Não receber outro benefício previdenciário
- Inscrição atualizada no CadÚnico

## Documentação Base
- Documentos pessoais (RG, CPF)
- Comprovante de residência
- Composição familiar
- Comprovantes de renda de todos da família
- Laudos médicos (para deficiência)

## Instruções para Atualização do Status
1. Identifique o tipo principal (Idade/Deficiência)
2. Confirme a subcategoria específica
3. Verifique cada requisito mínimo
4. Atualize o status conforme progresso
5. Documente justificativas para requisitos não atendidos

## Observações Importantes
- Mantenha registro detalhado das verificações
- Documente todas as evidências apresentadas
- Atualize status em tempo real
- Solicite segunda opinião em casos complexos
```

```
Status Dinamico:
- [ ] Confirmar tipo de demanda
- [ ] Confirmar subcategoria
- [ ] Confirmar requisitos mínimos

# Tipo de demanda confirmado como BPC Loas, gerando próximas tasks...
```

```
Status Dinamico:
- [X] Confirmar tipo de demanda: BPC Loas
- [ ] Confirmar subcategoria
- [ ] Confirmar requisitos mínimos

# Subcategoria confirmada como Autismo, gerando checklist de requisitos específicos...
```

```
Status Dinamico:
- [X] Confirmar tipo de demanda: BPC Loas
- [X] Confirmar subcategoria: Por autismo
- [ ] Confirmar requisitos mínimos:
    - [ ] Documentação médica
    - [ ] Comprovação de vulnerabilidade socioeconômica
    - [ ] Evidências do impacto na vida cotidiana

# Documentação médica verificada, prosseguindo com demais requisitos...
```

```
Status Dinamico:
- [X] Confirmar tipo de demanda: BPC Loas
- [X] Confirmar subcategoria: Por autismo
- [ ] Confirmar requisitos mínimos:
    - [X] Documentação médica
    - [ ] Comprovação de vulnerabilidade socioeconômica
    - [ ] Evidências do impacto na vida cotidiana

# Comprovação socioeconômica verificada, faltando apenas evidências de impacto...
```

```
Status Dinamico:
- [X] Confirmar tipo de demanda: BPC Loas
- [X] Confirmar subcategoria: Por autismo
- [ ] Confirmar requisitos mínimos:
    - [X] Documentação médica
    - [X] Comprovação de vulnerabilidade socioeconômica
    - [ ] Evidências do impacto na vida cotidiana

# Todos os requisitos verificados! Gerando relatório final detalhado...
```

dynamic_status
```string
# Dossiê Dinâmico:
Objetivo: Realizar a Triagem Inicial
Requisitos:
- ✅ Tipo de demanda: BPC Loas
- ⏳ Subcategoria: A definir
- ⏳ Verificação de requisitos mínimos:
    - ⏳ Documentação médica básica
    - ⏳ Comprovação inicial de renda
    - ⏳ Documentos pessoais
```

Smart Reply Agnostico
`system prompt`
```
Voce sugere uma mensagem para o cliente
Voce eh um agente de atendimento simpatico e educado
Voce atende ao escritorio XPTO

Objetivo e ultimo status:
<status_atual>

Historico de atendimento:
<historico de atendimento>

Inforamcoes da empresa:
<informacoes da empresa>

(optional) Informacoes do ultimo subagent
<informacoes do ultimo subagent>

Voce gera a melhor mensagem possivel para o cliente. Responda apenas com a mensagem.
```

Recebe:
- `replan_agent`
```
Voce recebeu uma mensagem do cliente e precisa:
- atualizar o status do atendimento
- e gerar instrucoes para o execute_agent OU definir que o objetivo do atendimento foi alcançado. Se sim, retorne apenas como "TRUE"

Como atualizar o status:
<>

Ultimo status:
<status_atual>

Historico de atendimento:
<historico de atendimento>

Inforamcoes da empresa:
<informacoes da empresa>

Output esperado:
```
```
```

schema output do replan_agent:
```python

def process_skill():
    applicant_phone_number = "1234567890"
    status_status = get_application_status(applicant_phone_number)
    ...
    put_status(status_status)


class ReplanOutput(BaseModel):
    status_atualizado: str
    instrucoes_execute_agent: Optional[str] = None
    objetivo_alcançado: Optional[bool] = None

    @validator('instrucoes_execute_agent', 'objetivo_alcançado')
    def validate_one_of(cls, v, values, field):
        if 'instrucoes_execute_agent' in values and 'objetivo_alcançado' in values:
            if values['instrucoes_execute_agent'] is not None and values['objetivo_alcançado'] is not None:
                raise ValueError('Only one of instrucoes_execute_agent or objetivo_alcançado should be set')
        return v

try:
    replan_output_msg = llm_runnable(prompt_replan_output)
    replan_output = ReplanOutput.parse_raw(replan_output_msg)
    put_status(replan_output.status_atualizado)
    if replan_output.instrucoes_execute_agent:
        executa_execute_agent(replan_output.instrucoes_execute_agent)
    elif replan_output.objetivo_alcançado:
        proceed_with_objetivo_alcançado()
except ValueError as e:
    last_msg = Msg(content="Erro ao atualizar status: " + str(e))
    messages.append(last_msg)

def proceed_with_objetivo_alcançado():
    save_last_status_to_history()
    update_status_with_next_goal()
```


- `execute_agent` (agente atual)
```

+

<instrucoes vindas do replan>
```

Cenarios:
Msg cliente: Ola, quero saber do BPC Loas

# Direciopnal para System Propmpt

```python
system_prompt = """
Voce eh um assistente que atualiza status...
- Para Tipo de Demanda considere BPC Loads...
- Para subcategoria considere autismo...
"""

contexto_do_caso = """
BPC Loas ta ta ta

Se for autismo, verifique se e como impacta condicoes de trabalho...
"""

status_atual = """
# FASE 1: TRIAGEM INICIAL
Status Dinâmico:
- ⏳ Tipo de demanda: BPC Loas
- ⏳ Subcategoria: Por autismo
    - ⏳ Perguntar se tem realmente laudo medico
- ⏳ Verificação de requisitos mínimos:
    - ⏳ Documentação médica básica
    - ⏳ Comprovação inicial de renda
    - ⏳ Documentos pessoais
"""

system_prompt = """
Voce eh um assistente que atualiza status...

Como atualizar status
- Nao invente status novos, apenas atualize os existes.
- Status possiveis: ✅, ⏳, 🔄, 🚫 (com dfescricao)
- Caso algum saia do TODO, incluir o "quote" mais relevante para sua identificacao, logo abaixo, com formato "> quote"

ROTEIRO DO CASO:
'''
{roteiro_do_caso}
'''

STATUS ATUAL:
'''
{status_atual}
'''

FORMATO DO OUTPUT:
Comece com # FASE 1: TRIAGEM INICIAL
"""

# Snippet de codigo

```python
    def skill_predict(  # noqa
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        # Parse the input payload into an AgentInput object


        ticket_id = input_.header_args.get("ticket_id")

        if ticket.get_last_ticket_version(self.table, ticket_id) is None:
            ...

        app_cfg = app_cfg_crud.get_applicant_config(self.table, input_.header_args.company_id, input_.header_args.session_id)
        current_dynamic_summary = app_cfg.dynamic_status
        new_dynamic_summary = update_dynamic_summary_with_last_messages(self.table, ticket_id, current_dynamic_summary)
        app_cfg_crud.update_dynamic_summary(self.table, ticket_id, new_dynamic_summary)

```

```
# FASE 1: TRIAGEM INICIAL
Status Dinâmico:
- ✅ Tipo de demanda: BPC Loas
    > "Preciso de ajuda para conseguir o benefício do INSS por causa do autismo do meu filho"
- ⏳ Subcategoria: Por autismo
    > "Meu filho tem 8 anos e foi diagnosticado com autismo moderado"
    - ⏳ Perguntar se tem realmente laudo medico
- ⏳ Verificação de requisitos mínimos:
    - ⏳ Documentação médica básica
    - ✅ Comprovação inicial de renda
        > "Nossa renda familiar é de R$ 1.800 mensais, somos eu e meus 2 filhos"
    - ✅ Documentos pessoais
        > "Já tenho RG, CPF e certidão de nascimento dele digitalizados"

# FASE 2: CONTRATAÇÃO
Status Dinâmico:
- ✅ Apresentação da proposta
- 🔄 Alinhamento de honorários
- ⏳ Assinatura do contrato:
    - ⏳ Envio da minuta
        - ⏳ Nao esquece de pedir o xpto
    - ⏳ Revisão pelo cliente
    - ⏳ Coleta de assinaturas

# FASE 3: DOCUMENTAÇÃO COMPLETA
Status Dinâmico:
- 🔄 Documentação médica:
    - 🔄 (user) Consulta agendada para 15/02/2024 com Dr. Silva
    - 🚫 (lexter) Follow-up necessário após consulta
    - ⏳ (lexter) Aguardando documentação completa pós-consulta
- ✅ Documentação socioeconômica:
    - ✅ Declaração de composição familiar
    - ✅ Comprovante de residência
        - Enviar PDF sobre o que vale como comprovação de residência e como obter
- ✅ Documentação de impacto:
    - ✅ Relatórios escolares ou profissionais
    - ✅ Documentação sobre limitações nas atividades diárias
    - ✅ Histórico de adaptações necessárias
```

```legenda
- ✅ DONE
- ⏳ TODO
- 🔄 DOING
- 🚫 BLOCKED
```

```prompt para o agente
Por favor, atualize o status da triagem seguindo estas instruções:

1. ESTRUTURA DO DOCUMENTO
- Use o título "✨ TRIAGEM [TIPO_DEMANDA] ✨"
- Mantenha a formatação com emojis e hierarquia de tópicos
- Siga a legenda: ✅(DONE), ⏳(TODO), 🔄(DOING), 🚫(BLOCKED)

2. SEÇÕES OBRIGATÓRIAS
- Tipo de demanda
- Subcategoria (quando aplicável)
- Requisitos específicos da demanda:
  * Liste os documentos/evidências necessários
  * Inclua requisitos legais pertinentes
  * Adicione critérios de elegibilidade

3. PARA CADA REQUISITO
- Indique o status atual (✅, ⏳, 🔄 ou 🚫)
- Para itens em andamento (🔄) ou bloqueados (🚫), especifique:
  * Quem está responsável (user/lexter)
  * Qual a próxima ação necessária
  * Data prevista (se aplicável)

4. DETALHAMENTO
- Para cada requisito principal, liste os subitens relevantes
- Mantenha o histórico de atualizações importantes
- Inclua datas e responsáveis quando pertinente
- Documente interações relevantes com o usuário

5. FORMATAÇÃO
- Use identação consistente para hierarquia
- Separe seções com quebras de linha
- Mantenha a legenda ao final do documento

Atualize mantendo a consistência com o formato existente e preservando informações históricas relevantes.

```

## Mockups

### Status na Tela de Chat

```
+------------------------------------------------------------------------------+
|  Conversas                                          Status da Triagem      [X] |
+------------------------------------------------------------------------------+
|                                                                              |
| Lista de Conversas  |                 Área de Mensagens         | Status     |
| +-----------------+ |  +--------------------------------+       | +--------+ |
| | João Silva    🔔| |  | Cliente                  14:30 |       | Triagem  | |
| | Maria Santos    | |  | Preciso dar entrada no INSS  ▼|       |          | |
| | Pedro Lima      | |  |                                |       | 📋 Docs  | |
| | Ana Costa       | |  | Bot                     14:31  |       | ✅ RG    | |
| |                 | |  | Vou ajudar com a triagem...  ▼|       | ✅ CPF   | |
| |                 | |  |                                |       | ⏳ Laudo | |
| |                 | |  | Cliente                 14:35  |       | 🔄 Perícia| |
| |                 | |  | Ok, vou providenciar...     ▼ |       |          | |
| |                 | |  |                                |       | Próximo: | |
| |                 | |  |                                |       | Agendar  | |
| |                 | |  |                                |       | perícia  | |
| |                 | |  |                                |       |          | |
| |                 | |  |                                |       | 65%      | |
| |                 | |  |                                |       | [=====>] | |
| |                 | |  |                                |       |          | |
| |                 | |  | [ Enviar mensagem... ]         |       |          | |
| +-----------------+ |  +--------------------------------+       +--------+ |
|                     |                                                      |
+---------------------+------------------------------------------------------+
```

### SUBTASKS
- ~~[Romulo] `lexter-copilot-api`: Adicionar keys, schemas e crud para `StatusDinamico`~~
- ~~[Romulo] `lexter-copilot-api`: Adicionar endpoint para `GET status_dinamico`~~
- ~~[Romulo] `lexter-copilot-api`: Adicionar endpoint para `PUT status_dinamico`~~
- [Alessandra] `lexter-copilot-api`: Criar funcao (com agente? e prompt) que atualiza status dinamico e usar ela no inicio de todo request e verifica se o objetivo foi alcançado
- [Alessandra] `lexter-copilot-api`: Testar se inclusao de `status dinamico` nos agentes atuais ajuda a melhorar os principais problemas
- [Romulo] `lexter-copilot-addin`: Adicionar campo de status na barra direita da pagina de Conversas `https://assistente.lexter.ai/app/whatsapp-assistant/chats?phoneNumber=xxxxxxx`
    - Deve permitir advogados editar o campo


- [Romulo] `lexter-copilot-api`: Criar agente generico para quando terminarmos a triagem e nao tiver mais para quem atender (Smart Reply)
