from typing import List

import yaml

from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import SRC_DIR
from lexter_copilot.logic.autentique import AutentiqueClient, SignerName
from lexter_copilot.services.partner_configs.schemas import PartnerConfig


def _load_partner_configs_yaml() -> List[dict]:
    """Load partner configs from YAML file."""
    config_path = SRC_DIR / "services" / "partner_configs" / "partner_configs.yml"

    with open(config_path, "r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    return data


def get_partner_configs() -> List[PartnerConfig]:
    """Get partner configs for current stage."""
    partner_configs = []

    for partner_data in _load_partner_configs_yaml():
        for mapping in partner_data.get("stage_company_partner_ids_map", {}).get(cfg.STAGE, []):
            if mapping.get("company_id") and mapping.get("partner_id"):
                partner_config_dict = {
                    **mapping,
                    **partner_data,
                }
                partner_configs.append(PartnerConfig.model_validate(partner_config_dict))

    return partner_configs


def get_partner_configs_for_fup_administrative_case() -> List[PartnerConfig]:
    """Get partner configs for partners that have fup administrative case enabled."""
    all_partners = get_partner_configs()
    return [partner for partner in all_partners if partner.enabled_for_fup_administrative_case]


PARTNER_CONFIGS = get_partner_configs()


def get_partner_config(partner_id: str) -> PartnerConfig:
    """Get partner config by partner ID."""
    try:
        return next((p for p in PARTNER_CONFIGS if p.partner_id == partner_id))
    except StopIteration:
        raise ValueError(f"No partner config found for partner_id: {partner_id}")


def get_partner_config_by_name(name: str) -> PartnerConfig:
    """Get partner config by name."""
    try:
        return next((p for p in PARTNER_CONFIGS if p.name == name))
    except StopIteration:
        raise ValueError(f"No partner config found for name: {name}")


def get_partner_id_from_signer_name(signer_name: SignerName) -> str:
    """Get partner_id from SignerName enum."""
    name_mapping = {
        SignerName.LARA_ADVOGADOS: "Lara Advogados",
        SignerName.DANIELE_CARREIRA: "Carreira Advogados",  # Daniele Carreira is from Carreira Advogados
    }

    partner_name = name_mapping.get(signer_name)
    if not partner_name:
        raise ValueError(f"Unknown signer name: {signer_name}")

    partner_config = get_partner_config_by_name(partner_name)
    return partner_config.partner_id


def get_autentique_client_for_partner(partner_id: str) -> AutentiqueClient:
    """Get autentique client for a specific partner."""
    partner_config = get_partner_config(partner_id)

    if not partner_config.AUTENTIQUE_API_SECRET_KEY:
        raise ValueError(f"No autentique API secret found for partner_id: {partner_id}")

    return AutentiqueClient(
        api_token=partner_config.AUTENTIQUE_API_SECRET_KEY.get_secret_value(),
        dev_mode=cfg.STAGE != "production",
    )


def get_autentique_client_for_signer(signer_name: SignerName) -> AutentiqueClient:
    """Get autentique client for a specific signer name."""
    partner_id = get_partner_id_from_signer_name(signer_name)
    return get_autentique_client_for_partner(partner_id)


CARREIRA_PARTNER_CONFIG = get_partner_config_by_name("Carreira Advogados")
LARA_PARTNER_CONFIG = get_partner_config_by_name("Lara Advogados")


if __name__ == "__main__":
    partner_configs = get_partner_configs()
    for partner in partner_configs:
        print(f"{partner.company_id}:")
        print(f"{partner.model_dump_json(indent=2)}")

    print("\n--- Partners enabled for FUP Administrative Case ---")
    fup_enabled_partners = get_partner_configs_for_fup_administrative_case()
    for partner in fup_enabled_partners:
        print(f"{partner.name} - {partner.company_id}")
