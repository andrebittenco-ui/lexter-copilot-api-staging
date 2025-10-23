"""
Lógica principal do serviço de geração de áudio Chirp3.
"""
import json
from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.memory.pieces.current_date import CurrentDateMemoryPiece
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.services.chirp3.agents import audio_generation_agent
from lexter_copilot.services.chirp3.tools import generate_audio_tool
from lexter_copilot.services.llm_invoke import invoke_llm


def generate_audio_from_text(
    input_text: str,
    partner_id: Optional[str] = None,
    claim_id: Optional[str] = None,
    header_args: Optional[HeaderArgs] = None,
) -> Optional[bytes]:
    """
    Gera áudio a partir de texto usando o agente Chirp3.

    Esta função usa um agente LLM especializado para primeiro otimizar o texto
    para síntese de voz (tornando-o mais conversacional e expressivo) e depois
    gerar o arquivo de áudio correspondente.

    Args:
        input_text: Texto original para converter em áudio
        partner_id: ID do parceiro (opcional)
        claim_id: ID do claim (opcional)
        header_args: Header arguments for tracing and metadata (optional)

    Returns:
        Bytes do arquivo de áudio gerado, None em caso de erro
    """
    try:
        logger.info(f"Starting audio generation for text: {input_text[:100]}...")

        # Create default header_args if not provided
        if header_args is None:
            header_args = HeaderArgs.model_validate(
                {
                    "x-claim-id": claim_id,
                    "x-partner-id": partner_id,
                    "x-lexter-origin": "chirp3-audio-generation",
                    "x-source": "chirp3-service",
                }
            )

        # 1. Inicializar memory pieces
        memory = _initialize_memory(partner_id, claim_id)

        # 2. Executar agente para otimizar texto e gerar áudio
        audio_result = _execute_audio_generation_agent(input_text, memory, header_args)

        return audio_result

    except Exception as e:
        logger.error(f"Error in audio generation: {str(e)}")
        return None


def _initialize_memory(partner_id: Optional[str], claim_id: Optional[str]) -> AgentMemory:
    """
    Inicializa as memory pieces necessárias para geração de áudio.

    Args:
        partner_id: ID do parceiro (opcional)
        claim_id: ID do claim (opcional)

    Returns:
        AgentMemory com memory pieces básicas carregadas
    """
    logger.info("Initializing memory pieces for audio generation")

    try:
        # Criar memory pieces básicas
        current_date_mem = CurrentDateMemoryPiece(partner_id=partner_id or "default", claim_id=claim_id or "default")

        # Criar memory principal
        memory = AgentMemory(
            pieces={
                MemoryKey.CURRENT_DATE: current_date_mem,
            }
        )

        logger.info("Memory pieces initialized successfully for audio generation")
        return memory

    except Exception as e:
        logger.error(f"Error initializing memory pieces for audio generation: {str(e)}")
        raise


def _execute_audio_generation_agent(
    input_text: str,
    memory: AgentMemory,
    header_args: HeaderArgs,
) -> Optional[bytes]:
    """
    Executa o agente de geração de áudio usando o LLM.

    Args:
        input_text: Texto original para converter
        memory: Memory do agente
        header_args: Header arguments for tracing and metadata

    Returns:
        Bytes do arquivo de áudio gerado, None caso contrário
    """
    try:
        logger.debug("Invoking audio generation agent")

        # Invocar o agente
        response = invoke_llm(
            agent=audio_generation_agent,
            messages=[],
            current_agent_name=audio_generation_agent.name,
            current_agent_version=audio_generation_agent.version,
            feature_flags=[],
            replace_map={"input_text": input_text},
            header_args=header_args,
            request_id=header_args.request_id,
            skill_name="laas_whatsapp_chat",
            skill_version="1.0.0",
            memory=memory,
        )

        # Processar tool calls se existirem
        tool_calls = response.additional_kwargs.get("tool_calls")
        if not tool_calls:
            logger.warning("No tool calls found in audio generation agent response")
            return None

        logger.info(f"Found {len(tool_calls)} tool calls in response")

        # Process tool calls para geração de áudio
        audio_result = _process_audio_tool_calls(tool_calls, header_args)

        if audio_result:
            logger.info("Audio generation completed successfully")
            return audio_result

        return None

    except Exception as e:
        logger.error(f"Error executing audio generation agent: {str(e)}")
        return None


def _process_audio_tool_calls(tool_calls: list, header_args: HeaderArgs) -> Optional[bytes]:
    """
    Processa as chamadas de tools para geração de áudio.

    Args:
        tool_calls: Lista de tool calls do LLM
        header_args: Header arguments

    Returns:
        Bytes do arquivo de áudio gerado, None em caso de erro
    """
    for tool_call in tool_calls:
        function_call = tool_call["function"]
        function_name = function_call["name"]

        try:
            # Parse arguments
            llm_args = json.loads(function_call["arguments"])
            llm_args.update(header_args.model_dump())

            # Execute the audio generation tool
            if function_name == generate_audio_tool.name:
                result = generate_audio_tool.invoke(llm_args)
                if result and result.success and result.audio_bytes:
                    logger.info("Audio generation tool executed successfully")
                    return result.audio_bytes
                else:
                    logger.error(f"Audio generation tool failed: {result.error_details if result else 'No result'}")

            else:
                logger.warning(f"Unknown tool call: {function_name}")

        except Exception as e:
            logger.error(f"Error executing tool call {function_name}: {str(e)}")
            continue

    return None


if __name__ == "__main__":
    # Exemplo de uso direto
    input_text = "Edneia, com todas essas informações, já gerei o contrato de prestação de serviços. Ele foi enviado para o seu WhatsApp. Esse contrato serve para garantir seus direitos e deixar tudo bem explicado entre você e o escritório. Recomendo que leia com atenção para entender todas as condições. Se surgir qualquer dúvida, pode me perguntar antes de assinar, tá bom? Estou aqui para te ajudar. Agora, vou te explicar como assinar digitalmente. Você vai receber uma mensagem da Authentic LTDA no WhatsApp, que é nossa parceira para assinaturas digitais seguras. Siga este passo a passo. 1. Abra a conversa da Authentic LTDA. 2. Clique em Assinar documento. 3. Preencha seu nome, CPF e data de nascimento. 4. Clique em Continuar e depois em Avançar. 5. Confira os dados e finalize clicando em Assinar. Assim que assinar, me avise por aqui, por favor. Se precisar de ajuda durante o processo, é só chamar."
    partner_id = "test_partner"
    claim_id = "test_claim"
    header_args = None

    # Gerar áudio do texto
    result = generate_audio_from_text(
        input_text=input_text,
        partner_id=partner_id,
        claim_id=claim_id,
        header_args=header_args,
    )

    if result:
        print("Audio generation completed successfully")
    else:
        print("Audio generation failed")
