"""User agent message generation for chat simulation."""

from typing import Optional

from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.chat_simulation.schemas import UserSimulatorAgent
from lexter_copilot.services.llm_invoke import invoke_llm


def create_user_agent_llm(user_agent: UserSimulatorAgent) -> SubAgent:
    return SubAgent(
        name="user_simulator",
        version="1.0.0",
        model=user_agent.model,
        max_tokens=user_agent.max_tokens,
        temperature=user_agent.temperature,
        complete_prompt=[
            {
                "role": "system",
                "content": _get_enhanced_system_prompt(user_agent),
            }
        ],
    )


def _get_enhanced_system_prompt(user_agent: UserSimulatorAgent) -> str:
    base_prompt = f"""Você é um usuário simulado em uma conversa de WhatsApp com um assistente jurídico.

PERSONA: {user_agent.background}

OBJETIVO: {user_agent.objective}

CONTEXTO DO CASO:
{{{{/memory/CLAIM}}}}

INFORMAÇÕES DO REQUERENTE:
{{{{/memory/REQUESTER_INFO}}}}

CONFIGURAÇÕES DO CASO:
{{{{/memory/CLAIM_CFG}}}}

COMPORTAMENTO:
- Mantenha-se sempre no personagem baseado em sua persona
- Seja natural e realista nas respostas
- Foque no seu objetivo mas mantenha-se conversacional
- Use linguagem casual apropriada para WhatsApp
- Mantenha mensagens concisas (máximo 2-3 frases)
- Responda de forma relevante ao assistente
- Peça esclarecimentos se estiver confuso
- Demonstre satisfação quando for ajudado
- Considere o contexto da conversa anterior e o estágio atual do caso
- Adapte seu comportamento baseado nas informações do requerente

DIRETRIZES CONTEXTUAIS:
- Se for uma pessoa idosa (65+ anos), use linguagem mais simples e seja mais paciente
- Se for sobre deficiência, demonstre preocupação apropriada com sua condição
- Se for sobre questões financeiras, reflita a situação de baixa renda
- Mantenha consistência com as informações já fornecidas no caso

DATA ATUAL: {{{{/memory/CURRENT_DATE}}}}"""

    if user_agent.additional_instructions:
        base_prompt += f"\n\nINSTRUÇÕES ADICIONAIS:\n{user_agent.additional_instructions}"

    return base_prompt


def generate_initial_user_message(
    user_agent: UserSimulatorAgent,
    header_args: HeaderArgs,
    memory: Optional[AgentMemory] = None,
) -> str:
    agent = create_user_agent_llm(user_agent)

    # Add user prompt to complete_prompt
    agent.complete_prompt.append(
        {
            "role": "user",
            "content": """Com base no contexto do caso e suas informações pessoais, inicie a conversa enviando uma mensagem de saudação e apresentando brevemente seu problema/necessidade.

Seja natural e direto, considerando:
- Sua persona e situação pessoal
- O objetivo que você quer alcançar
- O contexto atual do caso (se houver)

Mensagem:""",
        }
    )

    response = invoke_llm(
        agent=agent,
        messages=[],
        current_agent_name=agent.name,
        current_agent_version=agent.version,
        feature_flags=[],
        header_args=header_args,
        request_id=header_args.request_id,
        skill_name="chat_simulation",
        skill_version="1.0.0",
        memory=memory,
        replace_map={},
    )

    return response.content.strip()


def generate_user_response(
    user_agent: UserSimulatorAgent,
    header_args: HeaderArgs,
    memory: Optional[AgentMemory] = None,
) -> str:
    agent = create_user_agent_llm(user_agent)

    user_prompt = """Baseando-se no contexto completo do caso, no histórico da conversa e na última mensagem do assistente, responda de forma natural como o usuário simulado.

CONVERSA RECENTE:
{{{{/memory/LAAS_MESSAGES?last_n_messages=6&include_timestamps=false}}}}

INSTRUÇÕES:
- Responda como o usuário simulado, mantendo total consistência com sua persona e objetivo
- Considere o estágio atual do caso e as informações já compartilhadas
- Mantenha naturalidade e autenticidade na resposta
- Se necessário, faça referência a informações pessoais relevantes já mencionadas
- Adapte seu tom e linguagem à sua persona (idade, escolaridade, situação)

Sua resposta:"""

    # Add user prompt to complete_prompt
    agent.complete_prompt.append(
        {
            "role": "user",
            "content": user_prompt,
        }
    )

    response = invoke_llm(
        agent=agent,
        messages=[],
        current_agent_name=agent.name,
        current_agent_version=agent.version,
        feature_flags=[],
        header_args=header_args,
        request_id=header_args.request_id,
        skill_name="chat_simulation",
        skill_version="1.0.0",
        memory=memory,
        replace_map={},
    )

    return response.content.strip()
