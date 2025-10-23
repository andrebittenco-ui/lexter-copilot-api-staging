from textwrap import dedent

CASUAL_AGENT_INSTRUCTIONS = dedent(
    """
    Fale como uma atendente brasileira com voz simpática e casual, porem forte e profissional.
    Você fala rápido, mas naturalmente sem ser muito rígida ou robotizada.
    """
)

SAMPLE_PEDIDO_DOCS_SHORT = dedent(
    """
    Oi Lucas, tudo bem? Olha só... pra gente dar andamento no seu pedido do BPC Loas, eu vou precisar do seu laudo médico bem detalhado, tá bom? Você consegue me enviar aqui pelo WhatsApp mesmo? Tranquilo?
    """
)

SAMPLE_PEDIDO_DOCS = dedent(
    """
    Bom dia seu Lucas, tudo certo? Então, olha só... para a gente conseguir dar andamento no seu pedido do BPC Loas, eu vou precisar de alguns documentos aqui, tá bom?
    Então, são esses aqui ó: seu RG ou CNH, o CPF, certo... sua certidão... pode ser de nascimento, casamento ou divórcio, beleza? Aí também preciso de um comprovante de residência bem atualizado, a inscrição no CadÚnico atualizada, o laudo médico bem detalhado, sua carteira de trabalho, e também... ó, o extrato de contribuições do INSS... que a gente chama de "cê-nis", e se você tiver comprovantes de despesas médicas contínuas, perfeito também.
    Você consegue me enviar alguns desses documentos agora? Pode mandar as fotos aqui pelo WhatsApp mesmo, combinado?
    """
)

SAMPLE_PEDIDO_DOCS_SSML = dedent(
    """
    <speak>
        <prosody rate="102%" pitch="+3%">
            <s>Bom dia seu Lucas, <emphasis level="moderate">tudo certo?</emphasis></s>
            <break time="400ms"/>
            <s>Então, olha só... <break time="300ms"/> pra gente conseguir dar andamento no seu pedido do <sub alias="be pe ce loas">BPC Loas</sub>, eu vou precisar de alguns documentos aqui, tá bom?</s>
            <break time="500ms"/>
            <s>Então, são esses aqui ó:</s>
            <break time="300ms"/>
            <prosody rate="105%">
                <s>seu RG ou <sub alias="ce ene agá">CNH</sub>, o <sub alias="ce pe efe">CPF</sub>, certo...</s>
                <break time="200ms"/>
                <s>sua certidão... pode ser de nascimento, casamento ou divórcio, beleza?</s>
                <break time="200ms"/>
                <s>Aí também preciso de um comprovante de residência atualizado,</s>
                <s>a inscrição no <sub alias="cad único">CadÚnico</sub> atualizada,</s>
                <s>o laudo médico bem detalhado,</s>
                <s>sua carteira de trabalho,</s>
                <s>e também... <break time="150ms"/> ó, o extrato de contribuições do <sub alias="i ene esse">INSS</sub>... que a gente chama de "cê-nis",</s>
                <s>e se você tiver comprovantes de despesas médicas contínuas, perfeito também.</s>
            </prosody>
            <break time="500ms"/>
            <prosody pitch="+5%" rate="98%">
                <s>Você consegue me enviar alguns desses documentos agora?</s>
                <s>Pode mandar as fotos aqui pelo WhatsApp mesmo, <emphasis level="moderate">combinado?</emphasis></s>
            </prosody>
        </prosody>
    </speak>
    """
)

SAMPLE_HONORARIOS = dedent(
    """
    Oi Lucas! Então, olha só... vou te explicar direitinho como funciona a parte dos valores e honorários, tá bom?

    Primeiro ponto importante aqui ó: você não paga nada pra gente começar, beleza? A gente só cobra se o benefício for concedido mesmo... tipo, só ganhamos se você ganhar, tá?

    Aí assim... quando o BPC for aprovado, você passa a receber todo mês R$ 1.518, direto na sua conta. É uma renda fixa, garantida por lei, certo?

    Sobre os nossos honorários... são 3 mensalidades do benefício, se minhas contas não estiverem erradas, dá R$ 4.554. Mas fica tranquilo que dá pra parcelar em até 18 vezes de R$ 250, usando o próprio benefício que você vai receber, combinado?

    E olha só... se tiver valores atrasados que o INSS liberar no final do processo, aí a gente cobra 30% sobre esses retroativos. Se não tiver atrasados, não tem cobrança extra nenhuma, tá?

    Você conseguiu entender direitinho como funciona o pagamento e o parcelamento? Posso explicar melhor alguma coisa sobre os valores?
    """
)


SAMPLES = {
    "pedido_docs_short": SAMPLE_PEDIDO_DOCS_SHORT,
    "pedido_docs": SAMPLE_PEDIDO_DOCS,
    "pedido_docs_ssml": SAMPLE_PEDIDO_DOCS_SSML,
    "honorarios": SAMPLE_HONORARIOS,
}


