from typing import Optional

from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey
from lexter_copilot.services.partner_configs.crud import get_partner_config
from lexter_copilot.services.partner_configs.schemas import PartnerConfig


class PartnerConfigMemoryPiece(BaseMemoryPiece):
    """Memory component that stores partner configuration"""

    key: MemoryKey = MemoryKey.PARTNER_CONFIG
    partner_id: str
    _partner_config: Optional[PartnerConfig] = None

    @property
    def partner_config(self) -> PartnerConfig:
        """Get partner config, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        if not self._partner_config:
            raise ValueError("Partner config not loaded")
        return self._partner_config

    @property
    def name(self) -> Optional[str]:
        """Get partner name from config"""
        if not self._is_loaded:
            self.load()
        return self.partner_config.name

    @property
    def description(self) -> Optional[str]:
        """Get partner description from config"""
        if not self._is_loaded:
            self.load()
        return self.partner_config.description

    @property
    def partner_info(self) -> str:
        """Get partner info/FAQ from config"""
        if not self._is_loaded:
            self.load()
        return self.partner_config.partner_info

    @property
    def initial_message(self) -> Optional[str]:
        """Get initial message from config"""
        if not self._is_loaded:
            self.load()
        return self.partner_config.initial_message

    @property
    def alternative_number_msg(self) -> Optional[str]:
        """Get alternative number message from config"""
        if not self._is_loaded:
            self.load()
        return self.partner_config.alternative_number_msg

    def load(self, reload: bool = False) -> None:
        """Load partner config."""
        if self._is_loaded and not reload:
            self._log.debug("Already loaded, skipping partner config load")
            return

        self._log.info(f"Loading partner config for partner_id: {self.partner_id}")
        self._partner_config = get_partner_config(self.partner_id)

        self._is_loaded = True
        self._log.debug("Partner config memory piece loaded successfully")

    def get_info(self) -> str:
        """Get formatted partner configuration information."""
        if not self._is_loaded:
            self._log.debug("Partner config not loaded, loading now")
            self.load()

        # Build partner info section
        partner_info_section = ""
        if self.partner_config.partner_info:
            partner_info_section = f"INFORMAÇÕES DO ESCRITÓRIO:\n```\n{self.partner_config.partner_info}\n```"

        # Build initial message section if available
        initial_message_section = ""
        if self.partner_config.initial_message:
            initial_message_section = f"MENSAGEM INICIAL PADRÃO:\n```\n{self.partner_config.initial_message}\n```"

        # Build alternative number section if available
        alt_number_section = ""
        if self.partner_config.alternative_number_msg:
            alt_number_section = f"MENSAGEM NÚMERO ALTERNATIVO:\n```\n{self.partner_config.alternative_number_msg}\n```"

        # Combine all sections, filtering out empty ones
        sections = [section for section in [partner_info_section, initial_message_section, alt_number_section] if section]
        return "\n\n".join(sections)


if __name__ == "__main__":
    # Test the memory piece
    partner_id = "6821f90f219d6482dbad22f7"  # Carreira Advogados staging

    partner_config_mem = PartnerConfigMemoryPiece(partner_id=partner_id)
    partner_config_mem.load()

    print("Partner Config Info:")
    print(partner_config_mem.get_info())
    print("\nPartner Name:", partner_config_mem.name)
    print("Initial Message:", partner_config_mem.initial_message)
