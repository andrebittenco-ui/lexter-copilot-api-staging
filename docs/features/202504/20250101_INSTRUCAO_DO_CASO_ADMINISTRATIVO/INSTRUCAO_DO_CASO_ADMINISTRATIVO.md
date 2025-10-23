# Instrução do Caso Administrativo - Primeira entrega

Contexto: Tivemos que baixar a meta da semana pois foi se acumulando a quantidade de Requerentes na etapa. Atualmente são 103.

Objetivo: Tornar essa etapa escalável, ou seja, identificar principais gargalos atuais e atacar eles em ordem de prioridade

# Fluxo atual

1. Coleta de documentos
    - Adicionar requerente cujo contrato foi fechado no Clickup
        - (automático) Adicionar subtasks para requerente, uma para cada documento a ser coletado
    - Solicitar documentos do requerente e auxiliar em sua coleta
    - Ir atualizando o status deles
2. Preparação do dossiê para Carreira Advogados
3. Envio do dossiê do Carreira
4. Aguardar dossiê do Carreira
- Obs: Durante etapas 2 a 4, necessário gerar follow-ups e responder usuário de forma a manter o engajamento


# Fluxo de documentos
- Contexto exemplo: `leadStage = Em instrução do caso administrativo` & `Tipo BPC Loas Idoso`

```python
MAX_REQUIRED_DOCUMENTS_BY_TYPE = {
    "BPC Loas": """
    - Copia do RG
    ...
    """
}

```

- Recebe a lista de documentos a ser coletada (MAX_REQUIRED_DOCUMENTS_BY_TYPE)
- Primeira execucao:
    - Gera o checklist
        - Ver tipo de processo
        - Ver historico da conversa
        - Ver documentos recebidos na conversa, com summary, tags e notes gerados via [docs/DOCUMENTS_AGENT.md](./DOCUMENTS_AGENT.md)
        - Ver documentos necessarios (nem todos sempre serao, ex.: laudo nao eh necessario para caso idoso)
        - Identificar quais ja tem / nao tem com qualidade
        - Gera o checklist da etapa pre-preenchido
    - Agente de documentos inicia o processo de pedir os documentos, usando o checklist gerado
        - Tem que saber explicar como pegar as fotos com qualidade
- Proximas execucoes:
    - Ao invez de gerar o checklist, ele atualiza o checklist com base nas ultimas mensagens recebidas
    - Agente de documentos processa usando o checklist atualizado


## TODOs:
- Fazer agente de documentos funcionar
    - [Lucas A] Verificar qualidade da imagem
    - [Lucas K] Atualizador do checklist da etapa
    - [Lucas K] Document tags e description
    - [Ambos] Agente de documentos funcionar com o checklist
        - Levar em conta as tags de tipo e qualidade, repedindo documentos com qualidade baixa
        - Ignorar / passar documentos que "travem", mas nao escalar na hora
- [Delai] Template de retomar conversa mais natural
- Fluxo de follow up para Etapa de `Em instrucao do caso administrativo`
- Agente de acompanhamentos
- Preparacao de Dossie
- Se checklist puder clicar e ver documentos ja ajuda
