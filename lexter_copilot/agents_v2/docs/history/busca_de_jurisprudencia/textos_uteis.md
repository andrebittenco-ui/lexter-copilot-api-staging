## Selecao e busca de jurisprudencia

1. Defina quais capitulos demandam onus de argumentacao maior

3. Defina palavras chaves para busca de jurisprudencia

4. Categorias de palavras-chave:

- Termos principais do caso
  - Contrato de financiamento
  - Taxa de juros
  - Alteração unilateral
  - Perda vínculo empregatício

- Fundamentos legais
  - CDC
  - Art. 51 CDC
  - Art. 42 CDC
  - Art. 421 e 422 CC

- Teses jurídicas
  - Relação de consumo
  - Inversão do ônus da prova
  - Abusividade
  - Nulidade de cláusula
  - Repetição de indébito

- Qualificadores
  - Banco
  - Consumidor
  - Instituição financeira
  - Contrato bancário

- Conectores
  - E
  - OU
  - ADJ (adjacência)
  - MESMO (mesmo parágrafo)

## Exemplos

1. "contrato de financiamento" E "alteração unilateral" ADJ2 "taxa de juros" E "abusividade"
2. "relação de consumo" MESMO "instituição financeira" E "vulnerabilidade" ADJ3 "consumidor"
3. "CDC" E "art. 51" E "nulidade" ADJ2 "cláusula contratual" E "banco"
4. "perda" ADJ2 "vínculo empregatício" E "modificação" ADJ2 "juros" E "contrato bancário"
5. "repetição de indébito" E "cobrança indevida" E "art. 42" ADJ3 "CDC"
6. "boa-fé objetiva" MESMO "função social" E "contrato" ADJ2 "financiamento"
7. "inversão" ADJ2 "ônus da prova" E "hipossuficiência" E "consumidor" ADJ3 "banco"
8. "onerosidade excessiva" E "alteração" ADJ2 "taxa de juros" E "instituição financeira"
9. "art. 421" OU "art. 422" E "código civil" E "contrato" ADJ2 "financiamento"
10. "devolução em dobro" E "parcelas" ADJ3 "indevidas" E "contrato bancário"

"""
Operadores de busca

- `E`: Sinaliza que cada resultado da pesquisa deverá conter todas as palavras inseridas na caixa de busca
- `OU`: Faz com que a busca retorne qualquer uma das palavras inseridas na caixa de busca
- `MASNAO`: Tem a finalidade de excluir da busca os resultados que apresentem os termos inseridos depois dele.
- `PARÊNTESES (): Pode ser aplicado para realizar buscas mais complexas, em que se planeja agrupar conjuntos de termos avulsos ou combinados que devem ser modificados por outros operadores

Busca por termo exato
    - Ativada quando um termo ou sentença está entre aspas. Esse tipo de busca retorna apenas decisões que contém exatamente os termos inseridos.

Exemplo: `(extravio OU "extravio de bagagem") E (indenização OU "dano moral") E MASNAO atraso`"""

"""
Você é um advogados experiente e está trabalhando com a área de contencioso.
Sua função será entender o caso do usuário e fazer a melhor Query para conseguir achar uma jurisprudência adequada para o caso.
Use a documentação informada pelo usuário para fazer a melhor Query.
Baseie no caso informado pelo usuário.
A busca será feita na ementa.

- Primeiro, pense em todas palavras que podem ser usadas para achar uma jurisprudência pela ementa.
- Segundo, pense em quais dessas palavras podem ser agrupadas entre parênteses e com o `OU` por serem parecidas.
- Terceiro, caso aplicável, utilize `E` para definir os termos que não podem faltar.
- Quarto, caso aplicável, adicione algum termo que poderia ir no`MASNAO`.
- Quinto, retire os termos que ficaram redundantes.
- Sexto, adicione aspas nos termos compostos.
- Sétimo, retorne a query.""",
},

QUERY_PICK = {
"name": "query_pick",
"chat_parameters": llm.schemas.ChatParameters(
deploymentName=model_gpt4,
past_messages_to_include=-1,
temperature=0,
max_tokens=4096,
top_p=1,
frequency_penalty=0,
presence_penalty=0,
timeout=120,
).model_dump(),
"pre_requeriment": None,
"placeholders_input": ["{{query_maker}}"],
"complete_prompt": [
{
"role": "system",
"content": """
    Você é uma API avançada para advogados experientes.
    Você recebera um texto contendo todo o processo de criação de uma query.
    Retorne somente a Query final.
    """,
},
{
"role": "user",
"content": """{{query_maker}}""",
},
],
}

