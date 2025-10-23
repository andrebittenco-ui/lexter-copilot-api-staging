# Fluxo de atualizar status dinâmico

## Opção 1: Com UI customizada

1. Execução 1
   1. Usuário manda mensagem "Ajuste o status dinâmico da etapa SCREENING, altere o item xpto com yz"
   2. `Agente Inicial de Legal Ops` recebe a mensagem
   3. Step Operation 1.1
      1. `Agente Inicial de Legal Ops` transfere para o `Agente de Gestão de Claim Config`
   4. Step Operation 1.2
      1. `Agente de Gestão de Claim Config` transfere para o `Agente de Atualizar Status Dinâmico`
   5. Step Operation 1.3
      1. `Agente de Atualizar Status Dinâmico` está configurado unicamente para chamar a `Tool de Atualizar Status Dinâmico`
         - Prompt tem instruções de como gerar status dinâmico atualizado
         - Prompt usa memories de claim, status dinâmico atual, guideline
         - Tool de `Atualizar Status Dinâmico`
           - Input: claim_id, novo status dinâmico
           - Finaliza a thread_msg subindo um action de "Atualizar Status Dinâmico"

2. Front dá um GET no result atualizado
   1. Card de action do tipo "Atualizar Status Dinâmico"
      - Mostra status atual, status novo e diff
      - possui Aprovar, Reprovar e Solicitar alterações
      - Se aprovar, chama rota no `lexter-copilot-api` para processar uma Action
        - ActionApproved deve ter o payload necessário para performar a ação. No caso, o input para dar um PUT de uma claim config

## Opção 2: Sem UI customizada (Preferida por ser mais agnostica)

1. Execução 1
   1. Usuário manda mensagem "Ajuste o status dinâmico da etapa SCREENING, altere o item xpto com yz"
   2. `Agente Inicial de Legal Ops` recebe a mensagem
   3. Step Operation 1.1
      1. `Agente Inicial de Legal Ops` transfere para o `Agente de Gestão de Claim Config`
   4. Step Operation 1.2
      1. `Agente de Gestão de Claim Config` transfere para o `Agente de Atualizar Status Dinâmico`
   5. Step Operation 1.3
      1. `Agente de Atualizar Status Dinâmico` tem as seguintes características:
         - Prompt:
           - Usa memories de claim, status dinâmico atual, guideline
           - Tem instruções de como gerar status dinâmico atualizado
         - Possui 2 tools:
           - `Tool de Sugerir Alteração Status Dinâmico`
             - Inputs:
               client_message: str # String com a mensagem a ser enviada para o cliente
             - Gera resposta estruturada com status atual, status sugerido e diff
             - Pede confirmação do usuário para prosseguir
           - `Tool de Atualizar Status Dinâmico`
             - Inputs:
               - claim_id
               - stage
               - dynamic_status
             - Só é chamada após confirmação explícita do usuário sobre sugestão
             - Executa a alteração efetiva do status dinâmico
      2. Na primeira iteração, vamos supor que a `Tool de Sugerir Alteração Status Dinâmico` enviou ao usuário mensagem com a sugestão do novo status dinâmico.

2. Execução 2
   1. Usuário manda mensagem "Confirmo por favor"
   2. `Agente de Atualizar Status Dinâmico` recebe a mensagem
   3. Step Operation 1.1
      1. `Agente Inicial de Legal Ops` chama `Tool de Atualizar Status Dinâmico`
