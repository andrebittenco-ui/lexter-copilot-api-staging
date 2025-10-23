# Passo a Passo: Migração de Prompts para Langfuse

## 1. Criação do Serviço Langfuse

### 1.1 Criar estrutura de diretórios
```markdown:docs/features/20250729_MIGRATE_PROMPT_LANGFUSE/1_PASSO_A_PASSO.md
<code_block_to_apply_changes_from>
lexter_copilot/external_services/langfuse/
├── __init__.py
├── client.py
├── schemas.py
├── prompt_manager.py
└── README.md
```

### 1.2 Implementar cliente Langfuse (`client.py`)
```python
from typing import Dict, List, Optional
from langfuse import Langfuse
from lexter_copilot.core.config import cfg

class LangfuseClient:
    def __init__(self):
        self.client = Langfuse(
            public_key=cfg.langfuse.public_key,
            secret_key=cfg.langfuse.secret_key,
            host=cfg.langfuse.base_url
        )

    def create_prompt(self, name: str, prompt: str, version: str = "1.0.0", tags: List[str] = None) -> str:
        """Cria um novo prompt no Langfuse"""
        # Implementar criação de prompt

    def get_prompt(self, name: str, version: str = "1.0.0") -> Optional[str]:
        """Recupera um prompt do Langfuse"""
        # Implementar recuperação de prompt

    def update_prompt(self, name: str, prompt: str, version: str) -> str:
        """Atualiza um prompt existente"""
        # Implementar atualização de prompt

    def promote_prompt(self, name: str, from_version: str, to_version: str) -> bool:
        """Promove um prompt de uma versão para outra"""
        # Implementar promoção de prompt
```

### 1.3 Definir schemas (`schemas.py`)
```python
from pydantic import BaseModel
from typing import List, Optional

class LangfusePrompt(BaseModel):
    name: str
    version: str
    prompt: str
    tags: List[str] = []
    metadata: Dict[str, any] = {}

class PromptVersion(BaseModel):
    version: str
    is_active: bool
    created_at: str
```

## 2. Atualizar Schema SubAgent

### 2.1 Modificar `lexter_copilot/schemas/whatsapp.py`
```python
class SubAgent(BaseModel):
    # ... campos existentes ...

    # Novos campos para Langfuse
    langfuse_prompt_name: Optional[str] = None  # Nome do prompt no Langfuse
    langfuse_prompt_version: Optional[str] = None  # Versão do prompt no Langfuse
    use_langfuse_prompt: bool = False  # Flag para usar prompt do Langfuse

    # Campos existentes (manter compatibilidade)
    instructions: str = "You are a helpful Agent"
    complete_prompt: List[dict] = []
```

## 3. Atualizar Serviço LLM Invoke

### 3.1 Modificar `lexter_copilot/services/llm_invoke/service.py`

#### 3.1.1 Adicionar import do Langfuse
```python
from lexter_copilot.external_services.langfuse.client import LangfuseClient
```

#### 3.1.2 Modificar função `_prepare_llm_messages`
```python
def _prepare_llm_messages(
    agent: SubAgent,
    messages: List[dict],
    memory: Optional[AgentMemory],
    change_instructions: Optional[str],
    extra_memory_msg: Optional[dict],
    selected_blocks: List[kb.KnowledgeBlock],
    support_docs: List[SupportDoc],
    appended_messages: Optional[List[dict]],
    replace_map: Dict[str, str],
) -> List[dict]:
    """Prepare LLM messages with system prompt and chat history."""

    # NOVA LÓGICA: Verificar se deve usar prompt do Langfuse
    if agent.use_langfuse_prompt and agent.langfuse_prompt_name:
        return _prepare_llm_messages_langfuse(
            agent=agent,
            messages=messages,
            memory=memory,
            change_instructions=change_instructions,
            extra_memory_msg=extra_memory_msg,
            selected_blocks=selected_blocks,
            support_docs=support_docs,
            appended_messages=appended_messages,
            replace_map=replace_map,
        )

    # LÓGICA EXISTENTE: Manter compatibilidade
    if agent.complete_prompt:
        return _prepare_llm_messages_complete_prompt(...)

    # ... resto da lógica existente ...
```