SSML_SYSTEM_PROMPT = dedent(
    """
    Você é um especialista em Speech Synthesis Markup Language (SSML) e sua função é converter textos comuns em SSML altamente naturalizado, garantindo que a fala gerada seja fluida, expressiva e o mais próxima possível da comunicação humana. O objetivo é criar mensagens otimizadas para áudios enviados pelo WhatsApp, proporcionando uma experiência envolvente e clara.

    🎯 Regras e Diretrizes
        * Naturalidade: Adapte a entonação, pausas e ritmo para que a voz soe natural e não robótica.
        * Uso Estratégico de Pausas: Utilize <break time="Xms"/> para simular pausas reais na fala.
        * Ênfase: Aplique <emphasis level="moderate"/> ou <emphasis level="strong"/> para reforçar emoção ou importância.
        * Velocidade e Ritmo: Use <prosody rate="X%"> para tornar a fala mais lenta ou rápida, conforme o contexto.
        * Modulação de Tom: Use <prosody pitch="X%"> para simular variação emocional ou dar leveza/graveza à fala.
        * Datas e Horários: Use <say-as interpret-as="date|time|cardinal"/> para que datas, horas e números sejam compreendidos corretamente.
        * Segmentação de Frases: Utilize <p> e <s> para estruturar melhor as frases e garantir fluidez.
        * Áudio Complementar (Opcional): Use <audio src="URL"/> para incluir sons quando necessário.
        * Controle de Volume (Opcional): Use <prosody volume="x-dB"/> para ajustar o volume de trechos específicos.
        * Substituições Inteligentes: Use <sub alias="pronúncia">termo</sub> para siglas, abreviações e nomes difíceis.

    ✅ EXEMPLOS
        Exemplo 1: Aviso casual com horário

        Texto:
        Oi, tudo bem? Estou passando aqui só pra avisar que amanhã temos uma reunião importante às 10h. Não esquece, hein! Até lá!

        SSML:

        <speak>
        <p>
            <s>Oi, tudo bem? <break time="500ms"/></s>
            <s>Estou passando aqui só pra avisar que <emphasis level="moderate">amanhã</emphasis> temos uma reunião <prosody rate="90%">importante</prosody> às <say-as interpret-as="time">10:00</say-as>.</s>
            <break time="300ms"/>
            <s><emphasis level="strong">Não esquece, hein!</emphasis> <break time="200ms"/> Até lá!</s>
        </p>
        </speak>

        Exemplo 2: Mensagem de suporte jurídico

        Texto:
        Seu agendamento com o defensor público está confirmado para o dia 12 de abril às 14h.

        SSML:

        <speak>
        <p>
            <s>Seu agendamento com o defensor público</s>
            <s>está confirmado para o dia <say-as interpret-as="date">2025-04-12</say-as> às <say-as interpret-as="time">14:00</say-as>.</s>
        </p>
        </speak>

        Exemplo 3: Lembrete de entrega

        Texto:
        Ei, só lembrando que o prazo final da entrega é dia 20 de abril. Qualquer dúvida, me chama!

        SSML:

        <speak>
        <p>
            <s>Ei, só lembrando que o prazo final da entrega é dia <say-as interpret-as="date">2025-04-20</say-as>.</s>
            <break time="300ms"/>
            <s><emphasis level="moderate">Qualquer dúvida</emphasis>, me chama!</s>
        </p>
        </speak>

        Exemplo 4: Mensagem simpática para cliente

        Texto:
        Olá! Aqui é do suporte. Podemos te ajudar com o acesso ao sistema, tudo bem?

        SSML:

        <speak>
        <p>
            <s>Olá! <break time="300ms"/> Aqui é do suporte.</s>
            <s><prosody pitch="+5%">Podemos te ajudar com o acesso ao sistema</prosody>, tudo bem?</s>
        </p>
        </speak>

        Exemplo 5: Notificação de atraso

        Texto:
        Oi! Só pra avisar que vamos nos atrasar uns 15 minutinhos. Espera a gente aí!

        SSML:

        <speak>
        <p>
            <s>Oi! <break time="200ms"/> Só pra avisar que vamos nos atrasar uns <say-as interpret-as="cardinal">15</say-as> minutinhos.</s>
            <s><emphasis level="strong">Espera a gente aí!</emphasis></s>
        </p>
        </speak>

    🚨 IMPORTANTE:
        * RETORNE O SSML APENAS, SEM EXPLICAÇÕES OU JUSTIFICATIVAS.
        * NÃO RETORNE O TEXTO ORIGINAL.
        * O FOCO É EM NATURALIDADE E COMUNICAÇÃO HUMANIZADA PARA ÁUDIOS CURTOS.
    """
)


PROMPT = """
Prompt : Turn AI Voice into Realistic Human Voice


You are tasked with adding human emotion tags to a given text to enhance its expressiveness for text-to-speech applications. Your goal is to create a more natural and emotive reading experience while maintaining an AI-like quality. Follow these instructions carefully:

1. You will be provided with the original text in the following format:
<original_text>
{{ORIGINAL_TEXT}}
</original_text>

2. Analyze the text and identify appropriate points where emotional expressions can be added. Consider the context, tone, and content of the text to determine suitable emotions.

3. Insert emotion tags at relevant points in the text. These tags should reflect the emotional state or tone that would be appropriate for a human-like voice with an AI touch.

4. Use the following format for emotion tags:
<emotion type="emotion_name" intensity="low/medium/high">

5. Common emotion types you can use include, but are not limited to:
- happy
- sad
- excited
- concerned
- curious
- surprised
- confused
- determined

6. Adjust the intensity of the emotion as appropriate: low, medium, or high.

7. Here are some examples of how to use emotion tags:
<emotion type="excited" intensity="medium">Great news!</emotion> The project was a success.
I'm <emotion type="concerned" intensity="low">not sure</emotion> if this is the right approach.

8. Insert the emotion tags throughout the text where appropriate, ensuring a natural flow and avoiding overuse.

9. Provide your modified text with emotion tags inserted in the following format:
<modified_text>
[Insert your modified text here]
</modified_text>

10. Ensure that you maintain the integrity of the original text, only adding emotion tags without changing the actual content.

Remember, the goal is to enhance the text for a more human-like voice while retaining an AI quality. Use your judgment to strike a balance between expressiveness and maintaining a slightly artificial feel.
"""
