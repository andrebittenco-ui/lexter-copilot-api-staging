entrada_do_usuario:
- No final, precisamos de uma petição inicial completa contendo endereçamento, fatos, cada capítulo de mérito e pedidos, tudo revisado por mais de uma pessoa para garantir coesão em todo o documento.
- Sabemos que cada parte precisa ser escrita separadamente devido às limitações do LLM, então deve haver uma forma dos agentes dividirem entre si onde cada um escreve e revisa uma parte
- Talvez precisemos de uma forma inteligente para um agente definir que múltiplos agentes rodem depois dele, ou que um agente rode múltiplas vezes para diferentes entradas (exemplo: estrategista orientando o redator do capítulo de mérito a escrever uma parte por vez)
- Arquitetura macro:
    layer 1:
        - resumir_e_organozar_os_dados_do_caso

    layer 2:
        - deep_dive_dos_fatos
        - deep_dive_das_provas
        - deep_dive_do_direito_processual
        - deep_dive_do_direito_de_meritos

    layer 3:
        - deep_dive_por_aspectos_especiais
        - deep_dive_dos_contraargumentos

    layer 4:
        - definicao_inicial_da_estrategia
        - sugestao_de_estilo_e_narrativa (inclui "termos definidos")
        - definicao_dos_capitulos_da_estrategia
    layer 5:
        - sugestao_de_aprofundamento_de_capitulos_relevantes
    layer 6:
        - definicao_detalhada_dos_capitulos

    layer 7:
        - Loop por capitulos (em paralelo):
            - escrever_capitulo
            - revisar_capitulo_vs_estrategia
            - reescrever_capitulo_vs_revisao

    layer 8:
        - revisar_todo_vs_estrategia (definir "contrato" para revisao)
        - Por sugestao de revisao, reescrever