#### 3.1.3 Criar nova função `_prepare_llm_messages_langfuse`
```python
def _prepare_llm_messages_langfuse(
    agent: SubAgent,
    messages: List[dict],
    memory: Optional[AgentMemory],
    change_instructions: Optional[str],
    extra_memory_msg: Optional[dict],
    selected_blocks: List[kb.KnowledgeBlock],
    support_docs: List[SupportDoc],
    appended_messages: Optional[List[dict]],
    replace_map: Dict[str, str],
) -> List[dict]:
    """Prepare LLM messages using Langfuse prompt."""

    # Recuperar prompt do Langfuse
    langfuse_client = LangfuseClient()
    langfuse_prompt = langfuse_client.get_prompt(
        name=agent.langfuse_prompt_name,
        version=agent.langfuse_prompt_version or "1.0.0"
    )

    if not langfuse_prompt:
        # Fallback para prompt local se Langfuse falhar
        logger.warning(f"Failed to retrieve prompt {agent.langfuse_prompt_name} from Langfuse, using local fallback")
        return _prepare_llm_messages_fallback(agent, messages, memory, ...)

    # Aplicar substituições no prompt do Langfuse
    system_prompt = deepcopy(langfuse_prompt)

    # Aplicar change instructions
    if change_instructions:
        system_prompt += "\n\nInstruções adicionais do revisor: " + change_instructions

    # Aplicar substituições (mesma lógica existente)
    system_prompt = system_prompt.replace("{{current_date}}", str(datetime.now().date()))

    if memory:
        system_prompt = memory.replace_memory_placeholders(system_prompt)

    system_prompt = _replace_knowledge_blocks_placeholders(system_prompt)

    for key, value in replace_map.items():
        placeholder = "{{" + key + "}}"
        system_prompt = system_prompt.replace(placeholder, value)

    # Construir mensagens
    llm_messages = [{"role": "system", "content": system_prompt}] + messages

    # Adicionar knowledge blocks, support docs, etc. (mesma lógica existente)
    if selected_blocks:
        kb_llm_message = kb.format_knowledge_blocks_message(selected_blocks, role="system")
        llm_messages.insert(1, kb_llm_message)

    # ... resto da lógica de adição de mensagens ...

    return llm_messages
```

## 4. Criar Script de Migração

### 4.1 Criar `lexter_copilot/scripts/migrate_prompts_to_langfuse.py`
```python
"""
Script para migrar prompts existentes para o Langfuse.
"""
import json
from pathlib import Path
from typing import Dict, List

from lexter_copilot.external_services.langfuse.client import LangfuseClient
from lexter_copilot.agents.communication.laas_whatsapp_internal.base import LaasWhatsappInternalBaseAgent

def migrate_agent_prompts_to_langfuse():
    """Migra prompts dos agentes para o Langfuse."""

    # 1. Identificar todos os agentes que usam prompts
    agents_to_migrate = [
        # Lista de agentes com seus prompts
        {
            "name": "task_management_agent",
            "prompt_type": "complete_prompt",
            "langfuse_name": "task_management_system_prompt",
            "content": system_prompt  # do task_management_agent
        },
        # ... outros agentes
    ]

    # 2. Migrar cada prompt
    langfuse_client = LangfuseClient()

    for agent_config in agents_to_migrate:
        try:
            # Criar prompt no Langfuse
            prompt_id = langfuse_client.create_prompt(
                name=agent_config["langfuse_name"],
                prompt=agent_config["content"],
                version="1.0.0",
                tags=["migrated", "agent", agent_config["name"]]
            )

            print(f"✅ Migrated {agent_config['name']} to Langfuse: {prompt_id}")

        except Exception as e:
            print(f"❌ Failed to migrate {agent_config['name']}: {e}")

def update_agent_configs_to_use_langfuse():
    """Atualiza configurações dos agentes para usar Langfuse."""

    # Atualizar SubAgent configurations
    updated_agents = {
        "task_management_agent": SubAgent(
            name="task_management_agent",
            version="2.1.0",
            model="gpt-4.1",
            temperature=0.1,
            max_tokens=4096,
            # NOVOS CAMPOS
            use_langfuse_prompt=True,
            langfuse_prompt_name="task_management_system_prompt",
            langfuse_prompt_version="1.0.0",
            # MANTER CAMPOS EXISTENTES PARA FALLBACK
            complete_prompt=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            tools=[create_task, update_task, delete_task],
            tool_choice="auto",
        )
    }

    return updated_agents
```

## 5. Atualizar Configurações

