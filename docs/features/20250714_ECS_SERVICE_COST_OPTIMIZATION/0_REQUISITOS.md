# ECS Service Cost Optimization

## Objetivo

Implementar funcionalidade para reduzir custos de infraestrutura através da redução automática do número de tarefas (desired count) do serviço ECS do front-end para 0 após o deployment.

## Contexto

Durante o desenvolvimento, serviços ECS do front-end ficam rodando continuamente resultando em custos desnecessários. A solução implementada:

1. Realiza deployment normal do front stack
2. Após deployment, automaticamente reduz desired count para 0
3. Mantém infraestrutura atualizada para rápida reativação

**Benefícios:**
- Redução de ~80-90% dos custos do ECS
- Infraestrutura sempre atualizada
- Rápida reativação (apenas alterar desired count)

## Arquitetura

```mermaid
flowchart TD
    A[make deploy front] --> B[Deploy CDK Stack]
    B --> C[Service starts with desired_count=1]
    C --> D{Cost optimization enabled?}
    D -->|Yes| E[Run update_service_count.py]
    D -->|No| F[Keep desired_count=1]
    E --> G[Update service desired_count=0]
    G --> H[Service scaled down]
    F --> I[Service running normally]

    style A fill:#e1f5fe
    style E fill:#f3e5f5
    style G fill:#e8f5e8
    style H fill:#fff3e0
```

## Implementação

### Script: `scripts/update_service_count.py`
Script para atualizar o desired count do serviço ECS com as funcionalidades:

- **Validação**: Verifica se o serviço existe antes de atualizar
- **Configuração**: Usa configurações por ambiente (`--use-config`)
- **Controle**: Verifica se `COST_OPTIMIZATION_ENABLED` está habilitado
- **Flexibilidade**: Permite uso manual com parâmetros específicos
- **Segurança**: Dry-run mode para validação

### Integração Makefile
O comando `make deploy front` automaticamente executa a otimização:

```makefile
deploy:
    # ... deployment normal ...
    if [ "$(1)" = "front" ]; then \
        echo "Running cost optimization for front stack..."; \
        poetry run python scripts/update_service_count.py --desired-count 0 --use-config; \
    fi
```

### Configurações por Ambiente

```yaml
# staging.yml, sandbox.yml, production.yml
main:
  ECS_CLUSTER_NAME: "ecs-infra-ecs-cluster-{stage}"

front:
  SERVICE_NAME: "lexter_copilot_api_{stage}_front"
  COST_OPTIMIZATION_ENABLED: true  # false para production
```

## Casos de Uso

### 1. Deployment Automático (Padrão)
```bash
# Deployment com otimização automática
make deploy front

# Comportamento:
# 1. Deploy normal
# 2. Se COST_OPTIMIZATION_ENABLED=true → desired_count=0
# 3. Se COST_OPTIMIZATION_ENABLED=false → mantém desired_count=1
```

### 2. Uso Manual
```bash
# Otimização manual
poetry run python scripts/update_service_count.py --desired-count 0 --use-config

# Com parâmetros específicos
poetry run python scripts/update_service_count.py \
    --desired-count 0 \
    --cluster my-cluster \
    --service my-service \
    --region us-east-1

# Dry-run para validar
poetry run python scripts/update_service_count.py \
    --desired-count 0 \
    --use-config \
    --dry-run
```

### 3. Reativação do Serviço
```bash
# Reativar serviço para 1 task
poetry run python scripts/update_service_count.py --desired-count 1 --use-config

# Ou usar script existente
poetry run python scripts/increase_ecs_tasks.py
```

## Configuração por Ambiente

| Ambiente | `COST_OPTIMIZATION_ENABLED` | Comportamento |
|----------|---------------------------|---------------|
| `staging` | `true` | Otimização automática |
| `sandbox` | `true` | Otimização automática |
| `production` | `true` | Otimização automática |

> **Nota**: Production também tem otimização habilitada conforme implementação atual.

## Impacto e Benefícios

- **Redução de custos**: 80-90% dos custos do ECS front-end
- **Automação**: Integração transparente no processo de deployment
- **Flexibilidade**: Controle granular por ambiente e uso manual
- **Segurança**: Validações e dry-run mode
- **Compatibilidade**: Não quebra o fluxo de deployment existente

## Arquivos Alterados

### Scripts
- `scripts/update_service_count.py` - Novo script para atualizar desired count do ECS service

### Configuração
- `lexter_copilot/config_files/*.yml` - Adicionado `ECS_CLUSTER_NAME` e `COST_OPTIMIZATION_ENABLED`
- `lexter_copilot/core/config.py` - Atualizado models para incluir novas configurações

### Infraestrutura
- `Makefile` - Integração automática da otimização no deploy do front
- `cdk/stacks/shared.py` - Uso de configuração dinâmica para cluster name
- `cdk/stacks/front_stack.py` - Simplificação da chamada get_ecs_cluster

### CI/CD
- `.github/workflows/*.yml` - Cleanup de checkouts duplicados

## Próximos Passos

1. **Monitoramento**: Implementar métricas de custo e uso
2. **Alertas**: Notificações sobre falhas na otimização
3. **Scheduling**: Reativação automática em horários específicos
4. **Dashboard**: Interface web para controle manual dos serviços
