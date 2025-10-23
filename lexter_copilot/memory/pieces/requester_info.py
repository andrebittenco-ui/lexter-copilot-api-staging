# TODO: Use Claim memory instead
from typing import List, Optional

from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Requester
from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey


class RequesterInfoMemoryPiece(BaseMemoryPiece):
    """Memory piece for storing and formatting requester information."""

    key: MemoryKey = MemoryKey.REQUESTER_INFO
    partner_id: str
    claim_id: str
    _requester: Optional[Requester] = None
    excluded_fields: List[str] = []

    @property
    def requester(self) -> Requester:
        """Get requester data, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        if not self._requester:
            raise ValueError("Requester not loaded")
        return self._requester

    def load(self) -> None:
        """Load requester information from the LAAS Core API."""
        if self._is_loaded:
            self._log.debug("Already loaded, skipping")
            return

        self._log.info(f"Loading requester info for {self.claim_id}")

        claim = laas_client.get_claim(self.claim_id)
        self._requester = claim.requester

        self._is_loaded = True
        self._log.info("Requester info loaded successfully")

    def get_info(self) -> str:
        """Format requester information as a string for use in prompts."""
        if not self.requester:
            self._log.warning("No requester info found")
            return "INFORMAÇÕES DO SOLICITANTE: Nenhuma informação disponível"

        info_parts = []

        # Add all available information excluding specified fields
        for field, value in self.requester.model_dump(exclude_none=True).items():
            if value and field not in self.excluded_fields:
                info_parts.append(f"- {field.replace('_', ' ').title()}: {value}")

        formatted_info = "\n".join(info_parts)

        return f"""
INFORMAÇÕES DO SOLICITANTE:
```
{formatted_info}
```
""".strip()

    def get_info_dict(self) -> dict:
        """Return requester information as a filtered dictionary."""
        if not self.requester:
            self._log.warning("No requester info found")
            return {}

        # Filter out excluded fields and None values
        requester_data = self.requester.model_dump(exclude_none=True)
        return {k: v for k, v in requester_data.items() if k not in self.excluded_fields}


if __name__ == "__main__":
    claim_id = "683702297ba30efd6c450039"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    requester_info_mem = RequesterInfoMemoryPiece(
        partner_id=partner_id,
        claim_id=claim_id,
    )
    self = requester_info_mem

    # Accessing the requester property will load data automatically
    print(requester_info_mem.get_info())
    print(requester_info_mem.requester.model_dump(exclude_none=True))
