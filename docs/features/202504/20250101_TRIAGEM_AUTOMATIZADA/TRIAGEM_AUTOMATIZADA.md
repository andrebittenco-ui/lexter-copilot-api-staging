## Triagem Automatizada

Contexto:

- Time do Jean, em duas semanas, vai focar mais nas etapas de `Instrucao de caso adminsitrativo` e nao vai conseguir mais pegar casos durante `Triagem`

Exemplo de conversa atual:
1. Cliente: Oi
2. Lia: Oi
3. ... Perguntas e respostas parciais
4. Lia: Vou encaminhar para um advogado
   OU
5. Lia: Ok, nao se encaixa, boa tarde (Desqualifica)

Como melhorar para os casos parciais?
E pensando tambem nas coletas de informacoes para `Em fechamento comercial`

Opção:
- Apos etapa 4, ao invez de encaminhar para advogado, a Lia manda uma ultima mensagem do roteiro do agente de Triagem que eh `Voce parece possuir todos os requisitos, quer dar entrada no BPC?`
    - Se positivo, a Lia considerou o lead qualificado:
        - Muda status para `Em fechamento comercial`
        - Se tiver agente de `Em fechamento comercial`, ele ja vai ser quem responde
- Se viu que nao eh qualificado a qualquer momento, a Lia Abandona o lead
    - Muda status para `Abandonado`
- A qualquer momento a Lia pode querer escalar para humano se assim o cliente pediu ou caiu em uma situacao que ela nao consegue resolver
    - Human in the loop com smartReply
    - Human poder reativar o agente (de Triagem)
