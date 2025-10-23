# Sumario dos feedbacks

Os testes iniciais do modelo de geração de peças processuais demonstraram resultados promissores em termos de qualidade de escrita e articulação de ideias. No entanto, foram identificados alguns pontos críticos que precisam ser aprimorados para melhorar a qualidade e precisão das peças geradas.

Principais pontos a serem endereçados (por ordem de prioridade):

[X] Usou peça de referencia como anexo > erro (https://lexter-copilot-staging.lexter.ai/Sess%C3%A3o?session_id=1cc474e6-773a-4d6c-8bbd-37af5724d57d)
[X] Ajustar mencao a merito nos fatos
[X] Ajustar exemplo de fatos sem "nosso cliente.."
[X] Remover legal_piece_micro_type se necessario
[X] Remover mencoes de documentos que nao sao adicionados
    - https://lexter-copilot-staging.lexter.ai/Sess%C3%A3o?session_id=0741e51c-038b-4aaf-a6e4-68811e412d0e
    "(DOC. NF_123)."
    - Verificar se o ajuste de fluxo se tem ou nao instrucoes funciona.
[X] Melhorar estrategia dos fatos para seguir cronologia temporal
[X] Adaptar resumo da peca inicial para ser mais detalhado, principalmente com dados do processo
[X] Prompt engineering para reforcar pedidos em contraposição aos pedidos da peça que está sendo respondida
[X] Verificar porque a busca usando email do rodrigo.goncalves que mostra os resultados do Rodrigo Campos
[X] Falha ao definir termos padrao > Considerou Autor e Autora, sem Re
    - https://langfuse.lexter.ai/project/clzu71wu7000514enw16xxm16/traces/b422fc290d8d4c37b6d5320962986621?observation=time-19-04-23-588883_chatcmpl-7ea9f2b1-c4b4-4a57-8ed8-d9425a3d7cd1
[X] Aumentar completude da fundamentacao dos meritos e parear com pedidos (incluindo questoes como gratuidade de justica, inversao do onus da prova, etc...)
[X] Priorizacao de artigos mais relevantes para serem transcritos

A fazer depois
[] Uso incorreto de um dos documentos
    - Falha na sumarizacao: https://langfuse.lexter.ai/project/clzu71wu7000514enw16xxm16/traces/744dba91e06747dc9e397471e8448c42?observation=time-20-18-35-305318_chatcmpl-e0534b3c-b6b1-404c-90eb-d69d8590df77
[] Prompt engineering de sumarizacao para lidar melhor com documentos longos (ou que contenham multiplos documentos)
    - [] Feature flag para testar o summarize_long_document no lugar do summarize_documents
[] Definir trava de tamanho para documentos de evidencias
[] Etapa de identificar se multiplos documentos e sugerir segmentacao

1. Referenciamento incorreto de documentos
   - Erro na numeração dos documentos (ex: todos como "doc. 1")
   - Formato inadequado de citação (ex: "DOC. HAR_001")
   - Documentos não aparecem ao final da peça quando muito extensos

2. Excesso de citações legais
   - Muitas referências a artigos prejudicando a fluidez do texto
   - Necessidade de seleção mais criteriosa dos artigos citados

3. Problemas de contextualização
   - Inversão de polos em casos previdenciários
   - Inclusão inadequada de informações favoráveis à parte contrária
   - Fundamentação genérica ao citar provas específicas

4. Inconsistências no endereçamento
   - Não mantém o mesmo foro da petição inicial


Na integra
```
Boa tarde, pessoal!
Gostaria de dar uma visão geral sobre o primeiro dia de teste de provas em Resposta. Testei duas contestações de família, uma inserindo apenas a (1) petição inicial como peça de referência e outra inserindo a (2) petição + documentos referentes a petição.
Em ambas as peças, percebi que a qualidade da escrita está muito boa, com uma excelente articulação das ideias e uma forma de expressar essas ideias de maneira clara e coesa. Contudo, no que tange ao mérito, especialmente nas peças relacionadas ao Direito de Família, notei um excesso de menções a artigos legais, o que acabou prejudicando um pouco a fluidez do texto.
Por exemplo, o modelo faz referência aos artigos 3, 4, 6 e 98 do Estatuto da Criança e do Adolescente (ECA) para abordar a proteção integral da criança, mesmo depois de já ter mencionado o artigo 227 da Constituição Federal. Embora não haja erro técnico nisso, a inclusão de tantos artigos acaba parecendo excessiva, como se estivessem sendo "jogados" na argumentação, quando, na prática, um advogado costuma selecionar alguns artigos específicos para citações diretas e menciona outros apenas de forma mais breve.
Portanto, a sensação que ficou foi de que houve uma quantidade excessiva de artigos citados, o que, ao meu ver, poderia ser mais comedido para garantir uma argumentação mais fluida e objetiva.
Em relação a menção de documentos na primeira peça, os documentos foram devidamente referenciados, mas não houve menção explícita a cada um deles. Já na segunda peça, embora tenha havido menção aos documentos, a forma utilizada foi inadequada, pois todos foram mencionados simplesmente como "doc. 1", o que estava incorreto, porque o "doc. 1" se referia à procuração, e não a outros documentos, o que causou confusão.
Portanto, acredito que os pontos a serem aprimorados após a realização desses testes são: (i) a menção excessiva a artigos legais e (ii) a citação incorreta de documentos.
Pasta com as contestações. (edited)

Pessoal, seguem as conclusões dos testes de hoje. Hoje o meu foco foi testar casos de direito do consumidor e tive ótimos resultados, apenas certas questões necessitam de atenção.
A menção a documentação está incorreta, o modelo acaba errando quando faz referência ao número do doc. Exemplo: Certificações de Qualidade (DOC. HAR_001).
Na primeira peça criada (ID 124024c0-ac1f-454b-8cf8-14fb989236b2), inseri a petição inicial sem os documentos, enquanto na segunda peça (ID 9682d629361a453f885a1eaadac4805e) a petição inicial foi acompanhada dos documentos como input. Em ambas as situações, o resultado foi satisfatório, sem grandes diferenças. A única questão observada foi que os documentos da contestação possuíam mais de 400 páginas e, em ambas as peças, não apareceram ao final da página, como normalmente ocorre. Apenas na peça n. 2 que os documentos da petição inicial estavam ao final da peça, talvez isso tenha ocorrido em razão do extenso número de páginas dos documentos da contestação.
Testei também um caso de Réplica (ID 660e7449-c22f-4bb7-aa01-bdff0c8b954d) e performou muito bem, inclusive adaptando os pedidos requisitando a procedência dos pedidos da inicial. Neste caso o documento que apareceu ao final da peça foi a contestação e não o documento inserido para embasar a peça. Não sei se esse comportamento é esperado ou um bug.


Salve Time, abaixo trago algumas das impressões sobre os testes realizados hoje.
Para contextualizar, rodei testes com o caminho feliz e o infeliz (rs) em casos de consumidor e de previdenciário.
E posso afirmar que os resultados foram ótimos, tendo apenas, os mesmos pontos já levantados pela
@Layla Sumer
 e pelo
@Rodrigo Campos
 em testes semelhantes.
O Caso que teve alguns pontos que merece destaque fica com previdenciário.
ID: aa5520f8dc63418c970acf2ea01d9483 (Previdenciário)
Em fatos, alguns pontos de inversão de polo, como se fosse um relato em bullet points ao invés de um breve resumo do caso.
No trecho abaixo, podemos ver que inicia como relato sobre o motivos da ação, neste ponto Vale destacar que a autora vinha recebendo regularmente o benefício previdenciário por aproximadamente 50 anos, até sua recente suspensão administrativa pelo RIOPREVIDÊNCIA, em razão de fato superveniente identificado pela Administração. Entendo, que neste caso, não seria prudente trazer tal informação favorável a autora.
Ex: Versa o presente caso sobre ação previdenciária ajuizada por NEUZA DA CAMARA DANTAS em face do FUNDO ÚNICO DE PREVIDÊNCIA SOCIAL DO ESTADO DO RIO DE JANEIRO - RIOPREVIDÊNCIA, na qual a autora pleiteia o restabelecimento de pensão por morte, com pagamento de valores retroativos.
Como comprovam os documentos, o benefício previdenciário foi originalmente concedido em razão do falecimento do genitor da autora, o ex-servidor RANULPHO PACHECO DANTAS, ocorrido em 17 de abril de 1965, com fundamento na Lei Estadual nº 276/1962, que regulamentava a concessão de pensões à época do óbito.
Vale destacar que a autora vinha recebendo regularmente o benefício previdenciário por aproximadamente 50 anos, até sua recente suspensão administrativa pelo RIOPREVIDÊNCIA, em razão de fato superveniente identificado pela Administração. Prosseguindo, a parte demandante aduz que o RIOPREVIDÊNCIA procedeu à suspensão do pagamento da pensão sob o fundamento da constituição de novo núcleo familiar por parte da beneficiária.
 2.  Como já destacado em outros testes, verifiquei o uso, ainda que correto de muitos artigos, o que torna a leitura densa.
Os outros casos foram bons com resultados promissores.


@Lucas
 trazendo mais um detalhe aqui, eu notei que uma contestação trabalhista que eu fiz não respeitou o mesmo endereçamento da inicial (o foro da inicial era Guarulhos e o endereçamento da contestação era o de São Paulo). Além disso, eu pedi para que um dos capítulos fosse fundamentado no conteúdo de um boletim de ocorrência utilizado como prova. A fundamentação foi genérica, apenas mencionando o b.o e não o conteúdo de dentro dele.
O id do caso é 51537ee92ed84e60847bde73c3daf6ee
@Lucas
 trazendo mais um detalhe aqui, eu notei que uma contestação trabalhista que eu fiz não respeitou o mesmo endereçamento da inicial (o foro da inicial era Guarulhos e o endereçamento da contestação era o de São Paulo). Além disso, eu pedi para que um dos capítulos fosse fundamentado no conteúdo de um boletim de ocorrência utilizado como prova. A fundamentação foi genérica, apenas mencionando o b.o e não o conteúdo de dentro dele.
O id do caso é 51537ee92ed84e60847bde73c3daf6ee
```
