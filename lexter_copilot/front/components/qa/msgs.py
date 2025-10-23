CHAT_ANALYSIS_HELP_MSG = """
            Esta tela permite analisar em detalhes as conversas do WhatsApp, seguindo um fluxo de 3 etapas:

            ### 1. Geração do Dataset
            - Selecione um período de datas
            - Clique em "Atualizar Dataset" para buscar as mensagens mais recentes
            - Os dados são salvos localmente para análises futuras

            ### 2. Filtragem do Dataset Carregado
            - Filtre o dataset por:
                - Período específico dentro do dataset gerado
                - Quantidade total de mensagens por chat
                - Quantidade de mensagens do escritório
            - Os filtros são aplicados em tempo real no dataset local

            ### 3. Análise Individual dos Chats
            - Visualize métricas e gráficos agregados dos chats filtrados
            - Selecione chats específicos para análise detalhada
            - Navegue entre os chats usando os botões de navegação

            Os dados são atualizados apenas quando você clica em "Atualizar Dataset".
            Caso contrário, as análises são feitas no dataset local já existente.
        """


UPDATE_BUTTON_HELP_MSG = """
            Este botão atualiza o dataset local com as mensagens mais recentes do período selecionado.

            Por padrão, o dashboard mostra os dados da última atualização realizada.
            Para ver mensagens mais recentes, é necessário clicar neste botão.
            """


ANALYTICS_HELP_MSGS = {
    "chats_by_day": """
                Este gráfico mostra a quantidade de chats iniciados por dia.

                - O eixo X mostra as datas
                - O eixo Y mostra o número de chats iniciados naquele dia
                - Ajuda a identificar padrões de volume de chats ao longo do tempo
                """,
    "chats_by_hour": """
                Este gráfico mostra a distribuição de chats iniciados por hora do dia.

                - O eixo X mostra as horas do dia (0-23)
                - O eixo Y mostra o número de chats iniciados naquela hora
                - Ajuda a identificar os horários de pico de início de conversas
                """,
    "applicant_response_time": """
                Este gráfico mostra quanto tempo, em mediana, cada solicitante leva para responder em um chat.

                - O eixo X mostra diferentes faixas de tempo de resposta
                - O eixo Y mostra quantos chats têm aquele tempo mediano de resposta
                - Ajuda a identificar padrões típicos de tempo de resposta dos solicitantes
            """,
    "messages_per_chat": """
                Este gráfico mostra a distribuição do número total de mensagens em cada chat.

                - O eixo X agrupa os chats por quantidade de mensagens
                - O eixo Y mostra quantos chats existem em cada grupo
                - Útil para identificar se os chats tendem a ser curtos ou longos
            """,
    "message_sequence": """
                Este gráfico analisa o padrão de sequência das mensagens por tipo de remetente.

                - 'Nova Sequência' significa primeira mensagem após outro remetente
                - 'Mensagem Consecutiva' significa mensagens seguidas do mesmo remetente
                - Ajuda a entender o padrão de diálogo entre os participantes
                - Os percentuais mostram a proporção de cada tipo de sequência por remetente
            """,
    "consecutive_response_time": """
                Este gráfico analisa o tempo entre mensagens consecutivas enviadas pelo mesmo `Aplicante`.

                - Mostra quanto tempo o `Aplicante` leva entre enviar uma mensagem e outra
                - Útil para identificar se `Aplicantes` tendem a enviar mensagens em rajada ou espaçadas
                - Os percentuais mostram a proporção de cada faixa de tempo
                - A mediana é mostrada abaixo do gráfico para referência
            """,
    "audio_usage": """
            Estas métricas analisam o uso de mensagens de áudio pelos `Aplicantes` nos chats.

            - Total de Chats com Áudio: número de chats onde o `Aplicante` enviou pelo menos uma mensagem de áudio
            - Porcentagem: proporção de chats que receberam áudios em relação ao total de chats
            - Importante para:
                - Entender a preferência dos `Aplicantes` por comunicação via áudio vs texto
                - Identificar a necessidade de transcrição de áudios
                - Avaliar o impacto no tempo de resposta do escritório
        """,
    "audio_details": """
            Análise detalhada das mensagens de áudio enviadas pelos `Aplicantes`.

            - Total de Mensagens de Áudio: quantidade de áudios enviados, com percentual em relação ao total de mensagens dos `Aplicantes`
            - Áudios Encaminhados: quantidade de áudios que foram repassados de outras conversas, com percentual em relação ao total de áudios

            Estas métricas ajudam a:
            - Avaliar a preferência dos `Aplicantes` por comunicação via áudio
            - Identificar padrões de reuso de mensagens de áudio
            - Dimensionar necessidades de transcrição e processamento de áudio
        """,
}


