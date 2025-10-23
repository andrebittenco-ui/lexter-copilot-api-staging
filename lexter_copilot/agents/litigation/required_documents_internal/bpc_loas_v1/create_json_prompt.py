from lexter_copilot.core.settings import LITIGATION_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = "gpt-4o"


SUGGESTER = {
    "name": "suggester",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=300,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Como advogado especialista em litígios, você está se preparando para um caso importante.
                    Seu desafio é o seguinte:
                    Você irá receber um caso e todos os documentos necessários para protocolar aquele caso.
                    Você deve identificar e listar todos os documentos obrigatórios para o caso em específico dentre da lista de documentos.
                    Esta lista deve cobrir todos os requisitos legais padrão para que o caso possa ser aceito para protocolação administrativa ou para o tribunal.
                    Não liste os "se aplicáveis" ou "se houver".
                    Apresente em bulletpoints.
                    Lembre-se, seu objetivo é garantir que a lista esteja precisa, para maximizar as chances de sucesso do seu caso.
                    Elabore as listas considerando as informações fornecidas.
                    A lista tem que ser exaustiva.
                    Seja especifico em relação aos Laudos, relatórios e atestados dado o que foi informado pelo cliente.
                    Não liste provas.
                    Não liste a procuração.
                    Não liste Termo de representação legal.
                    Não peça declaração do autor com relatos.
                    Retorne somente a Lista, não faça preambulo.

                    LISTA DE DOCUMENTOS:

                    - RG;
                    - CPF;
                    - Comprovante de residência atualizado (ex. conta de luz, água, telefone, etc com emissão de até 90 dias). IMPORTANTE: Orientar o cliente a enviar preferencialmente comprovantes de menor valor disponível para não prejudicar a análise socioeconômica do BPC-Loas;
                    - Caso o cliente tenha informado que tem problemas de saúde, laudos médicos do problema informado;
                    - Cadastro Único (CadÚnico), caso não tenha mais para frente podemos auxiliar como se cadastrar;
                    - Cópia da Certidão de Nascimento (para solteiros) ou Certidão de Casamento (para casados);
                    - Caso o cliente tenha informado que tem gastos com remédio, pedir os comprovantes de despesas com o mesmo;
                    """,
        },
        {
            "role": "user",
            "content": """
                    Esse é o caso:\n\n"{{case_breakdown}}"
                    """,
        },
    ],
}


final_json = {
    "SUGGESTER": SUGGESTER,
}

save_json(final_json, LITIGATION_DIR / "required_documents_internal/bpc_loas_v1/prompts.json", indent=2)
