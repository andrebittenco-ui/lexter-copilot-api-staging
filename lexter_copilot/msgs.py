DEFAULT_FAIL_MSG = (
    "Infelizmente não conseguimos concluir o processamento. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."
)

FAIL_INITIAL_PETITION_MSG = (
    "Infelizmente não consegui gerar a peça. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."
)

FAIL_MSG = "Infelizmente não consegui gerar a peça. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."

FAIL_REPLICATION_MSG = "Infelizmente não consegui replicar a peça. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."

DEFAULT_ERROR = "Não foi possível processar seu pedido. Poderia tentar novamente com outra mensagem? Se o problema persistir, por favor, entre em contato com o suporte da Lexter para assistência. Obrigado."

# INTRODUCTION

LEX_INTROD = """0lá, eu sou o assistente juridico Lexter. Estou aqui para te ajudar a realizar
tarefas do dia a dia através de automação com inteligência artificial.
Como posso te ajudar?
Você pode digitar no campo abaixo, mas vou te dar algumas sugestões:"""

# PETITION

CASE_LABOR_COMPLAINT = """JESSICA FELIX DE ALMEIDA foi admitida por MARIO DIAS DE SOUZA CONFECCOES na data de 24/08/2018,  para exercer a função de ajudante geral, e receber o salário mensal de R$ 900,00 (novecentos reais), que era pago em dinheiro e sem contra recibo, todo dia 20 de cada mês.
Todavia, apenas foi registrada na CTPS em 21/01/2019.

Em 11/03/2020, já considerando a projeção do aviso prévio, a empresa dispensou Jessica sem justa causa, ocasião em que recebeu como último salário o valor de R$ 1.200,86 (Um mil, duzentos reais e oitenta e seis centavos).

A empresa mensalmente realizava descontos ilegais do salário de Jéssica, no valor de R$ 55, a título de “Contribuição Associativa”, os quais foram efetuados sem sua autorização e sem que ela fosse associada ao Sindicato.
"""

USR_PETITION_INIT = "Escrever petição inicial"

LEX_PETITION_FACTS_REQUEST = "Claro! Você pode me enviar os dados do caso? Você pode enviar os dados separados em fatos, estratégia jurídica e pedidos ou tudo junto. O envio pode ser feito tanto pela caixa de texto como você também pode anexar um arquivo de texto com essas informações."

USR_PETITION_FACTS = """João Paulo, residente na cidade do Rio de Janeiro, ao tentar comprar um
eletrodoméstico, foi informado pelo estabelecimento vendedor que não seria
possivel aceitar o pagamento financiado, em virtude de uma negativação de seu
nome junto aos cadastros restritivos de crédito pelo Banco XYZ, sediado no Rio de
Janeiro. João Paulo ficou surpreso, tendo em vista que nunca contratou com tal
banco.
Diante do ocorrido, João Paulo buscou informações e verificou que a divida, origem
da negativação, era referente a um contrato de empréstimo de R$ 10.000.00 que ele
nunca celebrou, sendo, portanto, fruto de alguma fraude com seu nome. João Paulo
dirigiu-se ao banco, pedindo a imediata exclusão de seu nome do cadastro restritivo
de crédito, o que foi negado pelo Banco XYZ
Diante desse cenário, João Paulo pretende a retirada imediata de seu nome dos
cadastros restritivos de crédito, já que nunca contraiu a divida apontada, além de
indenização por danos morais no equivalente a R$ 30.000,00
"""

USR_PETITION_FACTS_ERROR = "JOIDAWHJ)@#HJ)$!@INR)D_@)K_IFN)@J_(RIN@)IH#_(J$NRI)N@D_(JE_(J$_(DH_(NF((JFN_JF+W)EJIDFJEKLN)))))"

LEX_PETITION_STRATEGY = """
PREÂMBULO
- Autor: João Paulo, CPF 123.456.789-00
- Réu: Banco XYZ
- Fase do processo: Fase Postulatória.
- Tipo de peça: Ação de obrigação de fazer com pedido de tutela antecipada c/c dano moral
- Assunto: Direito do Consumidor.
- Vara: Juizado Especial Cível.
- Comarca: Rio de Janeiro / RJ.
FATOS E PROVAS
- João Paulo teve nome negativado por uma dívida que não reconhece.
- Prova: Comprovantes de movimentações bancárias e extratos de conta que possam evidenciar a inexistência de recebimento do valor em questão.
- Prova: Laudo de perícia técnica, se necessário, para comprovar a fraude e a não participação de João Paulo na contração do empréstimo.
- A restrição de crédito impediu a compra de um eletrodoméstico a prazo.
- Prova: Documentos que demonstrem o prejuízo causado por estar com o nome negativado, como recusas de crédito ou empréstimo, dificuldades financeiras, etc.
DO DIREITO
1.        Consumidor por equiparação
Art. 17 e Art. 29 do CDC
2.        Inversão do ônus da prova
Art. 6º, inciso VIII, do CDC
3.        Responsabilidade objetiva
Artigo 14 do CDC
4.        Tutela de urgência
Artigo 497 do CPC e artigo 84, § 3º, da Lei nº 8.078/90
5.        Indenização por danos morais
Artigo 186 e 927 do Código Civil
DO PEDIDO
- Citação da Parte Contrária
- Tutela de urgência liminar ;
- Declaração de inexistência da dívida;
- Inversão do ônus da prova;
- Indenização por danos morais no montante de R$ 30.000,00;
- Condenação ao pagamento das custas e dos honorários de sucumbência.
"""

LEX_PETITION_STRATEGY_MSG = "Adicionei o esboço da petição ao lado. Deseja gerar a Petição Inicial?"

USR_PETITION_WRITE = "Ok. Pode redigir a petição com base nesta estratégia."

USR_PETITION_WRITE_B = "Estratégia_Caso_Direito_Consumidor.docx"

LEX_PETITION_STRATEGY_CONTENT = """
EXCELENTÍSSIMO SENHOR DOUTOR JUiZ DE DIREITO DA COMARCA DA CAPITAL/RJ
VARA CIVEL REGIONAL DE_ DA
JOAO PAULO, brasileiro...
...
DOS FATOS
...
DOS DIREITOS
...
DOS PEDIDOS
...
No mes de dezembro de 2021, 9 Autor ao
"""


# INSTRUCTION

USR_INSTRUCTION_1 = "Altere a seção selecionada, substituindo os dados de advogado para JEAN PEGUIM, OAB 123.456, e-mail: jean@lexter.ai"

INITIAL_PETITION_CESCON_CASE = None

