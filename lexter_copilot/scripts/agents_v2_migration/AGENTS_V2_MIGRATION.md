# Migrando Agentes para V2

Este documento descreve o processo de migração dos agentes da pasta `agents` para a nova estrutura em `agents_v2`.

## Visão Geral

1. A migração será feita gradualmente, mantendo a versão antiga funcionando enquanto a nova é implementada
2. O controle de qual versão será usada é feito através de feature flags
3. Os agentes serão migrados mantendo a mesma interface pública
4. Os testes serão atualizados para cobrir ambas as versões

## Passos para Migração

### 1. Criar Nova Versão do Agente

1. Identifique a última versão do agente na pasta `agents` (ex: v2)
2. Crie uma nova pasta em `agents_v2` com versão incrementada (ex: v3)
3. Execute o script `first_pull_request.py` passando os parâmetros:
   ```python
   subject_folder = "pieces"  # pasta do agente (ex: pieces, litigation)
   agent_name = "my_agent"    # nome do agente
   current_version = "v2"     # versão atual em agents/
   new_version = "v3"        # nova versão em agents_v2/
   ```

### 2. Configuração Automática

O script `first_pull_request.py` irá:

1. Criar uma nova branch git para a migração
2. Copiar os arquivos do agente para a nova estrutura
3. Configurar o mapeamento de versões:
   ```yaml
   agents:
     my_agent:
       stable: v2
       myAgentV2Enabled: v3
   ```
4. Atualizar os testes do router para incluir casos com a feature flag
5. Criar a feature flag no LaunchDarkly

### 3. Validação

1. Teste localmente com a feature flag ativada e desativada
2. Verifique se o roteamento está funcionando corretamente
3. Compare os resultados entre as versões
4. Documente quaisquer diferenças de comportamento

### 4. Processo de Pull Request

1. Revise as mudanças feitas pelo script
2. Faça ajustes necessários no código migrado
3. Execute e verifique os testes
4. Submeta o pull request para revisão

## Exemplo de Uso