TICKET_ANALYTICS_HELP_MSGS = {
    "main": """
                Esta tela ajuda você a explorar e entender os tickets do WhatsApp de forma organizada.

                Primeiro, você verá o status do dataset - ele mantém dados desde 20/01/2025 até hoje e
                se atualiza automaticamente. Se precisar forçar uma atualização, basta clicar no botão.

                Em seguida, você pode refinar sua análise usando diversos filtros. Por exemplo,
                focar em tickets de um escritório específico, ver apenas conversas com áudio,
                ou encontrar mensagens com termos específicos usando expressões regulares.

                Por fim, você terá acesso a análises detalhadas que mostram padrões importantes:
                como os tickets se distribuem no tempo, quanto tempo leva cada resposta,
                como é o fluxo de comunicação entre solicitantes e escritório. Você também
                pode baixar todos os dados em CSV para análises personalizadas.
            """,
    "tickets_by_day": """
                Este gráfico mostra como os tickets se distribuem ao longo dos dias.

                - As cores diferentes indicam os status/etapas dos tickets
                - Os números mostram a quantidade e porcentagem de cada status/etapa por dia
                - Ajuda a identificar tendências e padrões de volume ao longo do tempo
            """,
    "tickets_by_hour": """
                Este gráfico mostra os horários em que os tickets são mais frequentes.

                - Cada barra representa uma hora do dia (0-23)
                - Os números mostram a quantidade e porcentagem de tickets em cada hora
                - Ajuda a identificar os horários de maior movimento
            """,
    "applicant_response_time": """
                Este gráfico analisa o tempo que os `Aplicantes` levam para responder.

                - Agrupa os tickets por faixas de tempo de resposta
                - Os números mostram quantidade e porcentagem de tickets em cada faixa
                - Ajuda a entender o padrão de interação dos `Aplicantes`
            """,
    "messages_per_ticket": """
                Este gráfico mostra se os tickets tendem a ser curtos ou longos.

                - Agrupa os tickets por quantidade total de mensagens
                - As cores indicam a etapa final de cada ticket
                - Os números mostram quantidade e porcentagem em cada grupo
            """,
    "message_sequence": """
                Este gráfico analisa o ritmo da conversa entre os participantes.

                - Compara mensagens isoladas vs sequências de mensagens
                - Separado por tipo de remetente (`Aplicante` ou Escritório)
                - Os números mostram quantidade e porcentagem de cada padrão
            """,
    "consecutive_response_time": """
                Este gráfico mostra o ritmo de digitação dos `Aplicantes`.

                - Analisa o tempo entre mensagens consecutivas
                - Ajuda a identificar se as mensagens vêm em rajada ou espaçadas
                - A mediana dá uma referência do padrão típico
            """,
    "audio_usage": """
                Este gráfico compara tickets com e sem mensagens de áudio.

                - Mostra a proporção de tickets que usam áudio
                - As cores indicam a etapa final de cada grupo
                - Importante para avaliar necessidade de transcrição
            """,
    "audio_details": """
                Aqui você vê detalhes sobre o uso de áudio nos tickets.

                - Quantidade de áudios vs mensagens de texto
                - Proporção de áudios encaminhados
                - Ajuda a planejar recursos de processamento de áudio
            """,
}


TEST_TAG_HELP_MSG = """
            Esta tela permite testar e refinar tags em conversas do WhatsApp:

            ### 1. Seleção de Dados
            - Selecione um período de datas
            - Filtre as conversas conforme necessário
            - Escolha quantas conversas deseja testar

            ### 2. Execução do Teste
            - Clique em "Testar Descrição Atual"
            - O sistema irá analisar as conversas selecionadas
            - O custo estimado é mostrado antes da execução

            ### 3. Análise dos Resultados
            - Veja quais conversas foram marcadas com a tag
            - Analise os resultados para refinar a descrição da tag
            - Faça ajustes conforme necessário

            Os testes são executados apenas nas conversas selecionadas e
            não afetam a base de dados original.
        """