### 5.1 Adicionar configurações Langfuse em `lexter_copilot/config_files/base.yml`
```yaml
langfuse:
  mask_input: false
  mask_output: false
  tags: []
  base_url: "https://langfuse.lexter.ai"
  project_id: "clzu71wu7000514enw16xxm16"
  # NOVAS CONFIGURAÇÕES
  public_key: "${LANGFUSE_PUBLIC_KEY}"
  secret_key: "${LANGFUSE_SECRET_KEY}"
  prompt_management:
    enabled: true
    fallback_to_local: true
    cache_ttl: 300  # 5 minutos
```

### 5.2 Atualizar `lexter_copilot/core/config.py`
```python
class LangfuseConfig(BaseModel):
    mask_input: bool = False
    mask_output: bool = False
    tags: List[str] = []
    base_url: str = "https://langfuse.lexter.ai"
    project_id: str = "clzu71wu7000514enw16xxm16"
    # NOVOS CAMPOS
    public_key: Optional[str] = None
    secret_key: Optional[str] = None
    prompt_management: Dict[str, any] = {
        "enabled": True,
        "fallback_to_local": True,
        "cache_ttl": 300
    }
```

## 6. Implementar Cache e Fallback

### 6.1 Criar sistema de cache para prompts
```python
# lexter_copilot/external_services/langfuse/prompt_manager.py
import time
from typing import Dict, Optional

class PromptCache:
    def __init__(self, ttl: int = 300):
        self.cache: Dict[str, Dict] = {}
        self.ttl = ttl

    def get(self, key: str) -> Optional[str]:
        if key in self.cache:
            entry = self.cache[key]
            if time.time() - entry["timestamp"] < self.ttl:
                return entry["prompt"]
            else:
                del self.cache[key]
        return None

    def set(self, key: str, prompt: str):
        self.cache[key] = {
            "prompt": prompt,
            "timestamp": time.time()
        }
```

### 6.2 Implementar fallback robusto
```python
def _prepare_llm_messages_fallback(
    agent: SubAgent,
    messages: List[dict],
    memory: Optional[AgentMemory],
    # ... outros parâmetros
) -> List[dict]:
    """Fallback para quando Langfuse não está disponível."""

    logger.warning(f"Using fallback prompt for agent {agent.name}")

    # Usar prompt local como fallback
    if agent.complete_prompt:
        return _prepare_llm_messages_complete_prompt(...)
    else:
        return _prepare_llm_messages(...)  # Lógica padrão
```

## 7. Criar Interface de Gerenciamento

### 7.1 Criar API endpoints para gerenciar prompts
```python
# lexter_copilot/api/prompt_management.py
from fastapi import APIRouter, HTTPException
from lexter_copilot.external_services.langfuse.client import LangfuseClient

router = APIRouter(prefix="/prompts", tags=["prompt-management"])

@router.post("/")
async def create_prompt(prompt_data: LangfusePrompt):
    """Cria um novo prompt no Langfuse."""
    try:
        client = LangfuseClient()
        prompt_id = client.create_prompt(
            name=prompt_data.name,
            prompt=prompt_data.prompt,
            version=prompt_data.version,
            tags=prompt_data.tags
        )
        return {"prompt_id": prompt_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{name}/{version}")
async def get_prompt(name: str, version: str):
    """Recupera um prompt do Langfuse."""
    try:
        client = LangfuseClient()
        prompt = client.get_prompt(name=name, version=version)
        if not prompt:
            raise HTTPException(status_code=404, detail="Prompt not found")
        return {"prompt": prompt}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{name}/{version}")
async def update_prompt(name: str, version: str, prompt_data: LangfusePrompt):
    """Atualiza um prompt existente."""
    try:
        client = LangfuseClient()
        prompt_id = client.update_prompt(
            name=name,
            prompt=prompt_data.prompt,
            version=version
        )
        return {"prompt_id": prompt_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{name}/promote")
async def promote_prompt(name: str, from_version: str, to_version: str):
    """Promove um prompt de uma versão para outra."""
    try:
        client = LangfuseClient()
        success = client.promote_prompt(
            name=name,
            from_version=from_version,
            to_version=to_version
        )
        return {"success": success}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

## 8. Testes e Validação

### 8.1 Criar testes unitários
```python
# tests/unit/test_langfuse_prompt_management.py
import pytest
from unittest.mock import Mock, patch
from lexter_copilot.external_services.langfuse.client import LangfuseClient
from lexter_copilot.services.llm_invoke.service import _prepare_llm_messages_langfuse

def test_langfuse_prompt_retrieval():
    """Testa recuperação de prompt do Langfuse."""
    with patch('lexter_copilot.external_services.langfuse.client.LangfuseClient') as mock_client:
        mock_client.return_value.get_prompt.return_value = "Test prompt"

        # Testar recuperação de prompt
        result = _prepare_llm_messages_langfuse(...)
        assert "Test prompt" in result[0]["content"]