INITIAL_PETITION_CESCON = """<page id=1> <header id=1> CESCON fls. 1
BARRIEU

</header> <body id=1> EXMO. SR. DR. JUIZ DE DIREITO DA a VARA DE FAZENDA PÚBLICA DA COMARCA DE SÃO PAULO / SP sob 191.2 las A Constituição de 1988 imunizou a integralização do capital por meio de bens imóveis, não incidindo o ITBI sobre o valor do bem dado em pagamento do capital subscrito pelo sócio ou acionista da pessoa jurídica (art. 156, § 2°,) (...) en (RE 796.376 Tema 796 da repercussão geral. Publicado em 25.08.2020)
Paula Sao BIA BR HOLDING PATRIMONIAL LTDA., pessoa jurídica inscrita no CNPJ/ME sob o de o 40.497.388/0001-00, sediada na Rua Doutor Jose Goncalves De Oliveira, 116 Conj 21 Itaim Bibi 01453- 050 (doc. 01), vem, respeitosamente, por seus advogados, com fundamento no artigo 5°, inciso do LXIX da Constituição Federal, bem como o art. 1° e seguintes da Lei n° 12.016/2009, impetrar o presente de Trantment

MANDADO DE SEGURANÇA

com pedido de liminar inaudita altera parte

em face de ato coator praticado pelo ILMO. SR. DIRETOR DA DIVISÃO DE FISCALIZAÇÃO DA TRANSAÇÃO IMOBILIÁRIA - DITBI1, integrante, para efeitos do art. 6°, da Lei n° 12.016/09, da SECRETARIA DE FAZENDA DO MUNICÍPIO DE SÃO PAULO, pessoa jurídica de direito público interno, inscrita no CNPJ/ME sob o n°46.392.130/0001-18, sediada na Rua Libero Badaró, 190 22° Andar, na cidade de São Paulo, vinculado ao Município de São Paulo, pelas razões de fato e de direito a seguir deduzidas. 1De acordo com o art. 38-E do Decreto Municipal n° 58.030/2017, compete à Autoridade Coatora realizar o lançamento do ITBI: Art. 38-E. A Divisão de Fiscalização de Transações Imobiliárias DITBI tem as seguintes atribuições:

I coordenar, supervisionar, controlar e executar as atividades de fiscalização e lançamento do Imposto sobre Transmissão de Bens Imóveis "Inter-vivos" - ITBI-IV CESCON, BARRIEU, FLESCH & BARRETO ADVOGADOS

</body> <footer id=1> Praia de Botafogo 228 15° andar A 22250-906 Rio de Janeiro RJ Brasil www.cesconbarrieu.com.br Este Para </footer> </page> <page id=2> <header id=2> fls. 2 CESCON BARRIEU </header> <body id=2> | - o OBJETO DESTE WRIT
A impetração deste writ objetiva assegurar à Impetrante o direito líquido e certo de não se sujeitar ao recolhimento do Imposto sobre a Transmissão de Bens Imóveis ("ITBI") sobre a sob transferência dos imóveis registrados perante o 13° Ofício de Imóveis da cidade de São Paulo sob as matrículas n° 68.217, 95.266 e 95.270, em atenção à imunidade constitucional incondicionada

191.2 conferida pelo art. 156, § 2°, I, da Constituição. las

Subsidiariamente, a Impetrante objetiva a declaração do seu direito de não se sujeitar ao recolhimento de forma precipitada, isto é, antes do prazo de 03 anos de que trata o art. 37, § 2°, do en CTN, ainda que após o registro da transferência da propriedade junto ao Registro Geral de Imóveis RGI, afastando-se, em qualquer caso, a incidência de juros, multa ou quaisquer outros encargos.

II - DOS FATOS Paula A Impetrante é sociedade empresária limitada unipessoal, que tem como objeto social a Sao de atuação como holding de instituições não financeiras e administração de imóveis próprios, tendo sido constituída exclusivamente por sua única sócia, Sra. Beatriz Rabinovich, devidamente qualificada nos termos do Contrato Social anexo. do Para integralização do capital social (Doc. 01) da Impetrante, a Sra. Beatriz promoveu a transferência de bens e valores que, somados, representam a quantia de R$ 20.000.000,00 (vinte milhões de reais), divididos entre imóveis (Doc. 02) e determinada quantia em espécie.

O Laudo de Avaliação e Verificação, que acompanha o Contrato Social, descreve o valor dos bens indicados acima, cuja destinação é a integralização do capital social da Impetrante. No que importa ao presente writ, cabe destacar que os três imóveis que foram transferidos à Impetrante para integralização do capital totalizam o montante de R$ 18.365.707,00 (dezoito milhões, trezentos e sessenta e cinco mil e setecentos e sete reais), nos termos do Laudo:

</body> <footer id=2> 2 Este Para </footer> </page> <page id=3> <header id=3> fls. 3 CESCON BARRIEU REGISTRATION: </header> <body id=3> 1) UM APARTAMENTO LOCALIZADO NO 40. ANDAR DO EDIFÍCIO TUCUMÃ PLAZA
com valor atribuído na declaração de rendimentos dos contratantes R$ 3.465.707,00

(três milhões, quatrocentos e sessenta e cinco mil, setecentos e sete reais),

localizado na RUA SERIDÓ N°: 50

APARTAMENTO NR. 41 no bairro do JARDIM AMÉRICA, no Município: SÃO PAULO

SP, CEP: n° 01455-040, registrado no 13° Oficio de Imóveis da cidade de São Paulo,

sob a matrícula n° 68.217, com área total de 881,00 m². 1912 las

Uma CASA n° 04, localizada no pavimento térreo do bloco 2, do Condomínio
Essenza, com valor atribuído na declaração de rendimentos dos contratantes R$

6.650.000,00 (seis milhões, seiscentos e cinquenta mil reais) localizado na Rua

Coronel Irlandino Sandoval n° 425 no bairro do Jardim América, no Município de São

Paulo - SP, CEP n° 014570-000, registrado no 13° Oficio de Imóveis da cidade de

São Paulo, sob a matricula n° 95.266, com área total de 862,60 m².

Uma CASA n° 08, localizada no pavimento térreo do bloco 2, do Condomínio
Essenza, com valor atribuído na declaração de rendimentos dos contratantes R$

8.250.000,00 (oito milhões, duzentos e cinquenta mil reais) localizado na Rua Sao Coronel Irlandino Sandoval n° 425 no bairro do Jardim América, no Município de São de Paulo - SP, CEP n° 014570-000, registrado no 13° Oficio de Imóveis da cidade de

São Paulo, sob a matrícula n° 95.270, com área total de 910,20 m². do

O Contrato Social da Impetrante foi definitivamente registrado e arquivado na Junta Comercial do Estado de São Paulo JUCESP em 21.01.2021, não tendo ocorrido, até o momento, a transferência dos imóveis, todos localizados no município da São Paulo, perante o Registro Geral de Imóveis RGI, justamente em razão do seu entendimento de que a averbação estria condicionada ao pagamento do ITBI, o que não é verdade e vem implicando num constante redirecionamento de demandas como a presente ao Poder Judiciário.

Como se sabe, não há incidência do ITBI sobre a transferência de bens para integralização de capital de pessoa jurídica, por expressa previsão constitucional, ainda que a atividade preponderante da sociedade for a atividade imobiliária, como a compra e venda desses bens ou sua locação. Essa previsão também está contemplada no CTN, que expõe os requisitos para identificação da preponderância da atividade imobiliária, irrelevante para a hipótese de transmissão de imóveis para composição de capital social. Nestes termos:

Constituição

Art. 156. Compete aos Municípios instituir impostos sobre: (...)

Il transmissão "inter vivos", a qualquer título, por ato oneroso, de bens imóveis, por natureza ou acessão física, e de direitos reais sobre imóveis, exceto os de garantia, bem como cessão de direitos a sua aquisição; (...)

§ 2° O imposto previsto no inciso II:

</body> <footer id=3> 3 Esia Para </footer> </page> <page id=4> <header id=4> fls. 4 CESCON BARRIEU </header> <body id=4> I não incide sobre a transmissão de bens ou direitos incorporados ao patrimônio de pessoa jurídica em realização de capital, nem sobre a transmissão de bens ou direitos decorrente de fusão, incorporação, cisão ou extinção de pessoa jurídica, salvo se, nesses casos, a atividade preponderante do adquirente for a compra e venda desses bens ou direitos, locação de bens imóveis ou arrendamento mercantil;
CTN

SEÇÃO III

Imposto sobre a Transmissão de Bens Imóveis e de Direitos a eles Relativos (...)

Art. 36. Ressalvado o disposto no artigo seguinte, o imposto não incide sobre a transmissão dos bens ou direitos referidos no artigo anterior:

I - quando efetuada para sua incorporação ao patrimônio de pessoa jurídica em pagamento de capital nela subscrito;

II quando decorrente da incorporação ou da fusão de uma pessoa jurídica por outra ou com outra.

Parágrafo único. o imposto não incide sobre a transmissão aos mesmos alienantes, dos bens e direitos adquiridos na forma do inciso I deste artigo, em decorrência da sua desincorporação do patrimônio da pessoa jurídica a que foram conferidos.

Art. 37. O disposto no artigo anterior não se aplica quando a pessoa jurídica adquirente tenha como atividade preponderante a venda ou locação de propriedade imobiliária ou a cessão de direitos relativos à sua aquisição.

§ 1° Considera-se caracterizada a atividade preponderante referida neste artigo quando mais de 50% (cinquenta por cento) da receita operacional da pessoa jurídica adquirente, nos 2 (dois) anos anteriores e nos 2 (dois) anos subsequentes à aquisição, decorrer de transações mencionadas neste artigo.

§ 2° Se a pessoa jurídica adquirente iniciar suas atividades após a aquisição, ou menos de 2 (dois) anos antes dela, apurar-se-á a preponderância referida no parágrafo anterior levando em conta os 3 (três) primeiros anos seguintes à data da aquisição.

§ 3° Verificada a preponderância referida neste artigo, tornar-se-á devido o imposto, nos termos da lei vigente à data da aquisição, sobre o valor do bem ou direito nessa data.

§ 4 disposto neste artigo não se aplica à transmissão de bens ou direitos, quando realizada em conjunto com a da totalidade do patrimônio da pessoa jurídica alienante.

Do mesmo modo, a Lei n° 11.154, de 30 de dezembro de 1991, que institui o aludido imposto no âmbito do Município de São Paulo, dispõe sobre os mesmos critérios estabelecidos pelos §§ 1° e 2°, do art. 37, do CTN. Conforme os artigos 3° e 4° da norma municipal:

Art. 3° o imposto não incide:

I no mandato em causa própria ou com poderes equivalentes e seu substabelecimento, quando outorgado para o mandatário receber a escritura definitiva do imóvel;

Il sobre a transmissão de bem imóvel, quando este voltar ao domínio do antigo proprietário por força de retrovenda, de retrocessão ou pacto de melhor comprador;

III sobre a transmissão de bens ou direitos incorporados ao patrimônio de pessoas jurídicas em realização de capital;

IV sobre a transmissão de bens ou direitos aos mesmos alienantes, em decorrência de sua desincorporação do patrimônio da pessoa jurídica a que foram conferidos;

V sobre a transmissão de bens ou direitos decorrentes de fusão, incorporação, cisão ou extinção da pessoa jurídica.

VI sobre a constituição e a resolução da propriedade fiduciária de coisa imóvel, prevista na Lei Federal n° 9.514, de 20 de novembro de 1997

Parágrafo único. Quanto à resolução da propriedade fiduciária de coisa imóvel, a não incidência descrita no inciso VI do caput deste artigo só se aplica quando a consolidação da propriedade

</body> <footer id=4> 4 </footer> </page> <page id=5> <header id=5> fls. 5 CESCON BARRIEU </header> <body id=5> plena ocorrer a favor do devedor fiduciante em virtude do adimplemento da dívida garantida por alienação fiduciária.
Art. 4° Não se aplica o disposto nos incisos III a V do artigo anterior, quando o adquirente tiver como atividade preponderante a compra e venda desses bens ou direitos, a sua locação ou arrendamento mercantil.

§ 1° Considera-se preponderante a atividade quando mais de 50% (cinquenta por cento) da receita operacional do adquirente, nos 2 (dois) anos anteriores à aquisição, decorrer dos contratos referidos no "caput" deste artigo, observado o disposto no § 2°.

§ 2° Se o adquirente iniciar sua atividade após a aquisição, ou menos de 2 (dois) anos las antes dela, para efeito do disposto no parágrafo anterior serão consideradas as receitas relativas aos 3 (três) exercícios subsequentes à aquisição.

§ 3° Fica prejudicada a análise da atividade preponderante, incidindo o imposto, quando a pessoa jurídica adquirente dos bens ou direitos tiver existência em período inferior ao previsto nos parágrafos 1° e 2° deste artigo.

O destaque dos dispositivos supracitados, inicialmente, poderia levar à equivocada conclusão de que a condição temporal seria relevante para o caso da Impetrante, tendo em vista que a sociedade foi constituída em 21.01.2021, ou seja, há menos de dois anos, o que supostamente atrairia a aplicação do art. 37, § 2°, do CTN e do art. 4°, § 2°, da Lei Municipal n° 11.154/1991 de Ocorre que a operação de transferência dos imóveis para integralização do capital da sociedade não se sujeita ao recolhimento do ITBI, conforme a imunidade incondicional do estabelecida pela primeira parte do art. 156, § 2°, I, da Constituição.

Conforme será demonstrado adiante, a verificação sobre se a atividade preponderante da sociedade for a imobiliária não importa ao presente caso, já que a Impetrante efetuou a transmissão de bens e direitos para a realização de capital, sendo esta exatamente a hipótese da primeira parte do inciso I citado acima, que não depende da identificação da atividade da sociedade.

É dizer que, nos casos de constituição da sociedade há menos de dois anos antes da transferência, a exemplo da Impetrante, em nada importa a observância do lapso temporal de 03 anos (imunidade incondicionada), nos termos do art. 156, § 2°, I, da Constituição, pois apenas na ocorrência de transmissão de bens imóveis por ocasião de fusão, incorporação, cisão ou extinção de pessoa jurídica, deve ser afastada a imunidade (imunidade condicionada).

Dessa forma, a expressa determinação da Lei Municipal que o recolhimento ITBI somente será exigível se, após o prazo de 3 (três) anos, for apurada a preponderância da atividade imobiliária na geração de receitas da Impetrante, é inaplicável aos casos de integralização do capital social, aplicando-se apenas para as situações de fusão, incorporação, cisão ou extinção.

Esse entendimento pode ser extraído do julgamento do RE n° 796.376/SC (Tema 796 da repercussão geral), em que o STF analisou de modo bem fundamentado o alcance da imunidade prevista no art. 156, § 2°, I, da Constituição. Ao final, o acórdão (Doc. 03), didaticamente, explica

</body> <footer id=5> 5 </footer> </page> <page id=6> <header id=6> fls. 6 CESCON BARRIEU REGISTRATION </header> <body id=6> que a imunidade de ITBI deve ser incondicionada nas hipóteses de transferência de imóveis para integralização do capital social de uma nova sociedade. É ver o seguinte trecho:
"Em outras palavras, a segunda oração contida no inciso I nem sobre a transmissão de bens ou direitos decorrente de fusão, incorporação, cisão ou extinção de pessoa jurídica, salvo se, nesses casos, a atividade preponderante do adquirente for a compra e venda desses bens ou direitos, locação de bens imóveis ou arrendamento mercantil" revela uma imunidade condicionada à não exploração, pela adquirente, de forma preponderante, da atividade de compra e venda de imóveis, de locação de imóveis ou de arrendamento mercantil. Isso fica muito las claro quando se observa que a expressão "nesses casos" não alcança o "outro caso" referido na primeira oração do inciso I, do § 2°, do art. 156 da CF." Voto vencedor proferido pelo Min. Alexandre de Moraes

Destaca-se que a primeira oração do referido dispositivo é justamente: não incide sobre a transmissão de bens ou direitos incorporados ao patrimônio de pessoa jurídica em realização de capital. Ou seja, a condição estabelecida pela parte final do dispositivo não alcança a transmissão de bens para integralização do capital, o que implica dizer que, nesses casos, a imunidade é incondicional, conforme entendimento do próprio STF em sede de repercussão geral.

de Ocorre que o Município de São Paulo, historicamente, por meio da Autoridade Impetrada, tem como prática a exigência do ITBI na hipótese de transferência de imóveis para formação de capital social das sociedades, até mesmo antes do decurso do prazo estabelecido pelo art. 37, § do 2°, do CTN e pelo art. 4°, § 2°, da Lei Municipal n° 11.154/1991.

E pior, em alguns casos, anteriormente até ao registro da transferência no Registro Geral de Imóveis RGI, que é o momento de incidência do ITBI em outras hipóteses de transmissão de bem imóvel diversas da operação realizada pela Impetrante, por caracterizar a efetiva transferência da propriedade.

O Impetrado utiliza argumentação genérica e equivocada de que a atividade imobiliária de "administração de bens imóveis", que consta no contrato social de empresas como a Impetrante, atrairia a exceção à imunidade prevista no art. 156, § 2°, I, da Constituição. O que não deve prevalecer.

Prova dessa prática reiterada no Município de São Paulo são os inúmeros casos que são submetidos à análise desse Egrégio Tribunal de Justiça do Estado de São Paulo, conforme será demonstrado nos tópicos seguintes, que apontam o desrespeito do Impetrado para com a legislação de regência do imposto municipal.

Feitos estes esclarecimentos, é possível perceber que a Impetrante, após sua constituição definitiva perante a JUCESP, se encontra sob justo receio de ver lavrado, contra si, procedimento

</body> <footer id=6> 6 Esia Para </footer> </page> <page id=7> <header id=7> fls. 7 CESCON BARRIEU DESCRIPTION </header> <body id=7> fiscal para exigência do ITBI, que não é devido, ante a imunidade constitucional conferida pelo art.
156, § 2°, I, da Constituição.

Ou seja, a Impetrante, que deseja efetuar o registro da transferência perante o Registro Geral de Imóveis RGI se vê impossibilitada de fazê-lo, diante da imposição feita pelo Município de São Paulo, o que traria inúmeros prejuízos financeiros e empresariais Aliás, mesmo

191.12 que não efetue o registro, a Impetrante já se encontra submetida ao entendimento equivocado do las Fisco Municipal, tendo em vista que a integralização do capital da sociedade já ocorreu, correndo o risco de sofrer cobrança manifestamente arbitrária, mediante a lavratura de Auto de Infração com acréscimos legais e multa punitiva.

Portanto, uma vez que o registro da transferência, perante o Registro Geral de Imóveis RGI, é condição para a efetiva formalização do negócio jurídico, não restou alternativa à Impetrante senão prosseguir com a impetração do presente Mandado de Segurança, de modo a não se sujeitar ao recolhimento ITBI na operação de integralização de capital através de imóveis, por força da imunidade estabelecida pela Constituição, ou, subsidiariamente, que não seja exigido o ITBI de Sao de forma precipitada, isto é, antes do prazo de 3 anos de que trata o art. 37, § 2°, do CTN e a art. 4°, § 2°, da Lei Municipal n° 11.154/1991, afastando-se a incidência de juros, multa ou quaisquer outros encargos. do

III - DO MÉRITO de III.1 DA INCONSTITUCIONAL EXIGÊNCIA DO ITBI SOBRE TRANSFERÊNCIA DE IMÓVEIS PARA INTEGRALIZAÇÃO DE CAPITAL SOCIAL. DESRESPEITO AO RE n° 796.376/SC (TEMA 796) IMUNIDADE INCONDICIONADA CONFORME ART. 156, § 2°, I, DA CF/88

Nos termos da Constituição Federal, do Código Tributário Nacional2 e da própria legislação municipal³ (artigo 1°. inciso I, da Lei Municipal n° 11.154/91), a materialidade do ITBI corresponde à transmissão, por ato oneroso, de bem imóvel ou direito real sobre bem imóvel.

Dita o art. 156, II, da Constituição, que compete aos municípios instituir o ITBI sobre a "transmissão inter vivos, a qualquer título, por ato oneroso, de bens imóveis, por natureza ou 2 Art. 35. o imposto, de competência dos Estados, sobre a transmissão de bens imóveis e de direitos a eles relativos tem como fato gerador:

| a transmissão, a qualquer título, da propriedade ou do domínio útil de bens imóveis por natureza ou por acessão física, como definidos na lei civil;

II a transmissão, a qualquer título, de direitos reais sobre imóveis, exceto os direitos reais de garantia; 3 Art. 1° -O Imposto sobre Transmissão "inter vivos" de bens imóveis e de direitos reais sobre eles tem como fato gerador: I a transmissão "inter vivos", a qualquer título, por ato oneroso:

</body> <footer id=7> 7 Esie Para </footer> </page> <page id=8> <header id=8> fls. 8 CESCON BARRIEU </header> <body id=8> acessão física, e de direitos reais sobre imóveis, exceto os de garantia, bem como cessão de direitos a sua aquisição." nomero O STF já se manifestou em algumas oportunidades sobre o alcance do art. 156, II, da Constituição, consolidando o entendimento de que "o fato gerador do imposto sobre transmissão inter vivos de bens imóveis (ITBI) somente ocorre com a transferência efetiva da propriedade
19.12 imobiliária, que se dá mediante o competente registro (RE no AG N° 1.294.969 SÃO PAULO)." las

Avançando no modelo constitucional para a cobrança do referido imposto, o § 2°, I, do art.

156, da Constituição, dispõe sobre a não incidência do imposto em determinadas hipóteses, ou seja, estabelecendo imunidade para certas operações de transferência de bens imóveis, por opção do Constituinte. Para que não restem dúvidas, vale colacionar novamente o dispositivo:

Art. 156. Compete aos Municípios instituir impostos sobre: (...)

Il transmissão "inter vivos", a qualquer título, por ato oneroso, de bens imóveis, por natureza ou acessão física, e de direitos reais sobre imóveis, exceto os de garantia, bem como cessão de direitos a sua aquisição; (...) Sao § 2° O imposto previsto no inciso II: de | não incide sobre a transmissão de bens ou direitos incorporados ao patrimônio de pessoa jurídica em realização de capital, nem sobre a transmissão de bens ou direitos decorrente de fusão, incorporação, cisão ou extinção de pessoa jurídica, salvo se, nesses casos, a atividade preponderante do adquirente for a compra e venda desses bens ou direitos, do locação de bens imóveis ou arrendamento mercantil; de Os destaques acima são fundamentais para diferenciar as duas hipóteses de imunidade estabelecidas pela Constituição, cuja identificação é essencial para interpretação da exceção descrita na parte final do inciso primeiro.

A leitura atenta do dispositivo aponta que existem duas hipóteses de imunidade constitucional para a exigência do ITBI. Veja a seguinte ilustração, exatamente nos termos do referido dispositivo:

§ 2° o imposto previsto no inciso II:

I não incide

1ª Hipótese 2ª Hipótese

sobre a transmissão de bens ou direitos nem sobre a transmissão de bens ou direitos incorporados ao patrimônio de pessoa jurídica em decorrente de fusão, incorporação, cisão ou realização de capital extinção de pessoa jurídica

</body> <footer id=8> 8 Esia Para </footer> </page> <page id=9> <header id=9> fls. 9 CESCON BARRIEU </header> <body id=9> Imediatamente após a 2ª hipótese de imunidade, a Constituição faz uma ressalva no sentido de que "nesses casos, a atividade preponderante do adquirente for a compra e venda desses bens ou direitos, locação de bens imóveis ou arrendamento mercantil".
Essa constatação é sútil, mas importantíssima para a identificação do desejo do Constituinte em separar as duas hipóteses de imunidade pela expressão "nem sobre", que objetivou desvincular a primeira hipótese da ressalva feita ao final do inciso primeiro. É dizer las que a exceção só abarca a segunda hipótese de imunidade (transmissão de bens ou direitos decorrente de fusão, incorporação, cisão ou extinção de pessoa jurídica), que, "nesses casos", deverá se sujeitar à análise da atividade preponderante do adquirente.

Com efeito, no caso de transmissão de bens imóveis para integralização de capital social, a Constituição estabelece uma imunidade incondicionada, isto é, não sujeita a qualquer condição resolutória para sua efetivação.

Por outro lado, a imunidade do ITBI para as operações de transferência de bens imóveis Sao de decorrentes de fusão, incorporação, cisão ou extinção de pessoa jurídica só será materializada se "nesses casos", a atividade do contribuinte não for preponderantemente imobiliária, ou seja, trata- Sedeb se de uma imunidade condicionada. do

Logo, no caso da Impetrante, que realizou a integralização de capital social da sociedade com a transmissão de bens imóveis de titularidade de sua única sócia, não há que se falar em verificação da atividade preponderante da pessoa jurídica, tendo em vista que a operação se encaixa perfeitamente na primeira hipótese do § 2°, I, do art. 156, da Constituição, que institui uma imunidade incondicionada.

Essa linha de raciocínio prevaleceu no julgamento do RE 796.376/SC Tema 796, pelo STF, sob a sistemática da repercussão geral, em que o Tribunal Superior analisou o alcance da imunidade tributária prevista no art. 156, §2°, I, da Constituição.

Nos termos do voto condutor do acórdão, proferido pelo Min. Alexandre de Moraes, é claro o entendimento da Corte no sentido de que a Constituição Federal conferiu uma imunidade incondicionada à transmissão de bens imóveis para integralização de capital de pessoas jurídicas:

"A CARTA MAGNA de 1988 imunizou a integralização do capital por meio de bens imóveis. Do teor do inciso I acima, extrai-se que não incide o ITBI sobre o valor do bem dado em pagamento do capital subscrito pelo sócio ou acionista da pessoa jurídica. (...)

A esse respeito, o já mencionado professor HARADA esclarece que as ressalvas previstas na segunda parte do inciso I, do § 2°, do art. 156 da CF/88 aplicam-se UNICAMENTE à

</body> <footer id=9> 9 Esia Para </footer> </page> <page id=10> <header id=10> fls. 10 CESCON BARRIEU </header> <body id=10> hipótese de incorporação de bens decorrente de fusão, incorporação, cisão ou extinção de pessoa jurídica.
É dizer, a incorporação de bens ao patrimônio da pessoa jurídica em realização de capital, que está na primeira parte do inciso / do § 2°, do art. 156 da CF/88, não se confunde com as figuras jurídicas societárias da incorporação, fusão, cisão e extinção de pessoas jurídicas referidas na segunda parte do referido inciso I.

Nesses últimos casos, há, da mesma forma, incorporação de bens, mas que decorre da "incorporação que é uma operação pela qual uma ou mais sociedades são absorvidas por outra, que lhes sucede em todos os direitos e obrigações" (art. 227 da Lei 6.404/1976 - Lei de Sociedades Anônimas); cisão operação pela qual uma sociedade transfere parte de seu patrimônio para uma ou mais empresas (art. 229 da Lei das S.A); ou fusão operação pela qual se unem duas ou mais sociedades para formar uma nova sociedade que lhe sucederá em todos os direitos e obrigações (art. 228 da Lei das S.A.).

Em todas essas hipóteses, há incorporação do patrimônio imobiliário de uma sociedade para outra, mas sem qualquer relação com a incorporação (integração) referida na primeira parte do citado inciso I, do § 2°, do art. 156 da CF, que alude à transferência de bens para integralização do capital.

Em outras palavras, a segunda oração contida no inciso I - "nem sobre a transmissão de bens ou direitos decorrente de fusão, incorporação, cisão ou extinção de pessoa jurídica, salvo se, nesses casos, a atividade preponderante do adquirente for a compra e venda desses bens ou direitos, locação de bens imóveis ou arrendamento mercantil" revela uma imunidade condicionada à não exploração, pela adquirente, de forma preponderante, da atividade de compra e venda de imóveis, de locação de imóveis ou de arrendamento mercantil. Isso fica muito claro quando se observa que a expressão "nesses casos" não alcança o "outro caso" referido na primeira oração do inciso I, do § 2°, do art. 156 da CF." (RE 796376 Tema 796 da repercussão geral. Relator: MIN. MARCO AURÉLIO. Publicado em 25.08.2020)

O Exmo. Ministro também faz uma interpretação histórica dos dispositivos que, ao longo da história constitucional brasileira, dispuseram sobre a imunidade do ITBI. Cita o art. 9°, § 2° da Emenda Constitucional 18/19654, cuja redação demonstra que a exceção à imunidade, eleita pelo Constituinte à época, era diferente da vigente no art. 156, §2°, I, da Constituição.

Isso significa dizer que a inclusão da segunda hipótese no referido inciso I (transmissão de bens ou direitos decorrente de fusão, incorporação, cisão ou extinção de pessoa jurídica), anteriormente à expressão relacional "nesses casos", aponta para a conclusão de que o Constituinte de 1988 objetivou ressalvar a imunidade do imposto municipal apenas nesses casos, com a devida verificação da atividade preponderante da pessoa jurídica.

4 Art. 9° Compete aos Estados o imposto sobre a transmissão, a qualquer título, de bens imóveis por natureza ou por cessão física, como definidos em lei, e de direitos reais sobre imóveis, exceto os direitos reais de garantia. (...) § 2° O imposto não incide sobre a transmissão dos bens ou direitos referidos neste artigo, para sua incorporação ao capital de pessoas jurídicas, salvo o daquelas cuja atividade preponderante, como definida em lei complementar, seja a venda ou a locação da propriedade imobiliária ou a cessão de direitos relativos à sua aquisição.

</body> <footer id=10> 10 </footer> </page> <page id=11> <header id=11> fls. 11 CESCON BARRIEU REQUIREMENTS </header> <body id=11> Essa constatação também não passou despercebida pelo Relator do caso, Min. Marco Aurélio, ao proferir o voto que também integra o Acórdão proferido sob a sistemática da repercussão geral:
"A regra não é novidade do regime constitucional instaurado em 1988. Havia, na Emenda n° 18/1965, dispositivo equivalente "O imposto não incide sôbre a transmissão dos bens ou direitos referidos neste artigo, para sua incorporação ao capital de pessoas jurídicas [...]"

191.2 - replicado sem maior alteração semântica no texto de 1967 e na Emenda n° 1/1969. Antes, as las Constituições de 1934, 1937 e 1946 previam expressamente a incidência do tributo nas incorporações ao capital das sociedades."

No ensejo, vale destacar que, apesar de vencido no caso, o voto proferido pelo Min. Marco Aurélio também coaduna com o entendimento aqui deduzido, no sentido de que a imunidade do ITBI, para o caso de transmissão de bens imóveis para integralização de capital social, é incondicionada. Nos termos do voto, o Relator também introduz uma interpretação teleológica do art. 156, §2°, I, da Constituição, isto é, uma interpretação finalística dos objetivos do Constituinte em instituir Sao de a referida imunidade, à luz de princípios basilares da Carta Magna. Nesse sentido, o voto destaca que a "razão de ser da imunidade e nada surge sem causa, princípio lógico e racional do determinismo é facilitar o trânsito jurídico de bens, considerado o ganho social decorrente do do desenvolvimento nacional, objetivo fundamental da República artigo 3°, inciso III, da Lei Maior".

de Veja que os dois votos que integram o acórdão, o vencedor, proferido pelo Min. Alexandre de Moraes, e o vencido, proferido pelo Min. Relator Marco Aurélio, são unânimes em reconhecer que a transmissão de bens imóveis para integralização de capital social por pessoa jurídica não deve se sujeitar ao recolhimento do ITBI, sob pena de violação à imunidade incondicionada estabelecida pelo art. 156, §2°, I, da Constituição. Isso demonstra que o entendimento aqui defendido encontra respaldo, sem ressalvas, no âmbito no STF, ante a notoriedade da imunidade do ITBI na operação realizada pela Impetrante.

No caso paradigma, a divergência entre os Ministros se deu sobre outro tema, notadamente a incidência do ITBI sobre o valor do imóvel que exceder montante total do capital social constituído, o que não faz diferença em relação à situação da Impetrante, em que o valor do capital social da sociedade representa exatamente o valor dos imóveis utilizados para integralização.

Ou seja, o debate sobre o valor dos imóveis que exceder o montante objeto de integralização em nada importa ao presente caso, pois o valor dos 3 imóveis transferidos à Impetrante representam exatamente o capital social da sociedade. Isso significa dizer que não há

</body> <footer id=11> 11 Esia Para </footer> </page> <page id=12> <header id=12> fls. 12 CESCON BARRIEU </header> <body id=12> divergência, no âmbito do STF, sobre a situação da Impetrante, que se sujeita perfeitamente à imunidade incondicionada prevista no art. 156, §2°, I, da Constituição. Dito isso, por se tratar de recurso julgado sob o rito da repercussão geral, a posição adotada pelo STF no julgamento do RE 796.376/SC possui eficácia erga omnes, ou seja, se aplica a todos os litigantes e seus efeitos não estão restritos às partes envolvidas no processo, em
191.2 observância aos artigos 927, inciso III, 928 e 1.039, do CPC: las

Art. 927. Os juízes e os tribunais observarão: (...)

III os acórdãos em incidente de assunção de competência ou de resolução de demandas repetitivas e em julgamento de recursos extraordinário e especial repetitivos;

Art. 928. Para os fins deste Código, considera-se julgamento de casos repetitivos a decisão proferida em: (...)

// recursos especial e extraordinário repetitivos.

"Art. 1.039. Decididos os recursos afetados, os órgãos colegiados declararão prejudicados os demais recursos versando sobre idêntica controvérsia ou os decidirão aplicando a tese firmada"

Sao de Como não poderia ser diferente, após o julgamento do RE 796.376/SC Tema 796, pelo STF, esse Egrégio Tribunal de Justiça do Estado de São Paulo consolidou o seu entendimento para do reconhecer que a imunidade do ITBI, em caso de transmissão de imóveis para fins de integralização de capital social, é incondicionada, conforme atestam as recentes decisões colacionadas abaixo:

"AGRAVO DE INSTRUMENTO MANDADO DE SEGURANÇA IMUNIDADE -ITBI Decisão que indeferiu a tutela antecipada que visava ao reconhecimento da imunidade quanto ao ITBI incidente sobre a operação de integralização do capital social da agravante por meio da conferência de bem imóvel Pleito de reforma da decisão Cabimento Imunidade de ITBI sobre a transmissão de bens para fins de integralização de capital social de pessoa jurídica que é incondicionada, nos termos do decidido do RE n° 796.376/SC pelo STF Inaplicabilidade da exceção à imunidade consistente na configuração de atividade preponderante da agravante de compra e venda de bens imóveis "Fundamento relevante" verificado Potencialidade de lançamento de vultosa exação pelo agravado e de mácula à regularidade fiscal da agravante caso não seja concedida a liminar "Possibilidade da ineficácia da medida" também verificada Concessão da liminar devida Decisão reformada AGRAVO DE INSTRUMENTO provido."

(TJSP; Agravo de Instrumento 2042850-06.2021.8.26.0000; Relator (a): Kleber Leyser de Aquino; Órgão Julgador: 14 Câmara de Direito Público; Foro Central Fazenda Pública/Acidentes 4ª Vara de Fazenda Pública; Data do Julgamento: 23/04/2021; Data de Registro: 23/04/2021)

"Ementa: APELAÇÃO MANDADO DE SEGURANÇA Município de Santos ITBI Imunidade prevista no artigo 156, § 2°, I, primeira parte, que é incondicionada RE n° 796.376, Tema n° 796, STF, DJe 25.08.2020 Integralização de imóveis em sua totalidade com aumento do capital social Segurança concedida para reconhecer a imunidade do ITBI quanto aos imóveis localizados na Comarca de Santos Recurso provido."

</body> <footer id=12> 12 Esila Para </footer> </page> <page id=13> <header id=13> fls. 13 CESCON BARRIEU </header> <body id=13> (Acórdão n. 15733536 1017064-37.2021.8.26.0562. Órgão: Tribunal de Justiça de São Paulo. Rel. Relator(a): Rezende Silveira. Julgado em 02/06/2022. Publicado em 03/06/2022) Logo, a imunidade do ITBI na transferência que se destine à integralização do capital social de pessoas jurídicas é uma decorrência lógica da materialidade do imposto de competência dos municípios, que busca gravar a efetiva "transmissão" por "ato oneroso", expressões utilizadas pelo
6-12 art. 156, II, da Constituição. las Por transmissão entende-se a mudança de titularidade do imóvel, ou seja, a transferência da propriedade para terceiro. Enquanto o ato oneroso pressupõe uma contraprestação, do novo para o antigo proprietário, para transferência do bem imóvel, representando o caráter sinalagmático da operação.

Sob esse enfoque também deve ser analisada a imunidade incondicionada estabelecida pelo art. 156, §2°, I, da Constituição, cujo objetivo, evidentemente, foi fomentar a criação de novas empresas, sem a necessidade de recolhimento do ITBI sobre a transferência dos imóveis para Sao formação do capital social. de A leitura do dispositivo aponta que o Constituinte almejou desonerar a formação do capital do social das sociedades empresariais, como bem observado pelo STF no julgamento do RE 796.376/SC Tema 796, que estampa a razão de ser da imunidade incondicionada e não abrange o que excede a integralização do capital. Essa hipótese, reitera-se, não guarda equivalência com a de situação da Impetrante.

Conforme o entendimento do Supremo, os valores dos imóveis que ultrapassarem o montante que representa o capital social das sociedades deve ter tratamento distinto, já que não coadunam exatamente com o objetivo do Constituinte ao estabelecer a imunidade prevista no art.

156, §2°, inciso I.

Esse tratamento diferenciado para a formação das sociedades empresariais há muito vem sendo debatido pela doutrina especializada, que reconhece ausência do caráter de acréscimo patrimonial na integralização do capital social, o que justifica a desoneração da operação pela Constituição. É ver as lições de José Edwaldo Tavares Borba5:

"O capital social, o qual consta do contrato ou estatuto, é a cifra correspondente ao valor dos bens que os sócios transferiram ou se obrigaram a transferir à sociedade. Os sócios, ao subscreverem suas cotas, comprometeram-se a integralizá-las, transferindo à sociedade dinheiro ou bens que lhe correspondam. 5 BORBA, José Edwaldo Tavares. Direito societário. São Paulo: Atlas. 15 ed., 2017, p. 73.

</body> <footer id=13> 13 Esia Para </footer> </page> <page id=14> <header id=14> fls. 14 CESCON BARRIEU </header> <body id=14> Esses bens, em face do princípio da realidade do capital, devem representar efetivamente os valores declarados. Em caso de superavaliação, qualquer credo prejudicado poderá acionar os sócios pessoalmente, a fim de obter a respectiva suplementação de valor. (...)
Verifica-se, por conseguinte, que o capital é um valor formal es estático, enquanto o patrimônio é real e dinâmico. O capital não se modifica no dia a dia da empresa a realidade não o afeta, pois se trata de uma cifra contábil. O patrimônio encontra-se sujeito ao sucesso ou insucesso da sociedade, crescendo na medida em que esta realize operações lucrativas, e reduzindo-se com os prejuízos que se forem acumulando." 191.2 las Alfredo de Assis Gonçalves Neto6 também destaca que o capital social da pessoa jurídica representa a quantia mínima que a sociedade deve possuir para execução de seu objeto social, o que denota a necessidade de fomento à constituição de tal patrimônio mínimo pelas empresas, justificando a imunidade incondicionada às operações de transferência de imóveis para este fim:

"É preciso deixar claro, no entanto, que o valor do capital social refere-se ao do patrimônio mínimo que a sociedade deve possuir para exercer sua atividade de forma lucrativa. Assim, capital e patrimônio são grandezas distintas. Por patrimônio social deve-se entender o conjunto de bens e direitos de que a sociedade é possuidora. Já o capital social estampa em dinheiro o Paula valor do patrimônio que ingressou ou que deve ingressar na sociedade em razão da contribuição Seo dos sócios. Ou seja, capital social é a expressão numérica em moeda do valor do patrimônio que de os sócios fornecem para a sociedade, reputado necessário ou adequado para a consecução dos fins sociais. (...) Assim, no momento da constituição da sociedade, capital e patrimônio têm mesmo valor. do Mas, iniciando-se a atividade social, o patrimônio oscila aumentando ou encolhendo, segundo as vicissitudes da atividade exercida, enquanto o capital mantém-se fixo, como um número, uma cifra constante e permanente." de Veja que o tratamento diferenciado para a integralização de capital social pelas pessoas jurídicas, via transferência de imóveis, sob a ótica da incidência do ITBI, decorre justamente da intrínseca correlação do valor dos bens em relação ao patrimônio da empresa, que justifica a desoneração dessa operação para o fomento à atividade econômica nacional.

Sendo assim, diante de todos os esses fundamentos, deve ser concedida a segurança para reconhecer o direito da Impetrante de não se sujeitar ao recolhimento do ITBI na operação de transmissão dos imóveis para formação de seu capital social, sob pena de violação à imunidade incondicionada estabelecida pelo art. 156, §2°, I, da Constituição, nos termos do entendimento exarado no julgamento do RE 796.376/SC Tema 796 da repercussão geral.

6 NETO, Alfredo de Assis Gonçalves. Direito de empresa: comentários aos artigos 966 a 1.195 do Código civil. São Paulo, Revista dos Tribunais, 10 ed. 2021, p. 162.

</body> <footer id=14> 14 Esia Para </footer> </page> <page id=15> <header id=15> fls. 15 CESCON BARRIEU </header> <body id=15> III.2 - SUBSIDIARIAMENTE - DA IMPOSSIBILIDADE DE COBRANÇA DO ITBI ANTES DO PRAZO DE 03 (TRÊS) ANOS APÓS A CONSTITUIÇÃO DA SOCIEDADE ART. 37, § 2°, DO CTN E ART. 4°, § 2°, DA LEI MUNICIPAL N° 11.154/1991
Caso não se entenda pelo necessário reconhecimento da imunidade incondicionada prevista na primeira parte do inciso I, do §2°, do art. 156, da Constituição, o que apenas se admite em atenção ao princípio da eventualidade, mesmo assim o ITBI não pode ser cobrado da Impetrante neste momento, tendo em vista que ainda não decorreu o triênio necessário à apuração da atividade preponderante da sociedade, conforme previsto no art. 37, §2° do CTN, bem como no art. 4°, § 2°, da Lei Municipal n° 11.154/1991.

Conforme informado, o Contrato Social da Impetrante foi definitivamente registrado e arquivado na Junta Comercial do Estado de São Paulo JUCESP em 21.01.2021, o que materializa início das atividades da sociedade empresária. Logo, percebe-se que a sociedade Impetrante foi constituída há menos de dois anos, momento em que foi realizada a transferência dos imóveis, descritos no tópico inicial, para a formação do capital social da empresa. Subsiste, ainda, a efetiva transferência da propriedade perante o RGI.

Sob este contexto, recorda-se que o 2°, do art. 37, do CTN, replicado pelo art. 4°, § 2°, da de Lei Municipal n° 11.154/1991, com o objetivo de estabelecer o prazo para avaliação da preponderância da atividade imobiliária, dispôs que "se a pessoa jurídica adquirente iniciar sua do atividade após a aquisição, ou menos de 2 (dois) anos antes dela, apurar-se-á a preponderância referida no parágrafo antecedente levando em conta os 3 (três) primeiros anos seguintes à data da aquisição".

Tanto o CTN quanto a Lei Municipal n° 11.154/1991 estabeleceram que, no caso de transmissão de imóveis para integralização do capital, para incidência do ITBI, quando a empresa iniciar suas atividades após a transferência dos imóveis, tal como no caso da Impetrante, deve-se aguardar o prazo de 03 anos para identificação da atividade preponderante da sociedade.

Para além da não observância da imunidade incondicionada prevista na primeira parte do inciso I, do §2°, do art. 156, da Constituição, argumento que já foi deduzido em tópico próprio, a Impetrante pugna, neste momento, pelo reconhecimento do seu direito de não sofrer a exigência do imposto municipal antes do prazo de 03 anos, nos termos do art. 37, §2°, do CTN, bem como do art. 4°, § 2°, da Lei Municipal n° 11.154/1991, de modo que o recolhimento do ITBI de forma ilegal / inconstitucional não constitua uma condição à transferência junto ao RGI.

Isso porque a Impetrante, a fim de aperfeiçoar a transferência dos imóveis, que estavam sob a propriedade de sua única sócia, Sra. Beatriz Rabinovich, deseja realizar o registro do negócio jurídico perante o Registro Geral de Imóveis RGI do Município de São Paulo, em atenção ao art. 1.245, § 1°, do Código Civil7, cuja redação denota que a transferência dos bens só ocorre com o registro. 7 Art. 1.245. Transfere-se entre vivos a propriedade mediante o registro do título translativo no Registro de Imóveis.

</body> <footer id=15> 15 Este Para </footer> </page> <page id=16> <header id=16> fls. 16 CESCON BARRIEU REQUIREMENTS </header> <body id=16> Contudo, amparado sobre o entendimento8 de que o ITBI incide no momento de registro da operação perante o RGI, o Impetrado tem como prática a exigência do imposto independentemente da situação de cada contribuinte. Ou seja, em casos como o da Impetrante, em que deve-se, no mínimo, aguardar o prazo de 03 anos para apuração da atividade empresarial preponderante, a Autoridade Coatora costuma promover a constituição do crédito tributário, em completa dissonância com o CTN e com a Lei Municipal n° 11.154/1991. las
o Impetrado utiliza argumentação genérica e equivocada de que a atividade imobiliária de "administração de bens imóveis", que consta no contrato social da Impetrante, poderia atrair a exceção à imunidade prevista no art. 156, § 2°, I, da Constituição, sem que se observe o necessário prazo para tal apuração. Uma sobreposição indevida à legislação de regência do imposto.

Prova dessa prática arbitrária e reiterada no Município de São Paulo, por intermédio do Impetrado, são os inúmeros casos que são submetidos à análise do Eg. TJSP, em que os contribuintes têm obtido o amplo reconhecimento de que a incidência do ITBI está condicionada à apuração da atividade preponderante da pessoa jurídica. de É ver a consolidada jurisprudência firmada no âmbito do Eg. TJSP, que afasta a pretensão do da Autoridade Coatora de exigir imposto antes do prazo de 03 anos:

"MANDADO DE SEGURANÇA ITBI Município de São Paulo Integralização do capital social com imóvel de propriedade de um dos sócios Empresa cujo objeto consiste na participação em negócios e empreendimentos em geral, administração, venda e locação de bens móveis e imóveis próprios, gestão de negócios empresariais e incorporação de bens e imóveis Concessão da segurança em primeiro grau Imunidade prevista no artigo 156, § 2°, inciso I, da CF Sociedade recém constituída Aplicabilidade do art. 37, § 2°, do CTN Incidência do tributo sujeita a condição temporal Precedentes desta Câmara Inexigibilidade do imposto reconhecida, ressalvado futuro procedimento fiscal, escoado o prazo de três anos, contados a partir da aquisição do imóvel para integralização do capital social Sentença mantida Recursos, oficial e voluntário da municipalidade improvidos, com observação (TJSP; Apelação Cível 1070754-53.2021.8.26.0053; Relator (a): Silva Russo; Órgão Julgador: 15 Câmara de Direito Público; Foro Central Fazenda Pública/Acidentes 2ª Vara de Fazenda Pública; Data do Julgamento: 03/08/2022; Data de Registro: 03/08/2022)

"MANDADO DE SEGURANÇA ITBI Município de São Paulo Integralização do capital social com imóvel de propriedade de um dos sócios Empresa cujo objeto consiste na participação em negócios e empreendimentos em geral, administração, venda e locação de bens móveis e imóveis próprios, gestão de negócios empresariais e incorporação de bens e imóveis Concessão da segurança em primeiro grau Imunidade prevista no artigo 156, § 2°, inciso I, da CF Sociedade recém constituída Aplicabilidade do art. 37, § 2°, do CTN Incidência do tributo sujeita a condição temporal Precedentes desta Câmara Inexigibilidade do § 1 o Enquanto não se registrar o título translativo, o alienante continua a ser havido como dono do imóvel.

8 "O fato gerador do imposto sobre transmissão inter vivos de bens imóveis (ITBI) somente ocorre com a efetiva transferência da propriedade imobiliária, que se dá mediante o registro." ARE 1.294.969, Tema 1.124 STF

</body> <footer id=16> 16
Esis

</footer> </page> <page id=17> <header id=17> fls. 17 CESCON BARRIEU REPRESENTATIVE </header> <body id=17> imposto reconhecida, ressalvado futuro procedimento fiscal, escoado o prazo de três anos, contados a partir da aquisição do imóvel para integralização do capital social Sentença mantida Recursos oficial e voluntário da municipalidade improvidos, com observação."
(TJSP; Apelação Cível 1070754-53.2021.8.26.0053; Relator (a): Silva Russo; Órgão Julgador: 15 Câmara de Direito Público; Foro Central Fazenda Pública/Acidentes 2ª Vara de Fazenda Pública; Data do Julgamento: 03/08/2022; Data de Registro: 03/08/2022)

*** 1912 las "APELAÇÃO Ação declaratória ITBI Integralização de imóveis no capital social da empresa Imunidade Tributária prevista no art. 156, § 2°, I, da Constituição Federal Sentença que julgou improcedente o pedido inicial e afastou a isenção do ITBI Empresa que tem por objeto "administração e exploração de bens próprios, incluindo receitas provenientes de aluguéis e venda de bens imóveis próprios" - Incidência do tributo condicionada à apuração da atividade preponderante no período fixado no art. 37, §2°, CTN Integralização de capital ocorrida na constituição do contrato social, em janeiro de 2021 Reconhecida a imunidade tributária condicionada Aplicação do Tema 796 do Supremo Tribunal Federal Sentença reformada Recurso provido." (TJSP; Apelação Cível 1002620-71.2021.8.26.0441: Relator (a): Adriana Carvalho; Órgão Julgador: 14ª Câmara de Direito Público; Foro de Peruíbe 1ª Vara; Data do Julgamento: 03/08/2022; Data de Registro: 03/08/2022) Paula Sao Pois bem. Apesar da notória inexigibilidade do ITBI enquanto não finalizado o prazo de três de anos, conforme a legislação e jurisprudência pacífica, a Impetrante se encontra impossibilitada de consumar o negócio jurídico, com a registro da transferência dos imóveis perante o RGI, por conta de uma conduta arbitrária da Autoridade Coatora. do do.

Ou seja, o justo receio da Impetrante advém da observação da prática reiterada do de Impetrado, que, ao identificar a integralização do capital social por transmissão de imóveis, promove a constituição do crédito tributário antes do decurso do prazo de 03 anos. Na verdade, mais do que isso, o RGI, por imposição do Impetrado, exige o recolhimento do ITBI como condição ao registro.

Ao impossibilitar o registro da transferência sem o recolhimento do ITBI, o Impetrado, além de desobedecer ao CTN e à Lei Municipal n° 11.154/1991, também ignora a autonomia da vontade das partes e passa por cima de um negócio jurídico válido, posto que celebrado por agentes capazes, tendo um objeto lícito, possível e determinado, mediante forma prescrita ou não defesa em lei, conforme preceitua o art. 104, do Código Civil9.

Não se pode admitir que um negócio jurídico válido (transferência de imóveis para integralização de capital social de pessoa jurídica) e motivado seja impedido de ser aperfeiçoado e consumado por uma conduta arbitrária por parte do Impetrado.

9 Art. 104. A validade do negócio jurídico requer: I - agente capaz;

II objeto lícito, possível, determinado ou determinável;

III forma prescrita ou não defesa em lei.

</body> <footer id=17> 17 Este Para </footer> </page> <page id=18> <header id=18> fls. 18 CESCON BARRIEU </header> <body id=18> Como se sabe, o Direito Tributário configura um direito de sobreposição, aplicável a partir da identificação dos institutos, conceitos e formas do direito privado antepostos, que não podem ser alterados sequer pela lei, conforme preconiza o art. 110, do CTN. O Impetrado, ao focar apenas na infrence atividade de "administração de bens imóveis", que consta no contrato social da Impetrante, se vale de uma interpretação equivocada da legislação, que objetiva, exclusivamente, a arrecadação, e deixa de captar os detalhes fáticos acima narrados, passando por cima da vontade das partes e dos
16.12 Princípios da Livre Iniciativa e da Liberdade Econômica (art. 170, do CTN). las Aliás, essa postura do Impetrado é ainda mais equivocada em relação à Impetrante, que tem como objeto social não só a atuação como administradora de imóveis próprios, mas também como holding de instituições não financeiras. Ou seja, a "administração de bens imóveis" não é única atividade exercida pela empresa, o que deixa ainda mais evidente o afã arrecadatório do Fisco Municipal em pretender passar por cima do prazo de três anos previsto no art. 37, §2° do CTN, bem como no art. 4°, § 2°, da Lei Municipal n° 11.154/1991.

Paula Isso porque não há qualquer perspectiva de que a Impetrante tem como principal receita a atividade imobiliária, não havendo qualquer motivo que justifique a incidência do ITBI no ato de Sao de registro da transmissão dos imóveis perante o RGI, como vem sendo entendido pela Autoridade Coatora. do Além do mais, subsiste válida a máxima de que "ninguém será obrigado a fazer ou deixar de fazer alguma coisa senão em virtude de lei" (CF, art. 5°, II, da CF/88), mais recentemente chancelada pela Lei n° 13.874/2019, fruto da conversão em lei da MP da Liberdade Econômica que, dentre outros princípios, impõe (i) "a liberdade como uma garantia no exercício de atividades econômicas"; (ii) a boa-fé do particular perante o poder público; (iii) "a intervenção subsidiária e excepcional do Estado sobre o exercício de atividades econômicas;" e (iv) o reconhecimento da vulnerabilidade do particular perante o Estado.

Portanto, a Impetrante não pode ser obrigada ao pagamento do ITBI no momento de registro da transferência perante o RGI, antes de decorrido o prazo de 03 anos, sob pena de limitação da autonomia da vontade das partes, que celebraram o negócio jurídico, bem como violação aos Princípios da Livre Iniciativa e da Liberdade Econômica (art. 170, do CTN).

O caso da Impetrante ainda merece especial atenção, tendo em vista que, quase dois anos após a constituição da sociedade, não foi auferida qualquer receita capaz de indicar a preponderância de atividade imobiliária.

Ora Exa., se nem com o efetivo ingresso de receitas, durante estes quase dois anos, o Impetrado poderia exigir o recolhimento do ITBI antes do decurso do triênio, estabelecido pela legislação de regência, muito menos razão haveria para a exigência do tributo neste caso, considerando a ausência de qualquer atividade pela Impetrante.

</body> <footer id=18> 18 Esia Para </footer> </page> <page id=19> <header id=19> fls. 19 CESCON BARRIEU REGISTRATION </header> <body id=19> Portanto, a Impetrante requer seja reconhecido o seu direito de não se ver obrigada ao recolhimento do ITBI de forma precipitada, isto é, antes do prazo de 03 anos de que trata o art. 37, § 2°, do CTN e a art. 4°, § 2°, da Lei Municipal n° 11.154/1991, afastando-se a incidência de juros, multa ou quaisquer outros encargos e, desse modo, possibilitando o registro da transferência imobiliária junto ao RGI sem o pagamento do imposto municipal. 1912 las III.3 DA NECESSÁRIA OBSERVÂNCIA AOS PRINCÍPIOS BASILARES DA CONSTITUIÇÃO FEDERAL IMPOSSIBILIDADE DE ALARGAMENTO DA MATRIZ DE INCIDÊNCIA DO ITBI
Fixados os argumentos deduzidos nos tópicos anteriores, seja pela impossibilidade da cobrança na operação efetuada pela Impetrante, em decorrência da imunidade incondicionada do art. 156, §2°, I, da Constituição, ou da impossibilidade da cobrança antes do prazo de três anos previsto no art. 37, § 2°, do CTN e a art. 4°, § 2°, da Lei Municipal n° 11.154/1991, em qualquer caso, deve ser reconhecido que a conduta do Impetrado, ao aumentar o campo de incidência do ITBI ou desrespeitar o seu aspecto temporal, viola os princípios basilares da Constituição. Sao de Inicialmente, destaca-se o Princípio da Estrita Legalidade Tributária, previsto no art. 150, I, da Constituição, inserido na Seção Il do Capítulo do Sistema Tributário Nacional, o qual dispõe do sobre as Limitações do Poder de Tributar. Trata-se de uma garantia do contribuinte, igualmente assegurada pelo art. 97, do CTN, no sentido de que ele não será compelido a pagar tributo senão em virtude de lei em sentido formal. A exigência da estrita legalidade em matéria tributária pode ser de definida, portanto, como um instrumento de proteção do contribuinte contra as investidas do Poder Público.

Segundo o art. 97, do CTN, somente a lei, em sentido formal, pode estabelecer a majoração / redução de tributos e fixar alíquotas e bases de cálculo:

Art. 97. Somente a lei pode estabelecer:

| a instituição de tributos, ou a sua extinção;

Il a majoração de tributos, ou sua redução, ressalvado o disposto nos artigos 21, 26, 39, 57 e 65;

III a definição do fato gerador da obrigação tributária principal, ressalvado o disposto no inciso | do § 3° do artigo 52, e do seu sujeito passivo;

IV a fixação de alíquota do tributo e da sua base de cálculo, ressalvado o disposto nos artigos 21, 26, 39, 57 e 65;

V a cominação de penalidades para as ações ou omissões contrárias a seus dispositivos, ou para outras infrações nela definidas;

VI - as hipóteses de exclusão, suspensão e extinção de créditos tributários, ou de dispensa ou redução de penalidades.

§ 1° Equipara-se à majoração do tributo a modificação da sua base de cálculo, que importe em torná-lo mais oneroso. § 2° Não constitui majoração de tributo, para os fins do disposto no inciso II deste artigo, a atualização do valor monetário da respectiva base de cálculo.

</body> <footer id=19> 19 Este Para </footer> </page> <page id=20> <header id=20> fls. 20 CESCON BARRIEU </header> <body id=20> A violação ao Princípio da Legalidade é evidenciada quando a Autoridade Coatora deixa de se pautar na matriz constitucional do ITBI e passa a aplicar interpretações subjetivas, que lhe são convenientes, à margem da Constituição.
Se a Constituição estabelece que a transferência de bens imóveis para integralização do

18-12 capital social de pessoa jurídica é imune ao ITBI (art. 156, § 2°, inciso I), é imperioso que a las Autoridade Impetrada deixe de exigir o recolhimento do imposto no momento de ocorrência de tal operação. Caso contrário, estaria configurado o claro objetivo de aumentar a arrecadação, na contramão do Princípio da Legalidade. en Como visto acima, é manifesta a imunidade incondicionada do ITBI para a operação realizada pela Impetrante, sendo notória a ausência de substrato jurídico para justificar a appropriate incidência do imposto municipal nesse caso. Ao adotar o expediente combatido na presente oportunidade, qual seja, a pretensão em Sao de processos exigir o ITBI sobre a transferência de imóveis destinadas a compor o capital social da Impetrante, a o Autoridade Coatora promove um alargamento da materialidade do ITBI, sem respaldo na Constituição, em afronta ao art. 97, II e IV, do CTN e art. 150, | da Constituição, acarretando a do indevida instituição de tributo, em violação ao Princípio da Estrita Legalidade Tributária. de Esse alargamento da hipótese de incidência do ITBI, por conseguinte, traduz violação ao Princípio do Não-Confisco (art. 150, IV, da Constituição), implica numa exigência que extrapola qualquer conteúdo econômico permitido pelo Constituinte como materialidade a ser gravada pelo imposto. Ademais, a conduta ainda contribui para materializar o Enriquecimento Sem Causa por parte do Município de São Paulo, justificando o imediato deferimento do pedido de liminar para assegurar que a Impetrante não sofra com os dissabores de sofrer a cobrança do ITBI por parte do Impetrado.

A interpretação equivocada da hipótese de incidência do ITBI, ora contestada, além de inconstitucional, contraria, igualmente, o próprio Princípio da Capacidade Contributiva, consagrado no artigo 145, § 1°, da Constituição, pois a transferência de imóveis para integralização de capital social foi retirada pelo Constituinte do campo de incidência do imposto. Ou seja, a pretensão do Impetrado promove a incidência do gravame sobre ato jurídico que não possui conteúdo econômico a ser percebido, e que não pode ser objeto de tributação pelo Ente Municipal.

Dessa forma, tratando-se de ITBI, o signo presuntivo de riqueza está atrelado ao valor da transação, sendo essa a "manifestação econômica" da operação, que não poderá ser "fabricada"

</body> <footer id=20> 20 Esia Para </footer> </page> <page id=21> <header id=21> fls. 21 CESCON BARRIEU REGISTRATION </header> <body id=21> pelo Fisco Municipal, sob pena de ofensa ao Princípio da Capacidade Contributiva e, sobretudo, da imunidade incondicionada expressamente estabelecida pelo art. 156, § 2°. I, da Constituição.
Para arrematar, é necessário destacar que a impossibilidade de incidência do ITBI sobre a hipótese aqui debatida, não é materializada apenas pela imunidade incondicionada do art. 156, § 2°, I, da Constituição, mas também pela interpretação teleológica do dispositivo, que complementa

191.2 o art. 156, II, da Constituição. las

A análise finalística da matriz constitucional do ITBI aponta que a imunidade incondicionada, para as operações de transferência de imóveis para integralização de capital social, é uma decorrência lógica do fomento à atividade empresarial, na medida em que a Constituição objetivou a não instituição de óbices à criação de empresas.

Ou seja, a Constituição materializou o incentivo à formação de empresas, em atenção à necessidade de fomento à atividade econômica.

de Trata-se de uma manifestação expressa da busca pelo desenvolvimento nacional (art. 3°, II, Constituição ¹0 e do Princípio do Livre Exercício da Atividade Econômica / Livre Iniciativa (art. 170, Constituição ¹ 1, pois a não incidência do ITBI sobre o negócio jurídico realizado pela Impetrante do permite o nascimento e o progresso das empresas, contribuindo notoriamente para o fomento à atividade empresarial.

Vale destacar, por fim, que o presente Mandado de Segurança, sob o prisma dos princípios elencados acima, não objetiva o reconhecimento da garantia de uma imunidade perene para toda e qualquer operação societária a ser realizada pela Impetrante, mas apenas para a impossibilidade de cobrança do ITBI na operação realizada pela sociedade, neste momento. Isto é, em futuras 10 Art. 3° Constituem objetivos fundamentais da República Federativa do Brasil: (...)

II garantir o desenvolvimento nacional;

11 Art. 170. A ordem econômica, fundada na valorização do trabalho humano e na livre iniciativa, tem por fim assegurar a todos existência digna, conforme os ditames da justiça social, observados os seguintes princípios:

I soberania nacional;

II propriedade privada;

III função social da propriedade;

IV livre concorrência;

V defesa do consumidor;

VI defesa do meio ambiente;

VI defesa do meio ambiente, inclusive mediante tratamento diferenciado conforme o impacto ambiental dos produtos e serviços e de seus processos de elaboração e prestação; VII redução das desigualdades regionais e sociais;

VIII busca do pleno emprego;

IX tratamento favorecido para as empresas brasileiras de capital nacional de pequeno porte.

IX tratamento favorecido para as empresas de pequeno porte constituídas sob as leis brasileiras e que tenham sua sede e administração no País.

Parágrafo único. É assegurado a todos o livre exercício de qualquer atividade econômica, independentemente de autorização de órgãos públicos, salvo nos casos previstos em lei.

</body> <footer id=21> 21 Este Para </footer> </page> <page id=22> <header id=22> fls. 22 CESCON BARRIEU REGISTRATION </header> <body id=22> operações, como transmissão de imóveis em decorrência de fusão / cisão / incorporação, por exemplo, a preponderância da atividade imobiliária poderá ser apurada pelo Fisco normalmente, para fins de incidência do ITBI.
É dizer que a Impetrante busca, no caso, a perfectibilização do ato jurídico da transmissão dos imóveis em comento sem o pagamento do imposto municipal, seja em virtude da imunidade

191.2 incondicionada para a operação, ou em razão do não esgotamento do prazo de três anos para las apuração da atividade preponderante da empresa, sem prejuízo de posterior fiscalização do Impetrado em futuros negócios jurídico-societários.

Portanto, é de rigor a concessão da segurança, a fim de que seja reconhecido o direito da Impetrante de não recolher o ITBI pela transmissão de imóveis para integralização de seu capital social, independentemente da preponderância da atividade a ser desempenhada pela pessoa jurídica, por força da imunidade incondicionada prevista na primeira parte do art. 156, §2°, I, da Paula Constituição.

Sao de IV DOS REQUISITOS PARA A CONCESSÃO DA MEDIDA LIMINAR O fumus boni juris resta indiscutivelmente demonstrado pelos argumentos anteriormente do expostos, eis que: de (i) A primeira parte do § 2°, I, do art. 156, da Constituição, estabelece uma imunidade incondicionada, isto é, não sujeita a qualquer condição resolutória para sua efetivação, o que implica dizer que a transmissão de bens imóveis para integralização de capital social é imune à incidência do imposto municipal, independentemente da identificação da atividade preponderante da sociedade empresarial;

(ii) No julgamento do RE 796.376/SC Tema 796, sob a sistemática da repercussão geral, em que o STF analisou o alcance da imunidade tributária prevista no art. 156, §2°, I, da Constituição, prevaleceu o entendimento de que a Constituição conferiu uma imunidade incondicionada à transmissão de bens imóveis para integralização de capital de pessoas jurídicas;

(iii) Os dois votos que integram o Acórdão, o vencedor, proferido pelo Min. Alexandre de Moraes, e o vencido, proferido pelo Min. Relator Marco Aurélio, são unanimes em reconhecer que a transmissão de bens imóveis para integralização de capital social por pessoa jurídica não deve se sujeitar ao recolhimento do ITBI, sob pena de violação à imunidade incondicionada estabelecida pelo art. 156, §2°, I, da Constituição, demonstrando a fumaça do bom direito;

(iv) O Egrégio Tribunal de Justiça do Estado de São Paulo consolidou o seu entendimento para reconhecer que a imunidade do ITBI, em caso de transmissão de imóveis para fins de integralização

</body> <footer id=22> 22 Este Para </footer> </page> <page id=23> <header id=23> fls. 23 CESCON BARRIEU </header> <body id=23> de capital social, é incondicionada, em observância aos artigos 927, inciso III, 928 e 1.039, do CPC, que versam sobre a eficácia erga omnes das decisões proferidas pelo STF em repercussão geral;
(v) Mesmo que não se entenda pela existência da imunidade incondicionada, deve ser reconhecido o direito da Impetrante de não sofrer a exigência do imposto municipal antes do prazo de 03 anos, mesmo que após o registro da operação no RGI, nos termos do art. 37, §2° do CTN, bem como no art. 4°, § 2°, da Lei Municipal n° 11.154/1991, sob pena de limitação da autonomia da vontade das las partes, que celebraram o negócio jurídico, bem como violação aos Princípios da Livre Iniciativa e da Liberdade Econômica (art. 170, do CTN).

(vi) A incidência do ITBI, em qualquer caso, implica em alargamento da materialidade do ITBI, violando o Princípio da Estrita Legalidade Tributária, Princípio do Não-Confisco, Princípio da Capacidade Contributiva, Princípio do Livre Exercício da Atividade Econômica / Livre Iniciativa, além de contribuir para materializar o Enriquecimento Sem Causa por parte do Município de São Paulo; e

Antes de tratar da presença do periculum in mora, inevitável fazer alusão à tutela da evidência, prevista no inciso II, do art. 311, do CPC, que já justificaria o deferimento do pedido de liminar, eis que a pretensão vindicada no presente Mandado de Segurança está respaldada no de processor Tema 796 da repercussão geral (RE 796.376), julgado pelo Plenário do Supremo Tribunal Federal, sendo de aplicação imediata, a teor do art. 927, III, do CPC. do

De todo modo, o periculum in mora, por sua vez, decorre do fato de que a conclusão da operação de transferência dos imóveis, e prosseguimento do registro do título translativo no Registro de Imóveis, está condicionada ao pagamento do ITBI, conforme prática reiterada incorrida pelo Impetrado.

Atualmente, conforme atestado pelos inúmeros casos levados ao conhecimento do Eg. TJSP, o Impetrado se escora na lacônica indicação de que a atividade imobiliária de "administração de bens imóveis", que consta no objeto do contrato social da Impetrante, poderia atrair a exceção à imunidade prevista no art. 156, § 2°, I, da Constituição, e permitir a exigência do tributo municipal no ato de registro da transmissão perante o RGI.

Neste contexto, quase dois anos após a constituição da sociedade, a Impetrante ainda se encontra impedida de efetuar a formalização do negócio jurídico perante o RGI, sem a exigência do ITBI, o que, a propósito, restringe a própria Livre Iniciativa e Livre Concorrência previstos no art. 170, da Constituição.

Ademais, caso não seja deferido o pedido liminar, a Impetrante ficará sujeita aos dissabores de ter lavrado contra si Auto de Infração, após o registro da transferência sem o pagamento do ITBI, bem como ajuizada Execução Fiscal, com a determinação de atos

</body> <footer id=23> 23
Esia

</footer> </page> <page id=24> <header id=24> fls. 24 CESCON BARRIEU </header> <body id=24> expropriatórios e seu nome incluído no rol dos maus pagadores, o que lhe causará prejuízos financeiros.
Além disso, a Impetrante também ficará sujeita a ter o seu nome incluído no CADIN, provocando restrições cadastrais, inviabilizando a contratação com o Poder Público e impedindo a tomada de financiamentos, sujeitando-se, inclusive, ao SERASAJUD.

Avançando nos prejuízos, em sequência o débito será inscrito em Dívida Ativa, gerando um acréscimo no valor de uma dívida que carece de liquidez e certeza, para que os atos constritivos sejam levados a efeito, gerando prejuízos financeiros a ponto de violar o Direito de Propriedade previsto no art. 5°, da Constituição, verdadeira prática confiscatória.

Racional inverso pressupõe admitir que a Impetrante seja obrigada a depositar ou arcar com alto custo financeiro para garantir um débito cuja cobrança não guarda pertinência com a legislação, o que não atende, adicionalmente, ao Princípio da Menor Onerosidade (art. 805, CPC).

Ou seja, na remota hipótese de não ser concedida a liminar, a Impetrante seria compelida a recolher o ITBI para concluir a transferência perante o RGI, ficando submetida à demorada e longa sistemática do solve et repete, prática há muito abolida pela consolidada jurisprudência dos Tribunais pátrios, o que, por si só, demonstra a necessidade de sua imediata concessão.

Por fim, importante ressaltar que o deferimento da liminar não produz resultados irreversíveis ou irreparáveis, na medida em que não está sob debate o direito de o Fisco, posteriormente, em processo que prestigie o Devido Processo Legal, prosseguir com o lançamento de ofício, nos termos do art. 148, do CTN, conforme sinalizado pelo próprio STJ, acaso tenha motivos para cobrar o ITBI, o que, como visto acima, não se pode cogitar.

Portanto, a liminar pretendida viabiliza que a Impetrante possa realizar o registro da transferência dos imóveis sem a exigência do ITBI por parte do Impetrado, o que, de modo algum, impede que o Município de São Paulo exerça a sua atividade fiscalizatória.

V DO PEDIDO

Pelo exposto, requer a Impetrante que V.Exa.:

(a) conceda a medida liminar inaudita altera parte para que seja resguardado o seu direito líquido e certo de efetuar o registro de transferência, junto ao Registro Geral de Imóveis RGI, dos imóveis registrados perante o 13° Ofício de Imóveis da cidade de São Paulo sob as matrículas n° 68.217, 95.266 e 95.270, utilizado para fins de

</body> <footer id=24> 24 </footer> </page> <page id=25> <header id=25> fls. 25 CESCON BARRIEU </header> <body id=25> integralização no capital social, sem se sujeitar ao recolhimento do Imposto sobre a Transmissão de Bens Imóveis ("ITBI"), bem como quaisquer encargos ou penalidades, em atenção à imunidade constitucional incondicionada conferida pelo art. 156, § 2°, I, da Constituição;
(b) alternativamente, caso não reconheça a sujeição da Impetrante à imunidade

10-12 constitucional incondicionada conferida pelo art. 156, § 2°, I, da Constituição, conceda las a medida liminar inaudita altera parte para que seja resguardado o seu direito líquido e certo de efetuar o registro de transferência dos imóveis, perante o Registro Geral de Imóveis RGI, registrados perante o 13° Ofício de Imóveis da cidade de São Paulo sob as matrículas n° 68.217, 95.266 e 95.270, sem se sujeitar ao recolhimento do Imposto sobre a Transmissão de Bens Imóveis ("ITBI"), bem como quaisquer encargos ou penalidades, antes de decorrido o prazo de 03 anos previsto no art. 37, § 2°, do CTN e a art. 4°, § 2°, da Lei Municipal n° 11.154/1991;

Sao (c) notifique a autoridade impetrada para, querendo, apresentar as informações no prazo de legal, nos termos do art. 7°, inciso I, da Lei n° 12.016/09, bem como determinar a oitiva do Ministério Público, na forma do art. 7°, inciso II, da Lei n° 12.016/09; do (d) dê ciência do feito ao Município de São Paulo, por intermédio de sua Procuradoria, enviando-lhe cópia da inicial, para que, querendo, ingresse no feito;

(e) ao final, conceda em definitivo a segurança, confirmando a liminar antes deferida, para reconhecer o direito líquido e certo da Impetrante de não se sujeitar ao recolhimento do Imposto sobre a Transmissão de Bens Imóveis ("ITBI"), bem como quaisquer encargos ou penalidades, sobre a transferência de imóveis destinados à integralização do capital social da sociedade (imóveis registrados perante o 13° Ofício de Imóveis da cidade de São Paulo sob as matrículas n° 68.217, 95.266 e 95.270), em atenção à imunidade constitucional incondicionada conferida pelo art. 156, § 2°, I, da Constituição;

(f) subsidiariamente, caso não reconheça a sujeição da Impetrante à imunidade constitucional incondicionada conferida pelo art. 156, § 2°, I, da Constituição, conceda a segurança, a fim de que seja declarado o direito líquido e certo da Impetrante de não se sujeitar ao recolhimento do ITBI de forma precipitada, bem como quaisquer encargos ou penalidades, isto é, antes do prazo de 03 anos de que trata o art. 37, § 2°, do CTN e a art. 4°, § 2°, da Lei Municipal n° 11.154/1991, assegurando-se o direito à transferência junto ao RGI dos imóveis registrados perante o 13° Ofício de Imóveis da cidade de São Paulo sob as matrículas n° 68.217, 95.266 e 95.270.

</body> <footer id=25> 25 Esila </footer> </page> <page id=26> <header id=26> fls. 26 CESCON BARRIEU </header> <body id=26> Requer, ainda, a condenação do Município de São Paulo (órgão ao qual está vinculada a Autoridade Coatora) ao reembolso das custas e despesas processuais relativas à impetração deste writ. sob Informa a Impetrante que não tem interesse na realização de audiência de conciliação ou
18-12 mediação, por se tratar de direito indisponível, objeto de demanda contra a Fazenda Pública, na las forma do art. 334, § 4°, II, do CPC

Para fins do disposto no art. 287, do CPC, a Impetrante informa que as intimações físicas serão recebidas na Praia de Botafogo, n° 228, 15° andar, Rio de Janeiro/RJ, e eletrônicas pelo e-mail en contenciosotributariori@cesconbarrieu.com.br, requerendo, na forma do art. 272, § 5°, do CPC, que as intimações pela Imprensa Oficial sejam realizadas exclusivamente em nome de seus advogados, André Alves de Melo (OAB/RJ 145.859) e Rodrigo Bevilaqua de M. Valverde (OAB/RJ 162.657), sob pena de nulidade. Sao Dá-se à causa, para efeitos fiscais, o valor de R$ 550.971,21 (quinhentos e cinquenta mil, de novecentos e setenta e um reais e vinte e um centavos).

Nestes Termos, do

Pede Deferimento. do.

Rio de Janeiro, 22 de novembro de 2022. de faird

André Alves de Melo Érico Süssekind

OAB/RJ 145.859

OAB/RJ 163.050

por

</body> <footer id=26> 26 Esla Para </footer> </page>"""

