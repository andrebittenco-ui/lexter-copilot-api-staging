from typing import Dict, List

from lexter_copilot import schemas
from lexter_copilot.agents import base, utils
from lexter_copilot.agents.litigation.evidence_and_required_documents import styles
from lexter_copilot.logic.check_files import get_content_from_user_input
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="litigation/evidence_and_required_documents/v1")

        self.STYLES_MAP = styles.STYLES_MAP_7

        self.FAIL_MSG = (
            "Infelizmente não conseguimos concluir o processamento. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."
        )

    def predict(
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateEvidenceAndRequiredDocumentAction,
    ) -> schemas.OutputBody:
        strategy_cfg = self.agent_prompts["STRATEGY"]
        suggester_cfg = self.agent_prompts["SUGGESTER"]

        client = action.client
        area = utils.if_other_get_content(action.area)
        legal_piece_micro_type = utils.if_other_get_content(action.legal_piece_micro_type)

        if action.reference_piece is None:  # Juridico desenho essa skill para nas peças inicais usar o caso e nas de resposta usar as peças.
            case_breakdown = get_content_from_user_input(self.s3_client, action.case_breakdown, input_)
        else:
            case_breakdown = get_content_from_user_input(self.s3_client, action.reference_piece, input_)

        replace_map = {
            "{{client}}": client,
            "{{case_breakdown}}": case_breakdown,
            "{{area}}": area,
            "{{legal_piece_micro_type}}": legal_piece_micro_type,
        }

        strategy_cfg = prepare_and_execute_single_prompt(
            self.sfn_client,
            strategy_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        result_strategy = wait_multiple_execution(self.sfn_client, [strategy_cfg])

        replace_map.update({"{{strategy}}": result_strategy["strategy"]})

        suggester_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            suggester_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        result = wait_multiple_execution(self.sfn_client, [suggester_exec])

        lines = get_lines_from_resps(result)

        action = schemas.DownloadAssistantAnswerActionBase(lines=lines, stylesMap=self.STYLES_MAP)  # Falta só designer me responder isso aqui
        resp_msg = schemas.Message(text="Sua ação foi concluída.", actions=[action])
        output = schemas.OutputBody(success=True, messages=[resp_msg])

        return output


def get_lines_from_resps(results: Dict) -> List[schemas.LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """
    lines = utils.format_markdown(results["suggester"])

    return lines


if __name__ == "__main__":
    from lexter_copilot import enums
    from tests import samples as smp

    agent = Agent()
    self = agent

    client = "MARIO DIAS DE SOUZA CONFECÇÕES"
    area = "DIREITO DO TRABALHO"
    legal_piece_micro_type = "CONTESTAÇÂO TRABALHISTA"

    case_text = """Do Período Sem Registro A Reclamante alega ter sido admitida pela Reclamada em 24/08/2018, exercendo a função de ajudante geral, com salário mensal de R$ 900,00, pago em dinheiro e sem contrarrecibo, e que a Reclamada apenas registrou a CTPS da Reclamante em 21/01/2019. No entanto, a Reclamada esclarece que a relação de trabalho durante o período mencionado não se configurou como vínculo empregatício nos termos da CLT, uma vez que não estavam presentes os requisitos caracterizadores de uma relação de emprego, tais como subordinação, onerosidade, pessoalidade e habitualidade. A Reclamada sustenta que qualquer atividade realizada pela Reclamante nesse período foi de natureza autônoma e eventual, não havendo, portanto, obrigatoriedade de registro em carteira.   II. Das Diferenças Salariais A Reclamante alega ter sido contratada para receber salário inferior ao piso salarial previsto em norma coletiva. A Reclamada, por sua vez, afirma que todos os pagamentos efetuados à Reclamante respeitaram as disposições legais e convencionais aplicáveis à época, inclusive o piso salarial da categoria, e que quaisquer diferenças salariais não procedem, pois a remuneração acordada e efetivamente paga estava em conformidade com a legislação e os acordos coletivos vigentes.  III. Das Horas Extras e Reflexos A Reclamante alega ter realizado horas extras não compensadas nem pagas pela Reclamada. A Reclamada, contudo, afirma que a jornada de trabalho da Reclamante era devidamente cumprida conforme os horários estabelecidos e registrados, respeitando-se os limites legais. A Reclamada também esclarece que eventuais horas extras realizadas foram devidamente compensadas ou pagas, conforme acordos de compensação de jornada regularmente firmados e praticados, em estrita observância à legislação trabalhista.   IV. Da Supressão dos Intervalos Interjornada e Intersemanal A Reclamante alega não ter usufruído dos intervalos interjornada e intersemanal. A Reclamada, por sua vez, assegura que sempre respeitou os intervalos legais entre as jornadas de trabalho da Reclamante, garantindo o descanso necessário conforme preconiza a legislação trabalhista, e que não houve supressão de tais intervalos.   V. Da Indenização por Danos Morais A Reclamante alega ter sofrido danos morais em razão da ausência de registro em CTPS e por ter sido supostamente obrigada a se esconder durante fiscalizações do Ministério do Trabalho e Emprego. A Reclamada refuta tais alegações, afirmando que sempre agiu dentro dos limites legais e éticos em suas relações de trabalho, e que não há qualquer ato praticado pela Reclamada que tenha causado dano moral à Reclamante.   VI. Do Vale Compras A Reclamante alega não ter recebido o benefício vale compras previsto em convenção coletiva. A Reclamada esclarece que todos os benefícios e direitos convencionais foram devidamente concedidos à Reclamante, incluindo o vale compras, e que a Reclamada possui os comprovantes que atestam a entrega de tais benefícios.   VII. Dos Descontos Indevidos a Título de Contribuição Associativa A Reclamante alega que houve descontos indevidos em seu salário a título de contribuição associativa. A Reclamada esclarece que todos os descontos realizados foram devidamente autorizados pela Reclamante, em estrita observância ao disposto nos artigos 579 e 582 da CLT, e que tais descontos correspondem a contribuições legalmente previstas e acordadas.   VIII. Da Multa por Descumprimento das Cláusulas Convencionais A Reclamante requer o pagamento de multa por suposto descumprimento de cláusulas convencionais. A Reclamada reitera que cumpriu integralmente as disposições convencionais aplicáveis e que não há qualquer descumprimento que justifique a aplicação de multa.   IX. Dos Recolhimentos Fiscais e Previdenciários A Reclamante requer que os recolhimentos fiscais e previdenciários sejam atribuídos à Reclamada. A Reclamada afirma que todos os recolhimentos devidos foram realizados de forma regular e tempestiva, estando em dia com suas obrigações fiscais e previdenciárias relativas ao contrato de trabalho da Reclamante.   X. Dos Juros e Correção Monetária A Reclamante requer a aplicação de juros e correção monetária. A Reclamada, por sua vez, sustenta que qualquer valor eventualmente devido será corrigido conforme os índices legais e jurisprudenciais aplicáveis, respeitando-se os princípios da legalidade e da justiça.   XI. Da Hipoteca Judiciária A Reclamante requer a hipoteca judiciária dos bens da Reclamada. A Reclamada entende que tal medida é desnecessária e desproporcional, considerando que a Reclamada possui patrimônio suficiente para responder por suas obrigações e que não há risco de insolvência ou de frustração de eventual execução.   XII. Dos Honorários Advocatícios Sucumbenciais A Reclamante postula honorários advocatícios sucumbenciais. A Reclamada, contudo, entende que, na hipótese de improcedência total ou parcial da demanda, não há que se falar em condenação ao pagamento de honorários advocatícios sucumbenciais, especialmente considerando a possibilidade de a Reclamante ser beneficiária da justiça gratuita.   XIII. Da Expedição de Ofícios A Reclamante requer a expedição de ofícios a diversos órgãos. A Reclamada considera tal pedido desnecessário, uma vez que não há irregularidades a serem reportadas e que a Reclamada sempre agiu em conformidade com a legislação trabalhista e previdenciária."""
    case_breakdown = schemas.UserInput(source=enums.SourceType.TEXT, text=case_text)
    # Reference Piece

    action = schemas.CreateEvidenceAndRequiredDocumentAction(
        case_breakdown=case_breakdown,
        area=area,
        legal_piece_micro_type=legal_piece_micro_type,
        client=client,
    )

    last_msg = schemas.Message(actions=[action], text="")
    input_ = schemas.PostChatMessageBody(messages=[last_msg], content="", header_args=smp.HEADER_ARGS)

    output = agent.predict(input_, action)

    for i in output.messages[0].actions[0].lines:
        print(i)