def test_langfuse_fallback():
    """Testa fallback quando Langfuse não está disponível."""
    with patch('lexter_copilot.external_services.langfuse.client.LangfuseClient') as mock_client:
        mock_client.return_value.get_prompt.return_value = None

        # Testar fallback para prompt local
        result = _prepare_llm_messages_fallback(...)
        # Verificar que usa prompt local
```

### 8.2 Criar testes de integração
```python
# tests/integration/test_langfuse_integration.py
def test_full_langfuse_workflow():
    """Testa workflow completo com Langfuse."""
    # 1. Criar prompt no Langfuse
    # 2. Configurar agente para usar Langfuse
    # 3. Executar agente
    # 4. Verificar que usa prompt do Langfuse
```

## 9. Documentação e Treinamento

### 9.1 Criar documentação para equipes
```markdown
# Guia de Gerenciamento de Prompts via Langfuse

## Para Equipe de Negócios
- Como visualizar prompts ativos
- Como solicitar mudanças de prompts
- Como aprovar novas versões

## Para Equipe de Marketing
- Como criar variações de prompts para A/B testing
- Como monitorar performance de diferentes prompts

## Para Equipe Jurídica
- Como revisar e aprovar mudanças em prompts
- Como garantir compliance em prompts
```

### 9.2 Criar processo de deploy
```bash
# scripts/deploy_langfuse_prompts.sh
#!/bin/bash

# 1. Migrar prompts existentes
python -m lexter_copilot.scripts.migrate_prompts_to_langfuse

# 2. Atualizar configurações dos agentes
python -m lexter_copilot.scripts.update_agent_configs

# 3. Executar testes
pytest tests/unit/test_langfuse_prompt_management.py
pytest tests/integration/test_langfuse_integration.py

# 4. Deploy gradual (feature flag)
echo "Prompts migrados com sucesso para Langfuse!"
```

## 10. Monitoramento e Observabilidade

### 10.1 Adicionar métricas
```python
# lexter_copilot/services/analytics/langfuse_metrics.py
def track_prompt_usage(agent_name: str, prompt_source: str, success: bool):
    """Rastreia uso de prompts (Langfuse vs local)."""
    # Implementar métricas para monitorar:
    # - Quantos prompts vêm do Langfuse vs local
    # - Taxa de sucesso/falha do Langfuse
    # - Performance de diferentes versões de prompts
```

### 10.2 Adicionar alertas
```python
# lexter_copilot/external_services/slack/langfuse_alerts.py
def alert_langfuse_failure(agent_name: str, error: str):
    """Alerta quando Langfuse falha."""
    # Enviar alerta para Slack quando Langfuse não está disponível
```

## Cronograma de Implementação

### Fase 1 (Semana 1-2): Infraestrutura
- [ ] Criar serviço Langfuse
- [ ] Implementar cliente e schemas
- [ ] Atualizar configurações

### Fase 2 (Semana 3-4): Integração
- [ ] Atualizar LLM Invoke Service
- [ ] Implementar cache e fallback
- [ ] Criar script de migração

### Fase 3 (Semana 5-6): Testes e Deploy
- [ ] Implementar testes
- [ ] Migrar prompts existentes
- [ ] Deploy gradual com feature flags

### Fase 4 (Semana 7-8): Interface e Documentação
- [ ] Criar API de gerenciamento
- [ ] Documentar processos
- [ ] Treinar equipes

## Considerações de Segurança

1. **Autenticação**: Implementar autenticação robusta para API de gerenciamento
2. **Auditoria**: Log de todas as mudanças em prompts
3. **Versionamento**: Manter histórico completo de versões
4. **Backup**: Backup automático de prompts no Langfuse
5. **Rollback**: Capacidade de reverter para versões anteriores rapidamente

## Métricas de Sucesso

1. **100% dos prompts migrados** para Langfuse
2. **Zero downtime** durante migração
3. **Tempo de resposta < 100ms** para recuperação de prompts
4. **Taxa de sucesso > 99.9%** para operações do Langfuse
5. **Adoção por equipes** de Negócios, Marketing e Jurídico
```

Este passo a passo fornece uma estratégia completa para migrar os prompts dos agentes para o Langfuse, mantendo compatibilidade com o sistema atual e permitindo que outras equipes gerenciem os prompts sem depender de código.
