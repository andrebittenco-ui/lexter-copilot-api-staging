### Parametros:

- owner: (Obrigatório) Email do usuário solicitante.
- query: (Obrigatório) Termo da busca.
- search_on: (Opcional) Campos onde a busca será realizada. Ex: title, headnote, full_text
- disable_synonym_on: (Opcional) Campos onde os sinônimos serão desativados.
- limit: (Opcional) Quantidade de documentos retornados. Valor padrão: 10
- next_page_token: (Opcional) Token de paginação contínua.
- sort_by_field: (Opcional) Campo de ordenação. Ex: score, order_date, juit_id
- sort_by_direction: (Opcional) Direção da ordenação. Valores: asc, desc
- order_date: (Opcional) Data consolidada no formato YYYYMMDD. Campo que irá conter alguma data dentre as outras existentes, ainda não está na base inteira.
- judgment_date: (Opcional) Data de julgamento no formato YYYYMMDD.
- publication_date: (Opcional) Data de publicação no formato YYYYMMDD.
- release_date: (Opcional) Data de disponibilização no formato YYYYMMDD.
- signature_date: (Opcional) Data de assinatura no formato YYYYMMDD.
- court_code: (Opcional) Código do tribunal.
- degree: (Opcional) Grau de julgamento. Ex: 1ª Instância, 2ª Instância, Tribunal Superior, Administrativo
- process_origin_state: (Opcional) Estado de origem do processo.
- district: (Opcional) Comarca de origem do recurso.
- document_matter_list: (Opcional) Lista de assuntos do CNJ.
- process_class_name_list: (Opcional) Lista de classes da ação.
- judgment_body: (Opcional) Órgão julgador.
- trier: (Opcional) Julgador responsável.
- document_type: (Opcional) Tipo de documento. Ex: Acórdão, Decisão Monocrática, Sentença
- justice_type: (Opcional) Tipo de justiça. Ex: Juízo Comum, Juizado Especial

Formato de DATE:
YYYYMMDD
$gte -> Indica maior/igual a
$gt -> Indica maior que
$lte -> Indica menor/igual a
$lt -> Indica menor que

exemplo: '$gte20230726'
