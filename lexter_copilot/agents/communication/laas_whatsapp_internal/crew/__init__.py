from typing import Union

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.auxilio_maternidade.v1 import Agent as AuxilioMaternidadeAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.bpc_loas.v1 import Agent as BpcLoasAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.concierge.v1 import Agent as ConciergeAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.consumer_airline.v1 import Agent as ConsumerAirlineAgent
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import BenefitType, Claim
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.services.partner_configs.crud import get_partner_config
from lexter_copilot.services.partner_configs.schemas import PartnerConfig

DEFAULT_BENEFIT = BenefitType.BPC_LOAS

# Mapping benefit types to agent classes
BENEFIT_TO_AGENT = {
    BenefitType.BPC_LOAS.value: BpcLoasAgent,
    BenefitType.AIRLINE_DISPUTE.value: ConsumerAirlineAgent,
    BenefitType.MATERNITY_SALARY.value: AuxilioMaternidadeAgent,
}

# Mapping crew override strings to agent classes
CREW_OVERRIDE_TO_AGENT = {
    "concierge": ConciergeAgent,
    "bpc_loas": BpcLoasAgent,
    "airline_dispute": ConsumerAirlineAgent,
    "maternity_salary": AuxilioMaternidadeAgent,
}

Agent = Union[BpcLoasAgent, ConsumerAirlineAgent, AuxilioMaternidadeAgent, ConciergeAgent]


class CrewManager:
    """
    Manages crew selection for claims processing.
    Two strategies: partner override or benefit-based selection.
    """

    def __init__(self, input_: ProcessSkillInput):
        self.input_ = input_

    def select_crew(self) -> Agent:
        """
        Selects crew agent: partner override first, then benefit-based.
        """
        self.claim_id = self.input_.header_args.claim_id
        if not self.claim_id:
            raise ValueError("Claim ID not found in input_")

        self.claim = laas_client.get_claim(self.claim_id)
        partner_config = get_partner_config(self.claim.partner_id)

        # Strategy 1: Partner override
        if partner_config.crew_override:
            return self._select_crew_by_partner_override(partner_config)

        # Strategy 2: Benefit-based selection
        return self._select_crew_by_benefit_type(self.claim)

    def _select_crew_by_partner_override(self, partner_config: PartnerConfig) -> Agent:
        """Partner can force specific crew type regardless of benefit."""
        crew_type = partner_config.crew_override
        return CREW_OVERRIDE_TO_AGENT[crew_type]()

    def _select_crew_by_benefit_type(self, claim: Claim) -> Agent:
        """Default: map benefit type to specialized crew agent."""
        benefit_value = claim.benefit.value if claim.benefit else DEFAULT_BENEFIT.value
        return BENEFIT_TO_AGENT[benefit_value]()


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_process_skill_input_output

    request_id = "b1430843-c7be-483c-841e-443b26379ec6"
    input_, _ = try_get_process_skill_input_output(request_id)

    crew_manager = CrewManager(input_)
    self = crew_manager
    agent = self.select_crew()
    print(agent)