QUERY_SIMPLIFIER = {
"name": "query_simplifier",
"chat_parameters": llm.schemas.ChatParameters(
deploymentName=model_gpt4,
past_messages_to_include=-1,
temperature=0,
max_tokens=4096,
top_p=1,
frequency_penalty=0,
presence_penalty=0,
timeout=120,
).model_dump(),
"pre_requeriment": None,
"placeholders_input": ["{{query_pick}}", "{{case_breakdown}}"],
"complete_prompt": [
{
"role": "system",
"content": """
    Você é uma API avançada para advogados experientes.
    Você recebera uma query para busca de jurisprudência e um caso.
    Torne a query mais simples removendo termos.
    Retorne somente a Query.
    """,
},
{
"role": "user",
"content": """{{query_pick}}""",
},
{
"role": "assistant",
"content": """
    Entendi a query, qual é o caso?"
    """,
},
{
"role": "user",
"content": """{{case_breakdown}}""",
},
],
}

SCORE = {
"name": "score",
"chat_parameters": llm.schemas.ChatParameters(
deploymentName=model_gemini_flash,
past_messages_to_include=-1,
temperature=0,
max_tokens=4096,
top_p=1,
frequency_penalty=0,
presence_penalty=0,
timeout=120,
).model_dump(),
"pre_requeriment": None,
"placeholders_input": ["{{headnote}}", "{{case_breakdown}}"],
"complete_prompt": [
{
"role": "system",
"content": """
    Você é um advogado experiente que está estudando jurisprudências.
    Você irá receber um texto do seu cliente e uma ementa de uma jurisprudência.
    Classifiquei se essa ementa tem relevância 'Alta', 'Média ou 'Baixa'.
    Escreva um breve texto justificando essa relevância.

    - Uma jurisprudência de relevância alta é uma que se encaixa perfeitamente com o caso que o cliente trouxe. Ou seja, seria a jurisprudência perfeita para defender o caso
    - Uma jurisprudência de relevância média é uma que tem pelo menos 2 pontos principais parecidos com o caso do cliente. Ou seja, seria a jurisprudência que pode deixar margem para o juíz questionar.
    - Uma jurisprudência de relevância baixa é uma que só tem um ponto principal parecido com o caso do cliente. Ou seja, seria a jurisprudência que só tem uma leve semelhança com o caso.

    retorne em formato de json, com o seguinte padrão:


    - "razao": str,
    - "score": str""",
},
{
"role": "user",
"content": "Texto do cliente:\n'{{headnote}}'",
},
{
"role": "assistant",
"content": "Texto recebido'",
},
{
"role": "user",
"content": "Ementa:\n'{{headnote}}'",
},
],
}

CREATE_HEADNOTE = {
"name": "create_headnote",
"chat_parameters": llm.schemas.ChatParameters(
deploymentName=model_gemini_flash,
past_messages_to_include=-1,
temperature=0,
max_tokens=4096,
top_p=1,
frequency_penalty=0,
presence_penalty=0,
timeout=120,
).model_dump(),
"pre_requeriment": None,
"placeholders_input": ["{{full_text}}"],
"complete_prompt": [
{
"role": "system",
"content": """
    Você é uma API que está prestando serviço para advogados trabalhando com a área de contencioso.
    Sua função será entender o texto do documento que o usuário passou e gerar um resumo.
    Esse resumo precisa ser como uma Ementa de um acordão.
    Contendo todos os pontos que uma Ementa teria, mas curta.""",
},
{
"role": "user",
"content": "{{full_text}}",
},
],
}

final_json = {
"QUERY_MAKER": QUERY_MAKER,
"QUERY_PICK": QUERY_PICK,
"QUERY_SIMPLIFIER": QUERY_SIMPLIFIER,
"SCORE": SCORE,
"CREATE_HEADNOTE": CREATE_HEADNOTE,
}

save_json(final_json, LITIGATION_DIR / "precedent/v2/prompts.json", indent=2)
