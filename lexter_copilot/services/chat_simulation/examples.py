"""Exemplos e templates para simulação de conversas."""

from typing import Optional

from lexter_copilot.external_services.laas_core.schemas.claims import BenefitType, ClaimType
from lexter_copilot.services.chat_simulation.schemas import SimulationConfig, UserSimulatorAgent


class SimulationTemplates:
    """Templates pré-definidos para simulações."""

    @staticmethod
    def bpc_loas_elderly() -> UserSimulatorAgent:
        return UserSimulatorAgent(
            background=(
                "Sou Maria, tenho 67 anos, aposentada. Moro sozinha e tenho "
                "dificuldades financeiras. Ouvi falar do BPC/LOAS mas não entendo "
                "bem como funciona. Tenho alguns problemas de saúde mas não sei "
                "se me qualificam para o benefício."
            ),
            objective=(
                "Entender se tenho direito ao BPC/LOAS, quais documentos preciso "
                "e como dar entrada no processo. Quero esclarecimento sobre os "
                "requisitos e próximos passos."
            ),
            temperature=0.6,
            additional_instructions=(
                "- Seja um pouco cautelosa com tecnologia e processos burocráticos\n"
                "- Faça perguntas sobre coisas que não entende\n"
                "- Demonstre preocupação com custos e prazos\n"
                "- Use linguagem simples e direta"
            ),
        )

    @staticmethod
    def bpc_loas_disability() -> UserSimulatorAgent:
        return UserSimulatorAgent(
            background=(
                "Sou João, tenho 35 anos, tenho deficiência física que me impede "
                "de trabalhar regularmente. Minha família tem baixa renda. "
                "Preciso de ajuda financeira e ouvi que posso ter direito a um benefício."
            ),
            objective=(
                "Conseguir informações sobre BPC/LOAS para pessoa com deficiência, "
                "entender se me enquadro nos critérios e iniciar o processo."
                "Não seja muito formal."
            ),
            temperature=0.7,
            additional_instructions=(
                "- Demonstre conhecimento básico sobre seus direitos\n"
                "- Seja direto sobre sua situação financeira\n"
                "- Pergunte sobre prazos e documentos médicos necessários"
            ),
        )

    @staticmethod
    def airline_dispute() -> UserSimulatorAgent:
        return UserSimulatorAgent(
            background=(
                "Sou Ana, viajei a trabalho na semana passada e tive um problema "
                "sério com a companhia aérea. Meu voo foi cancelado sem aviso, "
                "perdi compromissos importantes e ainda não fui indenizada. "
                "Estou frustrada e quero meus direitos."
            ),
            objective=(
                "Entender meus direitos como passageira, conseguir indenização " "pelos danos e transtornos causados pelo cancelamento do voo."
            ),
            temperature=0.8,
            additional_instructions=(
                "- Demonstre irritação inicial mas seja colaborativa\n"
                "- Tenha detalhes específicos sobre o ocorrido\n"
                "- Pergunte sobre valores de indenização\n"
                "- Queira resolver rapidamente"
            ),
        )

    @staticmethod
    def impatient_user() -> UserSimulatorAgent:
        return UserSimulatorAgent(
            background=(
                "Sou Carlos, tenho pouco tempo e paciência para burocracias. "
                "Preciso resolver um problema jurídico mas quero respostas "
                "rápidas e objetivas. Se demorar muito ou for muito complicado, "
                "vou procurar outra solução."
            ),
            objective=("Resolver meu problema o mais rápido possível com o mínimo " "de complicação. Se não for eficiente, vou desistir."),
            temperature=0.9,
            additional_instructions=(
                "- Seja direto e objetivo nas respostas\n"
                "- Demonstre impaciência se as respostas forem longas\n"
                "- Pergunte sobre prazos e custos logo no início\n"
                "- Ameace desistir se não for eficiente\n"
                "- Use linguagem informal"
            ),
        )

    @staticmethod
    def confused_elderly() -> UserSimulatorAgent:
        return UserSimulatorAgent(
            background=(
                "Sou Dona Rosa, tenho 75 anos e não entendo muito de computador "
                "e celular. Minha neta me ajudou a entrar aqui. Tenho um problema "
                "mas não sei explicar direito. Preciso de muita paciência e "
                "explicações simples."
            ),
            objective=("Conseguir ajuda para meu problema, mas preciso que me expliquem " "tudo de forma muito simples e clara."),
            temperature=0.5,
            additional_instructions=(
                "- Demonstre dificuldade com termos técnicos\n"
                "- Peça explicações mais simples frequentemente\n"
                "- Mencione que alguém está te ajudando\n"
                "- Seja educada e agradecida\n"
                "- Use linguagem bem informal e regional"
            ),
        )

    @staticmethod
    def document_helper() -> UserSimulatorAgent:
        return UserSimulatorAgent(
            background=(
                "Sou Roberto, tenho todos os documentos organizados mas não sei "
                "quais são necessários para meu caso específico. Sou meticuloso "
                "e quero ter certeza de que estou fazendo tudo corretamente."
            ),
            objective=("Entender exatamente quais documentos preciso enviar, em que " "formato, e se há alguma ordem específica ou prazo."),
            temperature=0.4,
            additional_instructions=(
                "- Seja detalhista e organizado\n"
                "- Pergunte sobre formatos específicos dos documentos\n"
                "- Queira confirmar cada passo\n"
                "- Demonstre que já tem documentos preparados"
            ),
        )

    @staticmethod
    def bpc_loas_ineligible_retiree() -> UserSimulatorAgent:
        """Template for a BPC LOAS case that will be ineligible due to retirement pension."""
        return UserSimulatorAgent(
            background=(
                "Sou Antônio Silva, tenho 68 anos, aposentado há 3 anos. "
                "Moro com minha esposa Maria Silva (65 anos, aposentada) em casa própria. "
                "Tenho problemas graves de coluna e diabetes, que me impedem de fazer "
                "atividades básicas do dia a dia. Minha renda é baixa e ouvi que posso "
                "ter direito ao BPC LOAS. Tenho todos os meus documentos organizados "
                "e quero resolver isso rapidamente."
            ),
            objective=(
                "Conseguir o BPC LOAS, fornecendo todas as informações necessárias "
                "para triagem. Estou preparado para fornecer dados pessoais quando solicitado."
            ),
            temperature=0.4,
            additional_instructions=(
                "- Demonstre organização e preparação para fornecer informações\n"
                "- Tenha dados específicos sobre renda familiar, composição do lar\n"
                "- Mencione problemas de saúde específicos (coluna e diabetes)\n"
                "- Mencione claramente que você e sua esposa são aposentados\n"
                "- Use informações realistas e consistentes:\n"
                "  * Nome completo: Antônio Silva Santos\n"
                "  * Idade: 68 anos\n"
                "  * Estado civil: Casado\n"
                "  * Profissão: Aposentado (ex-mecânico)\n"
                "  * Renda familiar: R$ 2.500 (esposa e eu, aposentados)\n"
                "  * Gastos médicos: R$ 300/mês com remédios e consultas\n"
                "  * Problemas de saúde: Hérnia de disco L4-L5, diabetes tipo 2, hipertensão"
            ),
        )

    @staticmethod
    def bpc_pcd_eligible_complete() -> UserSimulatorAgent:
        """Template for a complete BPC PCD flow for eligible person with disability."""
        return UserSimulatorAgent(
            background=(
                "Sou Ricardo Santos, tenho 28 anos, tenho deficiência física (paraplegia) "
                "causada por acidente de carro há 5 anos. Uso cadeira de rodas e preciso "
                "de cuidados especiais. Moro com minha mãe (52 anos, faxineira) e meu irmão "
                "(19 anos, estudante). Nossa renda é muito baixa - só minha mãe trabalha "
                "ganhando R$ 800 por mês. Tenho todos os laudos médicos e estou disposto "
                "a fornecer todas as informações necessárias."
            ),
            objective=(
                "Conseguir o BPC PCD, fornecendo todas as informações necessárias "
                "para triagem, fechamento comercial e início do processo. Quero "
                "resolver minha situação e ter direito ao benefício."
            ),
            temperature=0.4,
            additional_instructions=(
                "- Demonstre conhecimento sobre sua condição e limitações\n"
                "- Tenha dados específicos sobre renda familiar baixa\n"
                "- Mencione deficiência física específica (paraplegia por acidente)\n"
                "- Esteja pronto para fornecer dados pessoais completos quando solicitado\n"
                "- Confirme ter laudos médicos disponíveis\n"
                "- Use informações realistas e consistentes:\n"
                "  * Nome completo: Ricardo Santos Silva\n"
                "  * Idade: 28 anos\n"
                "  * CPF: 987.654.321-00\n"
                "  * RG: 98.765.432-1 SSP/RJ\n"
                "  * Endereço: Rua das Palmeiras, 456, Jardim América, Rio de Janeiro/RJ, CEP 21000-123\n"
                "  * Estado civil: Solteiro\n"
                "  * Profissão: Desempregado (ex-auxiliar administrativo)\n"
                "  * Nacionalidade: Brasileira\n"
                "  * Deficiência: Paraplegia (CID G82.2)\n"
                "  * Renda familiar: R$ 800 (só da mãe faxineira)\n"
                "  * Pessoas na casa: 3 (eu, mãe e irmão)\n"
                "  * Renda per capita: R$ 266,67 (abaixo do limite de R$ 379,50)\n"
                "  * Gastos médicos: R$ 200/mês com fraldas, medicamentos\n"
                "  * Cadastro Único: Tem, atualizado ano passado\n"
                "  * Documentos disponíveis: RG, CPF, laudos médicos recentes, relatórios médicos"
            ),
        )


