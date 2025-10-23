# Support Docs Service Refactor

## Objetivo

Refatorar a implementação atual de support docs para uma estrutura de serviço padronizada, seguindo o padrão estabelecido pelos knowledge blocks e outros serviços do sistema.

## Contexto

Atualmente, os support docs estão implementados de forma isolada em `lexter_copilot/agents/communication/laas_whatsapp_internal/support_docs.py`, o que cria dependências circulares e dificulta a reutilização e manutenção do código. Esta implementação precisa ser migrada para uma estrutura de serviço centralizada.

## Esquema/Estrutura

### Estrutura Atual
```
lexter_copilot/agents/communication/laas_whatsapp_internal/
├── support_docs.py  # Implementação atual
└── base.py         # Usa SupportDoc

lexter_copilot/assets/
├── shared_support_docs.yml
└── crew-specific support_docs.yml files
```

### Nova Estrutura Proposta
```
lexter_copilot/services/support_docs/
├── __init__.py         # Exports principais
├── schemas.py          # SupportDoc e modelos relacionados
├── crud.py            # Operações de carregamento e busca
├── logic.py           # Lógica de seleção e processamento
├── enums.py           # Enums específicos se necessário
├── assets/            # YAML files migrados
│   ├── shared_support_docs.yml
│   └── crew-specific files
└── README.md          # Documentação do serviço
```

## Requisitos Funcionais

1. **Migração de Modelos**
   - Mover `SupportDoc` para `schemas.py`
   - Manter compatibilidade com a API atual
   - Adicionar validações apropriadas

2. **Operações CRUD**
   - `load_support_docs()` - Carregar docs de arquivos YAML
   - `get_one()` - Buscar doc específico por código
   - `get_many()` - Buscar múltiplos docs por códigos
   - `get_all()` - Buscar todos os docs

3. **Lógica de Negócio**
   - Seleção inteligente de support docs
   - Filtragem por stage
   - Geração de mensagens formatadas

4. **Assets Management**
   - Mover arquivos YAML para `assets/` do serviço
   - Manter estrutura de dados atual
   - Suporte a diferentes stages (staging/production)

5. **Migração Segura**
   - Atualizar todas as importações existentes
   - Manter funcionalidade atual intacta
   - Remover implementação antiga após validação

## Casos de Uso

### Carregamento de Support Docs
```python
from lexter_copilot.services.support_docs import load_support_docs, get_one

# Carregar docs de arquivo específico
docs = load_support_docs(fpath=Path("crew_specific.yml"))

# Buscar doc específico
doc = get_one("how_to_photograph_documents")
```

### Seleção Inteligente
```python
from lexter_copilot.services.support_docs import select_relevant_docs

# Seleção baseada em códigos do agente
relevant_docs = select_relevant_docs(
    available_codes=agent.support_docs_codes,
    context=conversation_context
)
```

### Formatação de Mensagens
```python
from lexter_copilot.services.support_docs import format_support_docs_message

# Gerar mensagem formatada para o LLM
message = format_support_docs_message(support_docs_list)
```

## DOs e DON'Ts

### DOs ✅
1. **Manter compatibilidade**: Preservar a API atual durante a migração
2. **Seguir padrões**: Usar a mesma estrutura dos knowledge_blocks
3. **Documentar dependências**: Explicar claramente as dependências no README
4. **Testar migração**: Validar que toda funcionalidade continua funcionando
5. **Evitar imports circulares**: Estruturar as dependências corretamente
6. **Usar tipagem**: Manter tipagem forte com Pydantic
7. **Preservar assets**: Migrar arquivos YAML sem perder dados

### DON'Ts ❌
1. **Não quebrar funcionalidade**: Não alterar comportamento existente
2. **Não criar dependências circulares**: Evitar imports que causem loops
3. **Não duplicar código**: Remover implementação antiga após migração
4. **Não alterar estrutura YAML**: Manter formato atual dos arquivos
5. **Não misturar responsabilidades**: Separar claramente schemas, CRUD e lógica
6. **Não ignorar testes**: Garantir que testes existentes continuem passando

## Dependências e Evitar Imports Circulares

### Dependências Identificadas
- `lexter_copilot.core.config` - Para `cfg.STAGE`
- `lexter_copilot.core.settings` - Para `ASSETS_DIR`
- `pydantic` - Para modelos de dados
- `yaml` - Para carregamento de arquivos
- `pathlib` - Para manipulação de caminhos

### Como Evitar Imports Circulares
1. **Services Layer**: Support docs é um serviço de baixo nível
2. **Agents Layer**: Agentes importam do serviço, nunca o contrário
3. **Core Layer**: Usar apenas imports de configuração e settings
4. **Separation of Concerns**: Cada módulo tem responsabilidade única

## Roadmap/Próximos Passos

### Fase 1: Setup Inicial
1. Criar estrutura de pastas do serviço
2. Implementar schemas.py com SupportDoc
3. Criar README com documentação do serviço

### Fase 2: Implementação Core
1. Implementar crud.py com operações básicas
2. Migrar assets para nova estrutura
3. Implementar logic.py com seleção inteligente

### Fase 3: Migração
1. Atualizar imports em todos os arquivos que usam support docs
2. Validar funcionalidade mantida
3. Remover implementação antiga

### Fase 4: Validação
1. Executar testes existentes
2. Verificar que não há imports circulares
3. Documentar mudanças no CHANGELOG
