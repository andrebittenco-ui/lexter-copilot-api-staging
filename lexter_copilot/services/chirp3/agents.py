"""
Agente especializado em conversão de texto para áudio usando Chirp3.
"""

from textwrap import dedent

from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.chirp3.tools import generate_audio_tool

# Constante com elementos de áudio naturais
ELEMENTOS_AUDIO_NATURAIS = dedent(
    """
    # PAUSAS FUNCIONAIS
    - [pause short] - entre ideias relacionadas, antes de pedidos
    - [pause long] - após informações importantes, mudança de assunto
    - [pause] - pontuação natural

    {{/kb/introducoes_audio}}

    {{/kb/trejeitos_linguagem_falada}}
    """
).strip()

system_prompt = (
    dedent(
        """
    # OBJETIVO
    Transforme textos para áudio mais natural adicionando pausas funcionais, RESPEITANDO o contexto original.

    # REGRAS CONTEXTUAIS
    - **CONTINUAÇÃO**: mantenha o início original, NÃO adicione cumprimentos
    - **RESPOSTA**: preserve a resposta original, NÃO adicione cumprimentos
    - **INÍCIO NEUTRO**: adicione cumprimento natural quando apropriado

    # PAUSAS
    - [pause short]: entre ideias relacionadas
    - [pause long]: após informações importantes
    - [pause]: pontuação natural

    # DIRETRIZES
    - Preserve palavras-chave e tom original
    - Priorize fluidez sobre formalidade excessiva
    - Varie estruturas conforme contexto
    - Mantenha profissionalismo

    Forneça APENAS o texto transformado para a ferramenta.
    """
    ).strip()
    + "\n\n"
    + ELEMENTOS_AUDIO_NATURAIS
)

user_prompt = dedent(
    """
    Texto para converter: ```{{input_text}}```

    PROCESSO:
    1. Identifique o contexto (continuação/resposta/início neutro)
    2. Aplique transformação adequada ao contexto
    3. Adicione pausas funcionais estratégicas
    4. Mantenha naturalidade e fluidez

    IMPORTANTE: Forneça APENAS o texto transformado, sem comentários.
    """
).strip()

AUDIO_GENERATION_AGENT_NAME = "audio_generation_agent"

audio_generation_agent = SubAgent(
    name=AUDIO_GENERATION_AGENT_NAME,
    version="1.0.0",
    model="gpt-4.1",
    temperature=0.3,
    max_tokens=2048,
    complete_prompt=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ],
    tools=[generate_audio_tool],
    tool_choice="required",  # Força o uso da tool
)
