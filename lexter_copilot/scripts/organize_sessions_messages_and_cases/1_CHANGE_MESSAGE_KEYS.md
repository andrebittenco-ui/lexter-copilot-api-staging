# Migração da Estrutura de Chaves das Mensagens

## Objetivo
Atualizar a estrutura das chaves das mensagens no DynamoDB para melhor suportar os padrões de acesso.

## Mudanças na Estrutura

| Entidade | PK | SK | GSI1_PK | GSI1_SK |
|----------|----|----|---------|----------|
| Antes | "MSG#{msg_id}" | "MSG" | "MSG#SESSION#{session_id}" | "{msg_date}#{msg_id}" |
| Depois | "SESSION#{session_id}" | "MSG#{msg_date}#{msg_id}" | "MSG#{type}" | "{msg_date}#{session_id}#{msg_id}" |

## Plano de Migração Revisado

1. Dupla escrita
2. Migração do histórico
3. Flip da leitura
4. Cleanup

### Fase 1: Dupla Escrita
```
# 1.1 Deploy do código de dupla escrita
def write_message(table, message: schemas.Message):
    # Escrever no formato antigo (principal)
    write_old_format(table, message)
    # Escrever também no formato novo (shadow)
    write_new_format(table, message)

# 1.2 Verificação periódica de consistência
def verify_dual_write_consistency():
    # Verificar se todas mensagens novas estão em ambos formatos
    # Métricas de monitoramento específicas para dupla escrita
```

### Fase 2: Migração do Histórico
```
def migrate_historical_messages(table, batch_size=100):
    # Migrar apenas mensagens antigas que não têm versão nova
    messages = get_messages_without_new_format(table)
    for batch in chunks(messages, batch_size):
        process_batch(batch)

    # Validar que todas mensagens têm sua versão nova
    verify_all_messages_have_new_format()
```

### Fase 3: Flip da Leitura
```
# 3.1 Deploy do código de leitura híbrida controlado por feature flag
def get_session_messages(table, session_id: str):
    # Feature flag do LaunchDarkly para controlar o rollout
    use_new_format = ld_client.variation("use-new-message-format", user, False)

    if use_new_format:
        # Tentar primeiro no formato novo
        new_format_msgs = query_new_format_messages(table, session_id)
        if new_format_msgs:
            return new_format_msgs

    # Fallback para formato antigo
    return query_old_format_messages(table, session_id)

# 3.2 Monitoramento intensivo com métricas por feature flag
def monitor_read_patterns():
    # Monitorar % de usuários com feature flag ativada
    # Monitorar % de leituras vindas do novo formato por grupo de usuários
    # Monitorar latência comparativa entre formatos
    # Monitorar erros separados por formato
```

### Fase 4: Cleanup
```
# 4.1 Remover código de fallback para leitura antiga
def get_session_messages(table, session_id: str):
    return query_new_format_messages(table, session_id)

# 4.2 Remover dados antigos
def cleanup_old_format():
    # Remover dados no formato antigo
    # Manter backup por 30 dias
```

---

Analisando a migração proposta, aqui estão os principais problemas que podem surgir durante o período de transição:

1. **Inconsistência na Leitura de Dados**
```python
# Código antigo busca mensagens por
"MSG#SESSION#{session_id}"  # No GSI1_PK

# Código novo busca por
"SESSION#{session_id}"      # No PK
```
Durante a migração, mensagens podem existir em ambos os formatos, causando:
- Leituras incompletas de mensagens de uma sessão
- Duplicação de mensagens se não houver controle
- Ordenação incorreta das mensagens

2. **Problemas com Queries Existentes**
```python
# Queries antigas que precisarão ser adaptadas:
- Queries que usam MSG#{msg_id} como PK
- Queries que dependem do GSI1 antigo
- Aplicações que assumem o formato antigo das chaves
```

3. **Desafios na Migração**
```python
def get_non_migrated_messages(table):
    # Este código só pega mensagens antigas
    # Problemas potenciais:
    # - Mensagens novas sendo criadas durante a migração
    # - Consistência eventual do DynamoDB pode afetar a migração
    # - Não há tratamento de falhas durante a migração
```

4. **Problemas de Concorrência**
```python
# Durante a migração:
- Escritas simultâneas podem criar registros duplicados
- Updates podem ser perdidos se não houver controle de versão
- Necessidade de lock ou controle de concorrência
```

5. **Sugestões de Mitigação**:
```markdown
1. Implementar versionamento de registros
2. Criar período de dupla escrita (write both formats)
3. Implementar queries que busquem em ambos os formatos
4. Adicionar flags de migração nos registros
5. Criar rollback strategy
```

6. **Problemas de Deploy**
```markdown
Ordem sugerida de deploy:
1. Deploy do código que suporta leitura dos dois formatos
2. Migração dos dados
3. Deploy do código que escreve no novo formato
4. Cleanup dos dados antigos
```

O ideal seria criar um plano de migração detalhado que inclua:
- Estratégia de rollback
- Monitoramento específico para o período de migração
- Testes de integração que validem ambos os formatos
- Documentação clara para todo o time sobre o período de transição