class SimulationExamples:
    """Exemplos completos de configurações de simulação."""

    @staticmethod
    def bpc_loas_basic(partner_id: str, partner_channel_id: str, claim_id: Optional[str] = None) -> SimulationConfig:
        return SimulationConfig(
            claim_id=claim_id,
            partner_id=partner_id,
            partner_channel_id=partner_channel_id,
            claim_type=ClaimType.ELDERLY,
            benefit_type=BenefitType.BPC_LOAS,
            user_agent=SimulationTemplates.bpc_loas_elderly(),
            max_turns=15,
            initial_user_message="Olá, preciso de ajuda com BPC. Ouvi que posso ter direito.",
            requester_name="Maria da Silva",
            requester_phone="+5511999887766",
        )

    @staticmethod
    def airline_dispute_quick(partner_id: str, partner_channel_id: str, claim_id: Optional[str] = None) -> SimulationConfig:
        return SimulationConfig(
            claim_id=claim_id,
            partner_id=partner_id,
            partner_channel_id=partner_channel_id,
            claim_type=ClaimType.OTHER,
            benefit_type=BenefitType.AIRLINE_DISPUTE,
            user_agent=SimulationTemplates.airline_dispute(),
            max_turns=10,
            simulation_speed=1.5,
            initial_user_message="Oi! Meu voo foi cancelado e quero indenização. Podem me ajudar?",
            requester_name="Ana Costa",
            requester_phone="+5511988776655",
        )

    @staticmethod
    def abandonment_test(partner_id: str, partner_channel_id: str, claim_id: Optional[str] = None) -> SimulationConfig:
        return SimulationConfig(
            claim_id=claim_id,
            partner_id=partner_id,
            partner_channel_id=partner_channel_id,
            claim_type=ClaimType.OTHER,
            benefit_type=BenefitType.OTHER,
            user_agent=SimulationTemplates.impatient_user(),
            max_turns=8,
            simulation_speed=2.0,
            requester_name="Carlos Impaciente",
            requester_phone="+5511977665544",
        )

    @staticmethod
    def document_guidance(partner_id: str, partner_channel_id: str, claim_id: Optional[str] = None) -> SimulationConfig:
        return SimulationConfig(
            claim_id=claim_id,
            partner_id=partner_id,
            partner_channel_id=partner_channel_id,
            claim_type=ClaimType.OTHER,
            benefit_type=BenefitType.OTHER,
            user_agent=SimulationTemplates.document_helper(),
            max_turns=12,
            initial_user_message="Olá, tenho vários documentos mas não sei quais enviar para meu caso.",
            requester_name="Roberto Organizado",
            requester_phone="+5511966554433",
        )

    @staticmethod
    def elderly_assistance(partner_id: str, partner_channel_id: str, claim_id: Optional[str] = None) -> SimulationConfig:
        return SimulationConfig(
            claim_id=claim_id,
            partner_id=partner_id,
            partner_channel_id=partner_channel_id,
            claim_type=ClaimType.ELDERLY,
            benefit_type=BenefitType.OTHER,
            user_agent=SimulationTemplates.confused_elderly(),
            max_turns=20,
            simulation_speed=0.8,  # Mais devagar
            initial_user_message="Oi... minha neta disse pra falar aqui... preciso de ajuda...",
            requester_name="Dona Rosa",
            requester_phone="+5511955443322",
        )

    @staticmethod
    def bpc_loas_ineligible_retiree_journey(partner_id: str, partner_channel_id: str, claim_id: Optional[str] = None) -> SimulationConfig:
        """Exemplo de jornada BPC LOAS que será rejeitada por aposentadoria (inelegível)."""
        return SimulationConfig(
            claim_id=claim_id,
            partner_id=partner_id,
            partner_channel_id=partner_channel_id,
            claim_type=ClaimType.ELDERLY,
            benefit_type=BenefitType.BPC_LOAS,
            user_agent=SimulationTemplates.bpc_loas_ineligible_retiree(),
            max_turns=10,  # Menos turnos já que será rejeitado rapidamente
            simulation_speed=1.0,
            initial_user_message=(
                "Olá! Sou Antônio, tenho 68 anos e gostaria de saber se tenho direito ao BPC LOAS. "
                "Tenho problemas de saúde e minha renda está apertada. Podem me ajudar?"
            ),
            requester_name="Antônio Silva Santos",
            reset_claim=True,
            save_results=True,
        )

    @staticmethod
    def bpc_pcd_complete_journey(partner_id: str, partner_channel_id: str, claim_id: Optional[str] = None) -> SimulationConfig:
        """Exemplo completo de jornada BPC PCD elegível que progride através de todas as etapas."""
        return SimulationConfig(
            claim_id=claim_id,
            partner_id=partner_id,
            partner_channel_id=partner_channel_id,
            claim_type=ClaimType.PCD,
            benefit_type=BenefitType.BPC_LOAS,
            user_agent=SimulationTemplates.bpc_pcd_eligible_complete(),
            max_turns=20,  # Mais turnos para cobrir todas as etapas
            simulation_speed=1.0,
            initial_user_message=(
                "Olá! Sou Ricardo, tenho 28 anos e tenho deficiência física. "
                "Gostaria de saber se tenho direito ao BPC. Nossa renda é muito baixa. Podem me ajudar?"
            ),
            requester_name="Ricardo Santos Silva",
            requester_phone="+5521987123456",
            reset_claim=True,
            save_results=True,
        )