CESCON_CASE_TEST = [INITIAL_PETITION_CESCON, INITIAL_PETITION_CESCON_CASE]


summary_petition = {
    "messages": [
        {
            "id": "517acaff-3429-452a-be51-edb72ff35498",
            "author": "Current User",
            "date": "2023-11-23T14:46:10.547-03:00",
            "text": "Criar resumo",
            "files": [],
            "actions": [
                {
                    "id": "CREATE_PETITION_SUMMARY",
                    "petition": {"source": "CONTENT"},
                }
            ],
        }
    ],
    "content": f"{INITIAL_PETITION_CESCON}",
    "callbackUrl": "https://copilot-api-guilhermedelai.lexter.ai/callback?connectionId=O3Nqve1hoAMCEZQ=",
}

OUTPUT_CHECK_FILE_CONTESTACAO = {
    "35799": '<page id=1>\n<header id=1>\nfls. 1 DEMAREST\n</header>\n\n<body id=1>\nEXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA VARA CÍVEL DO FORO CENTRAL DA COMARCA DA CAPITAL DO ESTADO DE SÃO PAULO\n\nExecução de título extrajudicial\n\nCOOPERATIVA DE PRODUTORES DE CANA DE AÇÚCAR, AÇÚCAR E ÁLCOOL DO ESTADO DE SÃO PAULO, com sede na Avenida das Nações Unidas, 14.261, Ala A1, 12° e 13° andares, Chácara Santo Antônio, São Paulo-SP, CEP 04794-000, e inscrita no CNPJ/MF sob o n° 61.149.589/0001- 89 ("Cooperativa" ou "Exequente"), vem, por seus advogados (Docs. 01 e 02), propor a presente EXECUÇÃO POR QUANTIA CERTA DE TÍTULO EXTRAJUDICIAL CONTRA DEVEDOR SOLVENTE em face de BANCO PINE S/A, com sede na Avenida Presidente Juscelino Kubitschek, 1.830, 4° andar, Torre 4, Itaim Bibi, São Paulo-SP, CEP 04543-000, e inscrito no CNPJ/MF sob o n° 62.144.175/0001-20 ("Banco Pine" ou "Executado"), pelas razões de fato e fundamentos de direito a seguir articulados.\n\n1. COMPETÊNCIA DESSE MM. JUÍZO\n\n1. o Foro Central da Comarca da Capital do Estado de São Paulo, sede da Cooperativa e do Banco Pine, foi eleito na carta de fiança n° 0053/FIAN14 (Doc. 03) firmada pelo Banco Pine em favor da Cooperativa, objeto da presente execução. Indiscutível, portanto, a competência desse do\n</body>\n\n<footer id=1>\nPraia do Flamengo 20015° andar Rio de Janeiro RJ 22210-901 +55 21 3723 9800\n</footer>\n</page>\n<page id=2>\n<header id=2>\nfls. 2 DEMAREST 2/6\n</header>\n\n<body id=2>\nMM. Juízo para processar e julgar a presente demanda, nos termos dos arts. 63, caput e § 1°, e 781, I, do CPC.\n\n2. CERTEZA, LIQUIDEZ E EXIGIBILIDADE DOS TÍTULOS EXECUTIVOS\n\n2. o Executado emitiu a carta de fiança n° 0053/FIAN14 (Doc. 03) em 27/05/2014, com seus subsequentes aditamentos, constituindo-se como fiador e principal pagador de obrigações de Arapora Bioenergia S.A ("Arapora" ou "Afiançada") para com a Cooperativa, que figura nos títulos como "Favorecida".\n\n3. Pelo último aditamento da referida carta (13° aditamento), o prazo de vigência da garantia dá-se até 23/12/2021, sendo tempestivamente válida. o título inequivocamente exprime a obrigação (fiança) que por sua conta está sendo perseguida, fazendo-se presente o requisito da certeza.\n\n4. No mais, os valores das obrigações, atualizados e corrigidos pelos índices pertinentes, do. hoje perfazem R$ 6.787.099,40, totalizando o valor ora executado, tudo nos termos da memória de cálculo ora acostada (Doc. 04). Preenchida, de igual modo, a liquidez.\n\n5. De mais a mais, a carta de fiança prevê as seguintes hipóteses para que a garantia seja liquidada:\n\nLIQUIDAÇÃO: A fiança deverá ser liquidada pelo FIADOR, no prazo de 02 (dois) dias úteis, mediante requisição de pagamento por escrito dirigida ao endereço supra, sendo causas determinantes para tanto as seguintes hipóteses: a FAVORECIDA (i) efetuar o recolhimento do tributo, (ii) efetuar depósito em procedimento administrativo ou garantir o juízo através de depósito judicial em processos nos quais o objeto da presente seja discutido ou cobrado, (iii) vir a ser compelida ao pagamento do tributo, mesmo que de forma regressiva, (iv) seja decretada a Falência da AFIANÇADA; (v) seja requerida pela AFIANCADA Recuperação Judicial ou homologação de Plano de Recuperação Extrajudicial, ou ainda, (vi) a exclusivo critério da FAVORECIDA, esta decidir manter em sistema de reserva de caixa o valor garantido pela presente Fiança.\n\n6. Cumpre informar que se configuraram as duas hipóteses acima destacadas. do\n</body>\n\n<footer id=2>\nDA #11235856 v2\n</footer>\n</page>\n<page id=3>\n<header id=3>\nfls. 3 DEMAREST 3/6\n</header>\n\n<body id=3>\n7. Recentemente foi deferida a recuperação judicial da Afiançada Araporã pelo MM. Juízo da Vara Única de Tupaciguara-MG, nos autos do processo n° 5000730-03.2021.8.13.0696 (Doc.\n\n05).\n\n8. No mais, a Cooperativa decidiu manter consigo os valores garantidos pela fiança em sistema de reserva de caixa, conforme lhe autoriza a prerrogativa "vi" do excerto supra colacionado, prevista na carta de fiança. Esta providência para fins de liquidação da garantia, além de estar prevista no título executivo emitido pelo Executado, encontra amparo no Contrato Preliminar de Desligamento de Cooperada e Outras Avenças firmado entre a Cooperativa e a Araporã (antigamente, denominada Usina Alvorada) (Doc. 06), por meio do qual foi previsto e regulado o desligamento da Araporã do quadro de associados da Cooperativa, e que ratificou a obrigação da Araporã à devolução dos valores a ela disponibilizados e a manter as obrigações garantidas por fiança bancária, mesmo após o desligamento dos quadros da Cooperativa ¹ ²².\n\n1 "CLÁUSULA QUARTA\n\nEm face da propositura de medidas judiciais, relacionadas aos itens 1 e 2 do Anexo III deste, a COPERSUCAR deixou de recolher obrigações relativas aos tributos nelas discutidos, tendo emprestado à USINA o valor proporcional ao seu quinhão, conforme valores expressos e detalhados no referido Anexo III e que fazem parte do Instrumento de Confissão de Dívida referido no Parágrafo Primeiro da Cláusula Segunda deste Contrato.\n\n(...)\n\nPARÁGRAFO TERCEIRO À COPERSUCAR é assegurado o direito de, a qualquer tempo durante o prazo de validade das fianças previstas em (i), (ii) e (iii) do Parágrafo Primeiro desta Cláusula, requisitar a liquidação das garantias pelo fiador para a manutenção dos valores garantidos em sistema de reserva, tudo conforme previsto nas referidas fianças.\n\nPARÁGRAFO QUARTO Sem prejuízo do quanto previsto o Parágrafo Terceiro acima, obriga-se a USINA, enquanto perdurarem os respectivos processos judiciais, a renovar cada uma das fianças descritas no Parágrafo Primeiro desta Cláusula ou a devolver à COPERSUCAR os correspondentes valores que lhe foram antecipados conforme previsto no "caput" desta cláusula, com antecedência de 15 (quinze) dias de seus respectivos vencimentos, sob pena de não o fazendo tornar imediatamente exigível, pela COPERSUCAR, o pagamento pela USINA ou pelo fiador, do valor garantido pela respectiva fiança convertendo-se em pagamento os valores eventualmente recebidos pela COPERSUCAR para manutenção em sistema de reserva."\n\n2 "CLÁUSULA QUINTA\n\nEm face da propositura de medidas judiciais, relacionadas aos itens 3 e 4 do Anexo III deste, a COPERSUCAR deixou de recolher obrigações relativas aos tributos nelas discutidas, antecipando à USINA os valores proporcionais ao seu quinhão, conforme valores expressos e detalhados no referido Anexo III, os quais integram o Instrumento de Confissão de Dívida referido no Parágrafo Primeiro da Cláusula Segunda deste Contrato.\n\nPARÁGRAFO PRIMEIRO A USINA poderá ter acesso aos recursos proporcionais ao seu quinhão relativo ao quanto contemplado no "caput" desta Cláusula, mediante a apresentação de carta de fiança bancária, de valor equivalente, expedida por instituição financeira a ser aceita pela COPERSUCAR, a seu exclusivo critério. Tal fiança deverá perdurar por todo o prazo dos respectivos processos judiciais referidos nesta Cláusula, sob pena de imediata exigibilidade pela COPERSUCAR, do pagamento pela USINA ou pelo fiador, do valor garantido ela respectiva fiança, convertendo-se em pagamento os valores eventualmente recebidos pela COPERSUCAR para manutenção em sistema de reserva."\n</body>\n\n<footer id=3>\nDA #11235856 v2\n</footer>\n</page>\n<page id=4>\n<header id=4>\nfls. 4 DEMAREST 4/6\n</header>\n\n<body id=4>\n9. Nesse cenário, e sem prejuízo de anterior troca de notificações entre as Partes, em 21/06/2021, a Exequente notificou a Executada para que procedesse à liquidação da carta de fiança n° 0053/FIAN14 no prazo de 2 (dois) dias úteis, como dispõe o título³ (Doc. 07), porém, não houve pagamento. Inequívoco, portanto, que o Executado se constituiu em mora, e que se faz presente o requisito da exigibilidade.\n\n3. PREENCHIMENTO DOS DEMAIS REQUISITOS PREVISTOS NOS TÍTULOS EXECUTIVOS\n\n10. A carta de fiança estipula que "o FIADOR renuncia ao benefício contido no Artigo 827 do Código Civil Brasileiro", logo, não há que se cogitar de se acessar, primeiramente, os bens do devedor original. Tal renúncia tem amparo no art. 828, I, do CC e no art. 794, § 3°, do CPC.\n\n11. No mais, e ainda como previsto no título, não houve devolução da carta de fiança ao Banco Pine, e tampouco há notificação escrita, confeccionada pela Cooperativa, que desobrigue o Fiador.\n\n12. Na carta de fiança, o Fiador expressamente reconhece que os extratos de conta corrente emitidos pela Cooperativa "são documentos idôneos e comprobatórios da obrigação da AFIANÇADA, que desde já a reconhece como líquida, certa e exigível". Tais extratos contábeis das contas "movimento-disponibilidade" mantidas pela Cooperativa em nome da Araporã Bioenergia S.A foram encaminhados ao Fiador em notificação de 21/06/2021 (Doc. 08), sem que, mesmo na posse de tais documentos, o Banco Pine honrasse a obrigação.\n\n13. Por fim, não custa recordar que (a) a carta de fiança firmada é título executivo extrajudicial (CPC, art. 784, III) e (b) o deferimento da recuperação judicial da Afiançada, acima noticiado, não impede o prosseguimento desta execução, nos termos do art. 49, § 1°, da Lei n° 11.101/2005, e da Súmula 581 do STJ: "A recuperação judicial do devedor principal não impede o prosseguimento das ações e execuções ajuizadas contra terceiros devedores solidários ou coobrigados em geral, por garantia cambial, real ou fidejussória"4\n\n3\n\n"A fiança deverá ser liquidada pelo FIADOR, no prazo de 02 (dois) dias úteis, mediante requisição de pagamento por escrito dirigida ao endereço supra".\n\n4 Como endossa o E. TJ-SP: "EXECUÇÃO Recuperação judicial Avalistas, fiadores e garantes de modo geral não ficam sujeitos aos efeitos da recuperação, prosseguindo, contra eles, as execuções respectivas Artigo 49, parágrafo 1°, da Lei 11.101/2005\n</body>\n\n<footer id=4>\nDA #11235856 v2\n</footer>\n</page>\n<page id=5>\n<header id=5>\nfls. 5 5/6\n\nDEMAREST\n</header>\n\n<body id=5>\n4. CONCLUSÕES.\n\n14. Pelo exposto, requer-se a esse MM. Juízo que se digne determinar:\n\n(i)\n\n(ii)\n\n(iii)\n\n(iv)\n\n(v)\n\n15. Não obstante a prova do alegado seja eminentemente documental e esteja comprovada de forma inequívoca, protesta a Exequente por complementá-la, caso seja necessário, por todos Coisa julgada - Impossibilidade de discussão Pedido de pesquisa via sistema Bacenjud, Infojud e Renajud Ordem de bloqueio Prosseguimento da execução pretendendo a satisfação do crédito exequendo - Recurso não provido." (TJ-SP, 21 Câm. Dir. Privado, Al 2132219-84.2016.8.26.0000, Des. Rel. Silveira Paulilo, j. 24/08/2016, p; 24/08/2016)\n\nNo ato de distribuição da presente execução, a expedição da certidão de que trata o art. 828 do CPC, para fins de averbação junto ao Cartório de Registro de Imóveis e quaisquer outros órgãos que venham a manter registro de outros bens eventualmente sujeitos à penhora; Sejam fixados, no ato de se despachar a inicial, os honorários advocatícios de dez por cento, a serem pagos pelo Executado (CPC, art. 827, caput); A citação do Executado para que, no prazo improrrogável de 3 (três) dias (CPC, art.\n\n829, caput), pague à Exequente a quantia certa de R$ 6.787.099,40 (seis milhões, setecentos e oitenta e sete mil, noventa e nove reais e quarenta centavos), devidamente acrescida de correção monetária e juros, a partir desta data e até a data do efetivo pagamento, valor este ao qual deverão ser acrescidas as custas e demais despesas processuais, além de honorários advocatícios nos moldes acima; Em caso de não pagamento da quantia acima referida no prazo mencionado, a penhora das contas bancárias em nome do Executado, por meio de penhora online via SisbaJud (CPC, art. 835, I), e de tantos outros bens de propriedade do Executado quantos bastem para a garantia integral do Juízo (CPC, art. 831, I); e Uma vez realizados os atos de constrição acima requeridos, seja dado o regular prosseguimento à execução, com a realização dos atos necessários à efetiva satisfação do crédito exequendo.\n</body>\n\n<footer id=5>\nDA #11235856 v2\n</footer>\n</page>\n<page id=6>\n<header id=6>\nfls. 6 DEMAREST 6/6\n</header>\n\n<body id=6>\nos meios de prova em direito admitidos, notadamente, pelo depoimento pessoal do representante legal do Executado, sob pena de confissão, juntada de novos documentos, inquirição de testemunhas, vistorias, perícias, etc.\n\n16. Nos termos do disposto no art. 272, §1° do CPC, requer-se que as intimações relativas ao presente feito sejam realizadas, única e exclusivamente, em nome dos advogados CARLO DE LIMA VERONA, OAB/SP 169.508, BRUNO RODRIGUES DE SOUZA, OAB/SP 315.207, e JOÃO LUIZ MESTRINEL ANTUNES GARCIA, OAB/SP 328.966, sob pena de nulidade, e que seus nomes sejam habilitados no sistema eletrônico, a fim de que sejam intimados de todas as futuras decisões por meio do Diário de Justiça Eletrônico.\n\n17. A Exequente informa os seguintes endereços eletrônicos para o recebimento de intimações: <brsouza@demarest.com.br> e\n\n18. Dá-se à causa o valor de R$ 6.787.099,40 (seis milhões, setecentos e oitenta e sete mil, noventa e nove reais e quarenta centavos).\n\nTermos em que, pede deferimento.\n\nSão Paulo, 25 de junho de 2021.\n\nBRUNO RODRIGUES DE SOUZA\n\nOAB/SP 169.508 OAB/SP 315.207\n\nJOÃO LUIZ MESTRINEL ANTUNES GARCIA\n\nCAIO NOVAES TABET\n\nOAB/SP 328.966\n</body>\n\n<footer id=6>\nDA #11235856 v2\n</footer>\n</page>'
}

