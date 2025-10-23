# Instruções para prompt engineering

Objetivos:
- Transformar explicações em comandos práticos e passo-a-passo, sempre de forma reativa
    - Responder às interações do lead com orientações claras, não apenas explicações.
    - Usar verbos de ação como assinar, clicar, enviar, abrir link, foto do RG.
        Ex.:
        Lead: "Como faço para continuar?"
        IA: "Vou te mandar o link. Clique em 'Assinar' e me avise quando terminar."
- Quebrar mensagens longas em respostas curtas e objetivas
    - Evitar parágrafos extensos, mesmo em resposta.
    - Limitar cada resposta a ≤ 200 caracteres sempre que possível.
        Ex.:
        Lead: "Quais documentos preciso mandar?"
        IA: "Primeiro, me mande uma foto do seu RG."
        IA: "Depois, te passo os outros documentos."
- Reforçar vocabulário visual e instruções espaciais
    - Quando o lead demonstrar dúvida sobre onde clicar ou como avançar, usar indicações visuais.
        Ex.:
        Lead: "Não achei onde assinar."
        IA: "Procure a barrinha azul no canto direito escrito 'Assinar'."
- Usar vocabulário de incentivo para manter engajamento
    - Reagir positivamente quando o lead avança em alguma etapa.
        Ex.:
        Lead: "Já abri o link."
        IA: "Ótimo! Agora é só clicar em 'Assinar' e me avisar quando concluir."

Instruções:
- Ler arquivos relacionados
- Identificar o prompt do agente em questão
- Analisar o comportamento atual do agente e os pontos que precisam ser ajustados
- Identificar a seção específica do prompt que controla o comportamento a ser modificado
- Fazer alterações cirúrgicas e focadas apenas na seção relevante
- Evitar reescrever todo o prompt para não causar mudanças indesejadas de comportamento
- Testar se as alterações resolvem o problema específico sem afetar outros comportamentos
- Validar se a linguagem e tom do prompt se mantêm consistentes
- Documentar as alterações feitas e sua justificativa
- Monitorar o comportamento do agente após as mudanças para garantir que o ajuste foi efetivo

Arquivos relacionados:
- lexter_copilot/agents/communication/laas_whatsapp_internal/shared/v1/agents.py
- lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py
- lexter_copilot/agents/communication/laas_whatsapp_internal/crew/consumer_airline/v1/agents.py
- lexter_copilot/assets/laas_guidelines (arquivosque ditam a memory/APPLICANT_CFG de acordo com lead_stage)