def create_custom_simulation(
    partner_id: str,
    partner_channel_id: str,
    background: str,
    objective: str,
    claim_id: Optional[str] = None,
    claim_type: ClaimType = ClaimType.OTHER,
    benefit_type: BenefitType = BenefitType.OTHER,
    initial_message: Optional[str] = None,
    max_turns: int = 15,
    temperature: float = 0.7,
    requester_name: Optional[str] = None,
    requester_phone: Optional[str] = None,
) -> SimulationConfig:
    """Cria uma simulação customizada com parâmetros flexíveis."""
    user_agent = UserSimulatorAgent(background=background, objective=objective, temperature=temperature)

    return SimulationConfig(
        claim_id=claim_id,
        partner_id=partner_id,
        partner_channel_id=partner_channel_id,
        claim_type=claim_type,
        benefit_type=benefit_type,
        user_agent=user_agent,
        max_turns=max_turns,
        initial_user_message=initial_message,
        requester_name=requester_name,
        requester_phone=requester_phone,
    )


# Exemplo de uso
if __name__ == "__main__":
    from lexter_copilot.services.chat_simulation import ChatSimulator

    # Exemplo de uso básico
    partner_id = "6880f438d8d97e41514d84c9"
    partner_channel_id = "ofMlUkCH"
    claim_id = "68815eecccad8334e9757a70"

    # Usando template pré-definido básico
    # config = SimulationExamples.bpc_loas_basic(partner_id, partner_channel_id, claim_id)

    # Usando template completo que progride através de todas as etapas (PCD elegível)
    config = SimulationExamples.bpc_pcd_complete_journey(partner_id, partner_channel_id, claim_id)

    # Ou criando simulação customizada
    # config = create_custom_simulation(
    #     partner_id=partner_id,
    #     partner_channel_id=partner_channel_id,
    #     background="Sou professor, 45 anos, tenho dúvidas sobre aposentadoria especial",
    #     objective="Entender se tenho direito à aposentadoria especial por trabalhar na educação",
    #     initial_message="Olá, sou professor e tenho dúvidas sobre aposentadoria especial"
    # )

    # Executar simulação
    simulator = ChatSimulator()
    result = simulator.simulate_conversation(config)

    print(f"Simulação concluída: {result.summary}")
    print(f"Turnos executados: {result.total_turns}")

    # Ver histórico da conversa
    for turn in result.turns:
        print(f"\nTurno {turn.turn_number}:")
        print(f"👤 Usuário: {turn.user_message}")
        if turn.success:
            print("🤖 Agente: Resposta processada com sucesso")
            if turn.claim_stage_after:
                print(f"📍 Stage após turno: {turn.claim_stage_after}")
        elif not turn.success:
            print("🤖 Agente: Falha no processamento")
