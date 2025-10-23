# Documentação das Modificações - Coleta de Informações sobre Bolsa Família

## Objetivo
Garantir que os agentes de triagem BPC Loas coletam explicitamente se o cliente recebe benefício Bolsa Família e o valor exato em reais que recebe, pois essa informação é importante para a avaliação de elegibilidade do benefício BPC Loas.

## Arquivos Modificados

### 1. `lexter_copilot/assets/laas_guidelines/bpc_loas_triagem.yml`

**Seção Modificada**: "4. Família e Quem Mora na Casa"

#### Alteração 1: Adição de Verificação Específica sobre Bolsa Família

**Linhas adicionadas (59-62):**
```yaml
  - **Bolsa Família (verificação específica):**
    - *"Você ou alguém da família recebe Bolsa Família atualmente?"*
    - *Se sim:*
      *"Quanto vocês recebem do Bolsa Família por mês? Me diga o valor total em reais que chega na conta."*
```

**Justificativa**: Criação de uma seção específica para garantir que a pergunta sobre Bolsa Família seja feita de forma direta e que o valor exato seja coletado.

#### Alteração 2: Orientação Específica para o Agente

**Linha adicionada (73):**
```yaml
  ➔ *"IMPORTANTE: Sempre pergunte especificamente sobre o Bolsa Família e colete o valor exato em reais que a família recebe. Essa informação é essencial para a avaliação de elegibilidade do BPC Loas."*
```

**Justificativa**: Orientação clara para o agente sobre a importância de coletar essa informação específica para a avaliação de elegibilidade.

### 2. `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/replace_map.py`

**Seção Modificada**: "4. Família e Quem Mora na Casa" no `ROTEIRO_BPC_LOAS`

#### Alteração 1: Adição de Verificação Específica sobre Bolsa Família

**Linhas adicionadas (56-59):**
```python
- **Bolsa Família (verificação específica):**
  - *"Você ou alguém da família recebe Bolsa Família atualmente?"*
  - *Se sim:*
    *"Quanto vocês recebem do Bolsa Família por mês? Me diga o valor total em reais que chega na conta."*
```

**Justificativa**: Sincronização da modificação com o arquivo de diretrizes YAML, garantindo que o roteiro usado pelo agente contenha as mesmas instruções.

#### Alteração 2: Orientação Específica para o Agente

**Linha adicionada (70):**
```python
➔ *"IMPORTANTE: Sempre pergunte especificamente sobre o Bolsa Família e colete o valor exato em reais que a família recebe. Essa informação é essencial para a avaliação de elegibilidade do BPC Loas."*
```

**Justificativa**: Orientação clara para o agente sobre a importância de coletar essa informação específica para a avaliação de elegibilidade.

## Comportamento Atual vs. Novo Comportamento

### Antes das Modificações:
- O agente mencionava Bolsa Família como exemplo de renda
- Não havia coleta específica do valor do Bolsa Família
- A informação poderia ser perdida ou não coletada adequadamente

### Após as Modificações:
- O agente faz pergunta específica sobre recebimento de Bolsa Família
- Coleta o valor exato em reais que a família recebe
- Tem orientação clara sobre a importância dessa informação para elegibilidade

## Impacto
- ✅ Garante coleta sistemática da informação sobre Bolsa Família
- ✅ Melhora a qualidade dos dados para avaliação de elegibilidade
- ✅ Mantém consistência com as regras existentes de elegibilidade
- ✅ Não afeta outros comportamentos do agente

## Validação
- [x] Modificações implementadas apenas na seção relevante (ambos os arquivos)
- [x] Linguagem e tom consistentes com o roteiro existente
- [x] Sem erros de linting (ambos os arquivos)
- [x] Não reescreveu todo o prompt, apenas adições cirúrgicas
- [x] Sincronização entre arquivo de diretrizes YAML e arquivo replace_map.py
- [x] Roteiro usado pelo agente contém as modificações necessárias

## Correções Aplicadas
- **Revisão 1**: Removida a informação incorreta que indicava que "Bolsa Família não conta para o cálculo da renda per capita"
- A orientação agora foca apenas na importância de coletar a informação para avaliação de elegibilidade
- Corrigido em ambos os arquivos: `bpc_loas_triagem.yml` e `replace_map.py`

## Próximos Passos
1. Monitorar o comportamento do agente após as mudanças
2. Verificar se a informação está sendo coletada adequadamente
3. Avaliar se há necessidade de ajustes adicionais
