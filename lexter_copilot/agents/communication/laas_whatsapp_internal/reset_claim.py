from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.services.claim_configs import crud as claim_configs_crud
from lexter_copilot.services.claim_configs.schemas import ClaimConfigDB

table = get_assistant_table()


def reset_claim(partner_id: str, claim_id: str) -> bool:
    """Resets claim by deleting claim config and creating a new empty one."""
    try:
        # Delete existing config
        if claim_configs_crud.delete_claim_config(table, partner_id, claim_id):
            logger.info(f"Claim config for {claim_id} has been deleted")

            # Create new empty config
            new_config = ClaimConfigDB(
                partner_id=partner_id,
                claim_id=claim_id,
            )
            claim_configs_crud.insert_claim_config(table, new_config)
            logger.info(f"New empty claim config created for {claim_id}")
            return True

        return False
    except Exception as e:
        logger.exception(f"Failed to reset claim config: {e}")
        return False


if __name__ == "__main__":
    from lexter_copilot.services.partner_configs.crud import CARREIRA_PARTNER_CONFIG

    # Example usage
    partner_id = CARREIRA_PARTNER_CONFIG.partner_id
    claim_id = "683702297ba30efd6c450039"

    success = reset_claim(partner_id, claim_id)
    print(f"Reset {'successful' if success else 'failed'}")
