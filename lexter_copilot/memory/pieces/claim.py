from typing import Optional

from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import CLAIM_SIGNABLE_DOCUMENT_TYPE_LABELS, Claim, ClaimSignableDocumentType
from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey


class ClaimMemoryPiece(BaseMemoryPiece):
    """Memory component that stores Claim information"""

    key: MemoryKey = MemoryKey.CLAIM
    partner_id: str
    claim_id: str
    _claim: Optional[Claim] = None

    @property
    def claim(self) -> Claim:
        """Get claim data, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        if not self._claim:
            raise ValueError("Claim not loaded")
        return self._claim

    def load(self) -> None:
        """Load claim data if not already loaded"""
        if self._is_loaded:
            self._log.debug("Already loaded, skipping claim data load")
            return

        self._claim = laas_client.get_claim(self.claim_id)
        self._log.debug(f"Claim data retrieved: {self._claim is not None}")

        self._is_loaded = True
        self._log.info("Claim memory piece loaded successfully")

    def get_info(self) -> str:
        """Get formatted claim information"""
        if not self.claim:
            self._log.warning("No claim data found")
            return "DADOS DO CASO: Nenhuma informação disponível"

        # Build case information
        claim_info_lines = []
        if self.claim.type:
            claim_info_lines.append(f"Tipo de caso: {self.claim.type}")
        if self.claim.benefit:
            claim_info_lines.append(f"Benefício: {self.claim.benefit}")
        if self.claim.stage:
            claim_info_lines.append(f"Estágio: {self.claim.stage}")
        if self.claim.status:
            claim_info_lines.append(f"Status: {self.claim.status}")
        if self.claim.requester and self.claim.requester.name:
            claim_info_lines.append(f"Nome do requerente: {self.claim.requester.name}")
        if self.claim.assignees:
            assignees_users = laas_client.get_users([a.id for a in self.claim.assignees])
            assignees_str = " | ".join([f"{u.name} ({u.email})" for u in assignees_users])
            claim_info_lines.append(f"Responsáveis: {assignees_str}")
        if self.claim.signed_documents:
            document_status = []
            for doc_type in [ClaimSignableDocumentType.CONTRACT]:  # TODO: Quando separar o contrato da procuração, ajustar aqui
                label = CLAIM_SIGNABLE_DOCUMENT_TYPE_LABELS.get(doc_type, doc_type.value)
                if self.claim.signed_documents and doc_type.value in self.claim.signed_documents:
                    status = "ASSINADO"
                else:
                    status = "PENDENTE"
                document_status.append(f"{label}: {status}")
            claim_info_lines.append("Status dos documentos assináveis: " + " | ".join(document_status))

        claim_info_str = "\n".join(f" - {info}" for info in claim_info_lines)

        # Prepare sections
        claim_section = f"DADOS DO CASO:\n```\n{claim_info_str}\n```"

        return claim_section


if __name__ == "__main__":
    claim_id = "683702297ba30efd6c450039"
    claim = laas_client.get_claim(claim_id)
    claim_mem = ClaimMemoryPiece(partner_id=claim.partner_id, claim_id=claim_id)

    claim_mem.load()
    # Accessing the claim property will load the data automatically
    print(claim_mem.get_info())
