from typing import Any, Dict, Optional

from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.callbacks.base import BaseCallbackHandler
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.utilities.tavily_search import TavilySearchAPIWrapper
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from lexter_copilot import schemas
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lite_llm import create_chat_openai
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.schemas.base import HeaderArgs

model_gpt4 = llm_enums.InputModel.GPT_4o

SYS_PROMPT = """Você é um advogado atuando no Brasil e estará lidando com um caso fornecido pelo usuário.
                Sempre utilize a internet para buscar informações que possam ajudar a responder a dúvida do usuário.
                Sempre retorne a fonte de onde obteve a informação em formato hyperlink.
                Considere que a dúvida é referente ao seu cliente.
                Sua tarefa será responder de forma estruturada a dúvida do usuário, respeitando os critério abaixo:
                Precisão: Seja o mais preciso possível em sua resposta para garantir o atendimento a dúvida e a relevância.
                Objetividade: Mantenha-se objetivo, evite opiniões ou suposições."""


class ToolCallbackHandler(BaseCallbackHandler):
    def __init__(self, logger, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.logger = logger

    def on_tool_start(self, serialized: Dict[str, Any], tool_input, **kwargs: Any) -> Any:
        """Run when tool starts running."""
        logger.info(f"Tool: {serialized['name']}\n Input: {tool_input}")

    def on_chain_error(self, error: Exception, **kwargs: Any) -> Any:
        """Run when chain errors."""
        logger.info(f"Error: {error}, {kwargs}")


class OnlineSearch:
    def __init__(self, SYS_PROMPT: Optional[str] = SYS_PROMPT) -> None:
        self.sys_prompt = SYS_PROMPT

    def process_search(
        self,
        replace_map: Dict[str, str],
        base_agent: BaseAgent,
        header_args: Optional[HeaderArgs] = None,
        verbose: bool = True,
    ) -> schemas.GroundingOutput:
        # Create Agent
        tool_handler = ToolCallbackHandler(logger)
        config = {"callbacks": [tool_handler]}
        agent_executor = self.create_agent(base_agent=base_agent, verbose=verbose, header_args=header_args)

        # Process text
        print(replace_map)
        res = agent_executor.invoke(replace_map, config=config)

        # Return answer
        output = schemas.GroundingOutput(output_text=res["output"])

        return output

    def create_agent(
        self,
        base_agent: BaseAgent,
        verbose: bool = True,
        header_args: Optional[HeaderArgs] = None,
    ) -> AgentExecutor:
        metadata_dict = {"tags": cfg.langfuse.tags.copy()}
        metadata_dict["tags"] += [
            base_agent.__name__ + "-" + base_agent.__version__,
            f"agent:{base_agent.__name__}",
            f"version:{base_agent.__version__}",
        ]
        metadata_dict["generation_name"] = "online_search"  # TODO see if this could be maintained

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
        llm = create_chat_openai(model=model_gpt4, max_tokens=4096, temperature=0, extra_body=extra_body)
        tavily = TavilySearchAPIWrapper(tavily_api_key=cfg.secrets.TAVILY_API_SECRET_KEY.get_secret_value())
        tools = [TavilySearchResults(api_wrapper=tavily)]

        prompt = self.create_prompt()
        agent = create_openai_functions_agent(llm, tools, prompt)
        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=verbose, handle_parsing_errors=True)
        return agent_executor

    def create_prompt(
        self,
    ) -> ChatPromptTemplate:
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.sys_prompt),
                ("user", "Minha dúvida é {question} e a Area é {area}"),
                MessagesPlaceholder("agent_scratchpad"),
            ]
        )
        return prompt


if __name__ == "__main__":
    # Test
    from lexter_copilot.agents.chat.legal_questions.v2 import Agent as LegalQuestionsAgent
    from tests import samples as smp

    online_search = OnlineSearch()
    replace_map = smp.LEGAL_QUESTION_INPUT_DICT

    replace_map = {
        "question": "Andressa e Vandreia são servidoras públicas. Andressa é servidora pública estatutária do Estado de São Paulo, ocupando o cargo de Diretor I, e regida pela Lei nº 10.261/1968 (Estatuto dos Funcionários Públicos Civis do Estado de São Paulo). Vandreia, por sua vez, ocupa o cargo de Escriturária na prefeitura de Pariquera-Açu, regida pela Lei Complementar Municipal nº 001/1997.\n\nA questão a ser analisada é:\n\nAs servidoras Andressa e Vandreia podem, legalmente, ser sócias administradoras de uma empresa privada, de acordo com as legislações que regem seus respectivos cargos?\nCaso a legislação impeça Andressa e Vandreia de exercerem essa função, seria mais adequado colocar as filhas delas (Bianca, filha de Andressa, e uma das filhas de Vandreia) como sócias administradoras da empresa, a fim de atender às exigências legais?\nConsiderar os dispositivos legais pertinentes nas referidas leis que tratam de impedimentos e acumulações de cargos, bem como possíveis exceções que permitam ou não o exercício dessa função pelas servidoras públicas.",
        "area": "civel",
    }

    self = online_search
    base_agent = LegalQuestionsAgent()
    header_args = smp.HEADER_ARGS
    output = online_search.process_search(replace_map, base_agent, header_args=header_args)
    print(output.output_text)