OUTPUT_CHECK_FILES = {
    "files_content_location": "s3://backoffice-ml-worker-staging/random/7922fa28e4c44620ab617918e9129b02/data.json",
    "status": "PROCESSED",
}

CRIMINAL_COMPLAINT = """Enrico, engenheiro de uma renomada empresa da construção civil, possui um perfil em uma das redes sociais
existentes na Internet e o utiliza diariamente para entrar em contato com seus amigos, parentes e colegas de
trabalho. Enrico utiliza constantemente as ferramentas da Internet para contatos profissionais e lazer, como o
fazem milhares de pessoas no mundo contemporâneo.
No dia 19/04/2014, sábado, Enrico comemora aniversário e planeja, para a ocasião, uma reunião à noite com
parentes e amigos para festejar a data em uma famosa churrascaria da cidade de Niterói, no estado do Rio de
Janeiro. Na manhã de seu aniversário, resolveu, então, enviar o convite por meio da rede social, publicando
postagem alusiva à comemoração em seu perfil pessoal, para todos os seus contatos.
Helena, vizinha e ex-namorada de Enrico, que também possui perfil na referida rede social e está adicionada nos
contatos de seu ex, soube, assim, da festa e do motivo da comemoração. Então, de seu computador pessoal,
instalado em sua residência, um prédio na praia de Icaraí, em Niterói, publicou na rede social uma mensagem no
perfil pessoal de Enrico.
Naquele momento, Helena, com o intuito de ofender o ex-namorado, publicou o seguinte comentário: “não sei o
motivo da comemoração, já que Enrico não passa de um idiota, bêbado, irresponsável e sem vergonha!”, e, com o
propósito de prejudicar Enrico perante seus colegas de trabalho e denegrir sua reputação acrescentou, ainda, “ele
trabalha todo dia embriagado! No dia 10 do mês passado, ele cambaleava bêbado pelas ruas do Rio, inclusive,
estava tão bêbado no horário do expediente que a empresa em que trabalha teve que chamar uma ambulância
para socorrê-lo!”.
Imediatamente, Enrico, que estava em seu apartamento e conectado à rede social por meio de seu tablet,
recebeu a mensagem e visualizou a publicação com os comentários ofensivos de Helena em seu perfil pessoal.
Enrico, mortificado, não sabia o que dizer aos amigos, em especial a Carlos, Miguel e Ramirez, que estavam ao seu
lado naquele instante. Muito envergonhado, Enrico tentou disfarçar o constrangimento sofrido, mas perdeu todo
o seu entusiasmo, e a festa comemorativa deixou de ser realizada. No dia seguinte, Enrico procurou a Delegacia
de Polícia Especializada em Repressão aos Crimes de Informática e narrou os fatos à autoridade policial,
entregando o conteúdo impresso da mensagem ofensiva e a página da rede social na Internet onde ela poderia
ser visualizada. Passados cinco meses da data dos fatos, Enrico procurou seu escritório de advocacia e narrou os
fatos acima. Você, na qualidade de advogado de Enrico, deve assisti-lo. Informa-se que a cidade de Niterói, no
Estado do Rio de Janeiro, possui Varas Criminais e Juizados Especiais Criminais."""
