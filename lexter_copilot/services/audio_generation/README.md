# Audio Generation Agent

Este módulo contém um agente especializado em converter texto escrito para um formato otimizado para síntese de voz e gerar áudio usando Chirp3.

## Arquivos

- `agents.py`: Contém o agente principal (`audio_generation_agent`) que transforma texto para formato otimizado para áudio
- `tools.py`: Contém a tool `generate_audio_tool` que gera o áudio usando Chirp3

## Como Usar

### Estrutura do Agente

O agente usa a estrutura `complete_prompt` e tem as seguintes características:

- **Nome**: `audio_generation_agent`
- **Modelo**: `gpt-4o`
- **Tool Choice**: `required` (força o uso da tool)
- **Tool**: `generate_audio_tool`

### Replace Map

O agente suporta as seguintes variáveis no `replace_map`:

- `{{input_text}}`: O texto original a ser convertido
- `{{audio_generation_guidelines}}`: Diretrizes específicas para a conversão

### Exemplo de Uso

```python
from lexter_copilot.services.audio_generation.agents import audio_generation_agent
from lexter_copilot.services.llm_invoke.service import invoke_llm

# Configurar replace_map
replace_map = {
    "input_text": "Você precisa enviar os documentos até sexta-feira.",
    "audio_generation_guidelines": """
    - Mantenha um tom profissional mas amigável
    - Use pausas para enfatizar informações importantes
    - Adicione confirmações ao final das instruções
    """
}

# Usar o agente (exemplo conceitual)
response = invoke_llm(
    agent=audio_generation_agent,
    messages=[],
    replace_map=replace_map,
    # ... outros parâmetros necessários
)
```

## Processo de Conversão

1. **Input**: Texto comum escrito para mensagem
2. **Transformação**: O agente adiciona trejeitos, pausas e expressividade
3. **Geração**: A tool `generate_audio_tool` converte para áudio usando Chirp3
4. **Output**: Áudio otimizado com configurações padrão

### Exemplo de Transformação

**Texto original**:
```
"Você precisa enviar os documentos até sexta-feira."
```

**Texto otimizado para áudio**:
```
"Oi! Olha, você vai precisar enviar aqueles documentos até sexta-feira, tá bom? É importante não esquecer!"
```

## Configurações da Tool

A `generate_audio_tool` usa as seguintes configurações padrão:

- **Voz**: `Chirp3Voice.KORE`
- **Estilo**: `SpeakingStyle.CONVERSATIONAL`
- **Velocidade**: `1.1`
- **Markup**: Habilitado
- **Debug**: Desabilitado

## Constante COMO_GERAR_TEXTO_PARA_CHIRP3

Esta constante contém diretrizes específicas para otimização de texto para Chirp3 e inclui um placeholder `{{audio_generation_guidelines}}` que pode ser personalizado via `replace_map`.

A constante inclui:
- Trejeitos e expressividade
- Estrutura para áudio
- Exemplos de transformação
