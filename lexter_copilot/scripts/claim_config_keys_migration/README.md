# Script de Migração das Chaves do Claim Config

Este script executa a **Etapa 2** do plano de migração das chaves do DynamoDB dos Claim Configs.

## Objetivo

Migrar as chaves do DynamoDB dos Claim Configs para remover a dependência do `partner_id` nas operações CRUD individuais, mantendo apenas o `claim_id` como identificador único.

## Estrutura de Chaves

### Antiga (mantida para compatibilidade)
- `PK="CLAIM#{partner_id}"`
- `SK="CONFIG#{claim_id}"`

### Nova (implementada)
- `PK="CLAIM_CONFIG"`
- `SK="CONFIG#{claim_id}"`

## Como Usar

### 1. DRY RUN (Recomendado primeiro)
```bash
cd lexter_copilot/scripts/claim_config_keys_migration
python migrate_claim_config_keys.py
```

O DRY RUN irá:
- Escanear todos os Claim Configs existentes
- Preparar novos items com as chaves atualizadas
- Mostrar estatísticas sem fazer alterações no banco

### 2. Execução Real
```bash
python migrate_claim_config_keys.py --execute
```

⚠️ **ATENÇÃO**: A execução real irá:
- Criar novos registros com as chaves atualizadas
- Manter os dados originais intactos
- Solicitar confirmação digitando 'YES'

## Funcionalidades

### 🔍 Escaneamento Inteligente
- Usa GSI1 para escanear todos os Claim Configs eficientemente
- Suporte a paginação para grandes volumes de dados
- Deserialização automática dos items do DynamoDB

### 🔄 Migração Segura
- Modo DRY RUN para validação prévia
- Confirmação obrigatória para execução real
- Mantém dados originais intactos durante migração
- Inserção em lote (batch) para melhor performance

### ✅ Validação
- Contagem automática de items antes e depois
- Verificação de integridade dos dados
- Relatório detalhado de erros

### 📊 Relatórios
- Estatísticas completas da migração
- Log detalhado de progresso
- Identificação de erros com contexto

## Exemplo de Saída

```
🔧 Script de Migração das Chaves do Claim Config
============================================================
🔍 Modo DRY RUN - nenhuma alteração será feita
📋 Usando tabela: lexter-copilot-api-staging

🔍 Escaneando todos os Claim Configs existentes...
📊 Encontrados 150 Claim Configs até agora...
✅ Total de 150 Claim Configs encontrados

🔄 Preparando novos items com chaves atualizadas...
✅ 150 novos items preparados
❌ 0 erros encontrados

============================================================
📊 ESTATÍSTICAS FINAIS:
  Total de items existentes: 150
  Novos items preparados: 150
  Items migrados: 0
  Erros: 0
============================================================

✅ DRY RUN concluído com sucesso
📝 Para executar a migração real, use: python migrate_claim_config_keys.py --execute
```

## Pré-requisitos

- Acesso à tabela DynamoDB configurada
- Credenciais AWS configuradas
- Python 3.8+
- Dependências do projeto instaladas

## Segurança

- ✅ Sempre execute DRY RUN primeiro
- ✅ Teste em ambiente de staging
- ✅ Mantém dados originais intactos
- ✅ Confirmação obrigatória para execução real
- ✅ Logs detalhados para auditoria

## Próximos Passos

Após a migração bem-sucedida:

1. **Etapa 3**: Atualizar CRUD operations para usar novas chaves
2. **Etapa 4**: Atualizar API endpoints para remover dependência de `partner_id`
3. **Etapa 5**: Teste e validação completa
4. **Etapa 6**: Deploy em produção e limpeza do código legado

## Troubleshooting

### Erro: "Não foi possível extrair claim_id"
- Verifique se os items têm SK no formato correto: `CONFIG#{claim_id}`
- Items sem claim_id válido serão ignorados

### Erro: "Erro ao obter tabela"
- Verifique as credenciais AWS
- Confirme se a tabela existe e está acessível

### Performance lenta
- O script usa paginação automática
- Para grandes volumes, considere executar em horários de baixo tráfego
