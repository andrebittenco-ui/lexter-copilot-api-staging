import json

from lexter_copilot.agents import base
from lexter_copilot.agents.litigation.required_documents.schemas import AgentInput, AgentOutput
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.online_search import OnlineSearch
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="litigation/required_documents/v2")

        self.online_search = OnlineSearch()

        self.FAIL_MSG = (
            "Infelizmente não conseguimos concluir o processamento. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."
        )

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        suggester_cfg = self.agent_prompts["SUGGESTER"]
        question_maker_cfg = self.agent_prompts["QUESTION_MAKER"]

        payload = AgentInput.model_validate(input_.payload)
        case_breakdown = payload.case_breakdown

        replace_map = {
            "{{case_breakdown}}": case_breakdown,
        }

        question_asker_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            question_maker_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        result = wait_multiple_execution(self.sfn_client, [question_asker_exec])
        questio_maker_string = result["question_maker"].replace("```json", "").replace("```", "")
        replace_map.update(json.loads(questio_maker_string))

        online_answer = self.online_search.process_search(replace_map, base_agent=self, header_args=input_.header_args, verbose=False)

        replace_map.update({"{{documents}}": online_answer.output_text})

        suggerter_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            suggester_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        result = wait_multiple_execution(self.sfn_client, [suggerter_exec])

        agent_output = AgentOutput.model_validate({"list_documents": result["suggester"]})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    payload = {
        "case_breakdown": "**Resumo Jurídico**\\n\\n**1. Título do caso**\\n- Benefício do INSS para problemas na coluna de [Nome do Cliente]\\n\\n**2. Identificação das Partes**\\n- Cliente: [Nome do Cliente]\\n- Empresa: [Nome da Empresa]\\n- INSS\\n\\n**3. Área Jurídica**\\n- Direito Previdenciário\\n\\n**4. Fatos**\\n- O cliente trabalha como auxiliar de produção com carteira assinada e está sofrendo com dores na coluna há dez meses, desde que começou a trabalhar na empresa.\\n- Já comunicou à empresa sobre o problema e apresentou atestados médicos, mas em algumas ocasiões trabalhou mesmo com dores por falta de substituto.\\n- Está tomando remédios, mas sem melhora significativa.\\n- Vai realizar um exame no dia 11 para verificar a possibilidade de hérnia de disco e avaliar a necessidade de afastamento pelo INSS.\\n- Ainda não possui todos os documentos necessários para dar entrada no pedido de benefício no INSS e precisa de ajuda para obtê-los, incluindo a segunda via dos atestados médicos.\\n\\n**5. Documentação e provas**\\n- Laudos médicos e exames (a serem realizados)\\n- Atestados médicos (necessário solicitar segunda via)\\n- Documento de identificação com foto\\n- CPF\\n- Carteira de Trabalho e Previdência Social (CTPS)\\n- Comprovante de residência\\n\\n**6. Questões Jurídicas**\\n- Direito ao benefício por incapacidade temporária ou permanente pelo INSS\\n- Necessidade de comprovação da incapacidade para o trabalho\\n- Procedimentos para obtenção de documentos médicos e administrativos\\n\\n**7. Recomendações**\\n- Solicitar a segunda via dos atestados médicos diretamente com o médico ou a clínica onde foi atendido\\n- Realizar o exame no dia 11 e obter o laudo médico detalhado\\n- Agendar uma perícia médica no INSS após a obtenção do laudo\\n- Reunir todos os documentos necessários para dar entrada no pedido de benefício no INSS\\n- Manter todos os laudos e exames futuros para comprovação da incapacidade\\n- Verificar com a empresa se há algum programa de reabilitação ou suporte para funcionários com problemas de saúde\\n\\n**8. Conclusão**\\nO caso apresenta desafios relacionados à comprovação da incapacidade para o trabalho e à obtenção dos documentos necessários para dar entrada no pedido de benefício no INSS. A realização do exame no dia 11 será crucial para determinar a gravidade do problema de saúde e a necessidade de afastamento. É importante que o cliente reúna todos os documentos médicos e administrativos necessários e agende a perícia médica no INSS o quanto antes. A comunicação com a empresa e a busca por programas de reabilitação também podem ser úteis. O acompanhamento contínuo do tratamento médico e a manutenção de todos os laudos e exames futuros serão fundamentais para o sucesso do pedido de benefício.",
    }

    agent_input = AgentInput.model_validate(payload)
    header_args = smp.HEADER_ARGS
    input_ = ProcessSkillInput(
        skill_id="required_documents",
        payload=agent_input.model_dump(),
        header_args=header_args,
    )

    output = agent.skill_predict(input_)
    output.model_dump()
