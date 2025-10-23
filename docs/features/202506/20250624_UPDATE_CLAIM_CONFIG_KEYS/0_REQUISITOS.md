Objetivo: Criar scripts para fazer uma migracao alterando as chaves do dynamodb do Claim Configs

Contexto:
- Atualmente os endpoints do claim config requerem ter o partner_id para executar qualquer atividade CRUD de item individual. Isso foi por questoes historicas, pois antes nao havia um uuid para claim, mas sim o applicant phone number.

## Plano de Migração - Claim Config Keys

### **Objetivo**
Migrar as chaves do DynamoDB dos Claim Configs para remover a dependência do `partner_id` nas operações CRUD individuais, mantendo apenas o `claim_id` como identificador único.

### **Plano Simples**

• **1. Criar novas funções de chaves** - Implementar versões das funções em `keys.py` que usem apenas `claim_id` como PK/SK, mantendo as atuais para compatibilidade

• **2. Script de migração de dados** - Criar script que:
  - Escaneia todos os Claim Configs existentes
  - Cria novos registros com chaves baseadas apenas em `claim_id`
  - Mantém dados originais intactos durante migração

• **3. Atualizar CRUD operations** - Modificar funções em `crud.py` para usar novas chaves, mantendo fallback para chaves antigas

• **4. Atualizar API endpoints** - Remover dependência de `partner_id` dos endpoints, extraindo do contexto de autenticação quando necessário

• **5. Teste e validação** - Executar migração em ambiente de staging primeiro, validar integridade dos dados e funcionamento dos endpoints

• **6. Deploy e limpeza** - Aplicar em produção e posteriormente remover código legado das chaves antigas

### **Estrutura de Chaves Proposta**
- **Atual**: `PK="CLAIM#{partner_id}"`, `SK="CONFIG#{claim_id}"`
- **Nova**: `PK="CLAIM_CONFIG"`, `SK="CONFIG#{claim_id}"`

Este plano garante migração segura sem downtime, mantendo compatibilidade durante transição.
