from typing import Tuple

from lexter_copilot import advisory_router, agents, litigation_router, one_piece_router, schemas
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.schemas.skills import ProcessSkillInput


def prepare_action_and_agent(
    input_: schemas.PostChatMessageBody,
    action: schemas.SERVER_ACTIONS,
) -> Tuple[schemas.SERVER_ACTIONS, BaseAgent]:
    """
    Prepare the action and agent for the server.
    If the action is a create one piece action, determine the legal piece macro type and route it to the appropriate agent.
    """

    subject = agents.SERVER_AGENT_SUBJECT_MAP[action.id]

    version = input_.header_args.get("x-lexter-config-version", None)
    if version is not None:
        action.client_version = version

    if subject == "pieces":
        action, agent = one_piece_router.prepare_action_and_agent(action)
    elif subject == "advisory":
        action, agent = advisory_router.prepare_action_and_agent(action)
    elif subject == "litigation":
        action, agent = litigation_router.prepare_action_and_agent(action)
    return action, agent


def load_agent_from_skill_input(input_: ProcessSkillInput) -> Tuple[BaseAgent, str]:  # noqa: C901
    """
    Load the agent from the skill input.
    """
    skill_id = input_.skill_id
    version = "stable"
    # TODO: Add generic agent loading logic here
    if skill_id == "edit_document":
        from lexter_copilot.agents.chat.edit_document.v2 import Agent as EditDocumentAgent

        return EditDocumentAgent(), version
    if skill_id == "precedent":
        from lexter_copilot.agents.litigation.precedent.v4 import Agent as PrecedentV4Agent

        agent = PrecedentV4Agent()
        return agent, agent.__version__

    if skill_id == "legal_questions":
        from lexter_copilot.agents.chat.legal_questions.v2 import Agent as LegalQuestionAgent

        return LegalQuestionAgent(), version
    if skill_id == "summary_procedural_documents":
        from lexter_copilot.agents.litigation.summary_procedural_documents.v1 import Agent as SummaryAgent

        return SummaryAgent(), version
    if skill_id == "property_deed_summary":
        from lexter_copilot.agents.property_deed.summarize.v1 import Agent as PropertyDeedAgent

        return PropertyDeedAgent(), version

    if skill_id == "property_deed_restriction":
        from lexter_copilot.agents.property_deed.restriction.v1 import Agent as PropertyDeedRestrictionAgent

        return PropertyDeedRestrictionAgent(), version

    if skill_id == "property_deed_dominial_chain":
        from lexter_copilot.agents.property_deed.dominial_chain.v1 import Agent as DominialChainAgent

        return DominialChainAgent(), version

    if skill_id == "legal_advice":
        from lexter_copilot.agents.advisory.legal_advice.v1 import Agent as LegalAdviceAgent

        return LegalAdviceAgent(), version

    if skill_id == "settlement_offer":
        from lexter_copilot.agents.litigation.settlement_offer.v1 import Agent as SettlementOfferAgent

        return SettlementOfferAgent(), version

    if skill_id == "create_case_strategy":
        from lexter_copilot.agents.litigation.create_case_strategy.v1 import Agent as CreateCaseStrategyAgent

        return CreateCaseStrategyAgent(), version

    if skill_id == "intercurrent_motion":
        from lexter_copilot.agents.pieces.intercurrent_motion.v2 import Agent as CreateIntercurrentMotionAgent

        return CreateIntercurrentMotionAgent(), version

    if skill_id == "fee_agreement":
        from lexter_copilot.agents.advisory.fee_agreement.v1 import Agent as CreateFeeAgreementAgent

        return CreateFeeAgreementAgent(), version

    if skill_id == "hearings_script":
        from lexter_copilot.agents.litigation.hearings_script.v1 import Agent as HearingsScriptAgent

        return HearingsScriptAgent(), version

    if skill_id == "whatsapp_chat":
        from lexter_copilot.agents.communication.whatsapp.v5 import Agent as WhatsappAgent

        agent = WhatsappAgent()
        return agent, agent.__version__

    if skill_id == "laas_whatsapp_chat":
        from lexter_copilot.agents.communication.laas_whatsapp_internal.crew import CrewManager

        return CrewManager(input_).select_crew(), version

    if skill_id == "laas_assistant":
        from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1 import Agent as LaasAssistantAgent

        return LaasAssistantAgent(), version

    if skill_id == "case_summary_lawyer":
        from lexter_copilot.agents.communication.case_summary_lawyer.v1 import Agent as SummaryLawyerAgent

        return SummaryLawyerAgent(), version

    if skill_id == "update_documents":
        from lexter_copilot.agents.chat.update_entire_document.v1 import Agent as UpdateDocument

        return UpdateDocument(), version

    if skill_id == "required_documents":
        from lexter_copilot.agents.litigation.required_documents.v1 import Agent as RequiredDocument

        return RequiredDocument(), version

    if skill_id == "required_documents_internal":
        from lexter_copilot.agents.litigation.required_documents_internal.bpc_loas_v1 import Agent as RequiredDocumentInternal

        return RequiredDocumentInternal(), version

    if skill_id == "laas_social_security_classification":
        from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1 import Agent as LaasSocialSecurityClassificationAgent

        return LaasSocialSecurityClassificationAgent(), version

    if skill_id == "laas_abandonment_classification":
        from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1 import Agent as LaasAbandonmentClassificationAgent

        return LaasAbandonmentClassificationAgent(), version

    raise ValueError(f"Invalid skill_id: {skill_id}")


def enabled_config_embedding(input: ProcessSkillInput) -> bool:
    """Check if the config embedding is enabled"""
    return input.header_args.get("x-lexter-config-embedding", "Desativado") == "Ativado"


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data

    request_id = "c2209f4a-6435-4791-9389-ddc08104f436"
    input_, output = try_get_execution_data(request_id)

    print("Input data type:", type(input_))
    print("Input data keys:", input_.model_dump().keys())

    # Get last message action
    last_msg = input_.messages[-1]
    action = last_msg.actions[0] if last_msg.actions else None

    if action:
        # Test prepare_action_and_agent
        routed_action, agent = prepare_action_and_agent(input_, action)
        print(f"Routed action: {routed_action.__class__.__name__}")
        print(f"Agent: {agent.__class__}")
