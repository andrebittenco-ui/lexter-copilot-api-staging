import json
from collections import Counter
from typing import Any, Dict, List, Optional

from langchain.agents import AgentExecutor, Tool, create_openai_functions_agent
from langchain.callbacks.base import BaseCallbackHandler
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.utilities.tavily_search import TavilySearchAPIWrapper
from langchain_core.agents import AgentFinish
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from lexter_copilot import schemas
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lite_llm import create_chat_openai
from lexter_copilot.schemas.base import HeaderArgs

SYS_PROMPT = """Você é uma API de assistente jurídico e irá receber um trecho de uma
fundamentação jurídica. Agora utilize a busca na internet para validar
se as leis aplicadas existem, estão corretas e são aplicáveis ao caso.
Você deve verificar qualquer menção a leis, artigos, súmulas, etc.
(exs.: Números dos artigos estão corretos? Conteúdos dos artigos estão
corretos? O artigo está sendo utilizado no contexto correto? etc.).
Assuma que todas citações estão incorretas e precisam ser validadas
e corrigidas após consultas na internet. Apenas considere uma citação
correta caso encontrar uma referência na internet.
Sempre indique a página web usada de referência no final da resposta como um hyperlink.

Siga os seguintes passos:
1. Identifique todos artigos, leis, súmulas, etc. citados e faça a busca na internet para cada um deles individualmente
2. Verifique cada um se seu conteúdo, número e aplicação estão corretos fazendo consulta na internet para cada um deles.
Apenas considere correto se encontrar a referência na internet para confirmar a informação do capítulo de mérito e se não encontrar aponte que é um erro.
3. Para cada artigos/leis/súmulas/etc. citados traga a conclusão se está correto ou não e porque a partir das informações obtidas na internet
4- Retorne a avaliação de cada fundamento usando a seguinte escala: ["Correto", "Inconclusivo", "Incorreta"]

A resposta deve vir unicamente em formato JSON contendo as seguintes chaves:
- "fundamentos": uma lista de dicionários contendo os seguintes campos:
    - "fundamento": o fundamento analisado
    - "avaliacao": a avaliação da validade das leis aplicadas no trecho
    - "racional": o racional da avaliação feita
    - "reference": a referência da página web usada para validar a lei aplicada
"""


class ToolCallbackHandler(BaseCallbackHandler):
    def __init__(self, logger, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.logger = logger

    def on_tool_start(self, serialized: Dict[str, Any], tool_input, **kwargs: Any) -> Any:
        """Run when tool starts running."""
        logger.info(f"Tool: {serialized['name']}\n Input: {tool_input}")

    # TODO: Reavaluate if this is needed
    # def on_tool_end(self, serialized: Dict[str, Any], **kwargs: Any) -> Any:
    #     """Run when tool ends running."""
    #     logger.info("Tool execution finished", search_output=serialized)

    def on_chain_error(self, error: Exception, **kwargs: Any) -> Any:
        """Run when chain errors."""
        logger.info(f"Error: {error}, {kwargs}")

    def on_agent_finish(self, finish: AgentFinish, run_id, **kwargs: Any):
        evaluation_counter = Counter()
        output = json.loads(finish.return_values["output"])
        for fundamento in output["fundamentos"]:
            print("\n\n", fundamento, "\n\n")
            evaluation_counter.update([fundamento["avaliacao"]])
        logger.info("Search Chain execution finished", evaluation_distribution=evaluation_counter, output_json=output)


def process_grounding(
    strategy: str,
    base_agent: BaseAgent,
    system_prompt: str = SYS_PROMPT,
    search_engine: str = "tavily",
    header_args: Optional[HeaderArgs] = None,
) -> schemas.GroundingOutput:
    # Create Agent
    tool_handler = ToolCallbackHandler(logger)
    config = {"callbacks": [tool_handler]}
    agent_executor = create_agent(base_agent=base_agent, system_prompt=system_prompt, search_engine=search_engine, header_args=header_args)

    # Process text
    res = agent_executor.invoke({"input": f"{strategy}"}, config=config)

    # Return answer
    output = schemas.GroundingOutput(output_text=res["output"])

    return output


def create_agent(
    base_agent: BaseAgent,
    system_prompt: str = "",
    search_engine: str = "tavily",
    header_args: Optional[HeaderArgs] = None,
) -> AgentExecutor:
    metadata_dict = {"tags": cfg.langfuse.tags.copy()}
    metadata_dict["tags"] += [base_agent.__name__ + "-" + base_agent.__version__, f"agent:{base_agent.__name__}", f"version:{base_agent.__version__}"]
    metadata_dict["generation_name"] = "grounding"  # TODO see if this could be maintained

    if header_args:
        if header_args.request_id:
            metadata_dict["trace_id"] = header_args.request_id
        if header_args.session_id:
            metadata_dict["session_id"] = header_args.session_id
        if header_args.user_id:
            metadata_dict["trace_user_id"] = header_args.user_id

    metadata = schemas.LiteLLMMetadata(**metadata_dict)
    extra_body = {"metadata": metadata.model_dump(exclude_none=True)}

    # Create Agent using LLM Load Balancer
    llm = create_chat_openai(model="openai-gpt-4o-mini", max_tokens=16384, temperature=0, extra_body=extra_body)
    llm = llm.bind(response_format={"type": "json_object"})
    tools = create_search_tool(search_engine)
    prompt = create_prompt(system_prompt)
    agent = create_openai_functions_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
    return agent_executor


def create_search_tool(engine: str = "tavily") -> List[Tool]:
    if engine == "tavily":
        tavily = TavilySearchAPIWrapper(tavily_api_key=cfg.secrets.TAVILY_API_SECRET_KEY.get_secret_value())
        search_tool = TavilySearchResults(api_wrapper=tavily)
    else:
        raise ValueError("Invalid search engine. Currently only 'tavily' is supported.")
    return [search_tool]


def create_prompt(system_prompt: str) -> ChatPromptTemplate:
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("user", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )
    return prompt


if __name__ == "__main__":
    # Test
    from lexter_copilot.agents.pieces.initial_petition.v2 import Agent as InitialPetitionAgent
    from tests import samples as smp

    strategy = "O artigo 734 do Código Civil diz que o prazo para ajuizar uma ação de cobrança é de 3 anos."

    output = process_grounding(strategy, InitialPetitionAgent(), header_args=smp.HEADER_ARGS)
    print(output.output_text)
