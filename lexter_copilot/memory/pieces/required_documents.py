from typing import List, Optional

from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.required_documents import (
    DocumentEntryStatus,
    DocumentType,
    RequiredDocument,
    RequiredDocumentStatus,
)
from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey


class RequiredDocumentsMemoryPiece(BaseMemoryPiece):
    """Memory component that stores and manages required documents for a claim"""

    key: MemoryKey = MemoryKey.REQUIRED_DOCUMENTS
    partner_id: str
    claim_id: str
    _required_documents: Optional[List[RequiredDocument]] = None

    def load(self, reload: bool = False) -> None:
        """Load required documents from LaaS Core API if not loaded or if reload is requested"""
        if self._is_loaded and not reload:
            self._log.debug("Required documents already loaded, skipping load")
            return

        self._log.info(f"Loading required documents for claim {self.claim_id}")
        try:
            required_docs_response = laas_client.list_required_documents_by_claim(claim_id=self.claim_id, limit="100")
            self._required_documents = required_docs_response.items
            self._is_loaded = True
            self._log.debug(f"Loaded {len(self._required_documents)} required documents successfully")
        except Exception as e:
            self._log.error(f"Error loading required documents: {e}")
            self._required_documents = []

    @property
    def required_documents(self) -> List[RequiredDocument]:
        """Get all required documents, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._required_documents or []

    def get_pending_documents(self) -> List[RequiredDocument]:
        """Get documents with 'pending' status"""
        return [doc for doc in self.required_documents if doc.status == RequiredDocumentStatus.PENDING]

    def get_approved_documents(self) -> List[RequiredDocument]:
        """Get documents with 'approved' status"""
        return [doc for doc in self.required_documents if doc.status == RequiredDocumentStatus.APPROVED]

    def get_rejected_documents(self) -> List[RequiredDocument]:
        """Get documents with 'rejected' status"""
        return [doc for doc in self.required_documents if doc.status == RequiredDocumentStatus.REJECTED]

    def get_mandatory_documents(self) -> List[RequiredDocument]:
        """Get documents that are mandatory"""
        return [doc for doc in self.required_documents if doc.is_mandatory]

    def get_optional_documents(self) -> List[RequiredDocument]:
        """Get documents that are optional (not mandatory)"""
        return [doc for doc in self.required_documents if not doc.is_mandatory]

    def get_documents_by_type(self, document_type: DocumentType) -> List[RequiredDocument]:
        """Get documents filtered by type"""
        return [doc for doc in self.required_documents if doc.document_type == document_type]

    def get_documents_with_entries(self) -> List[RequiredDocument]:
        """Get documents that have at least one entry"""
        return [doc for doc in self.required_documents if doc.entries]

    def get_documents_without_entries(self) -> List[RequiredDocument]:
        """Get documents that have no entries"""
        return [doc for doc in self.required_documents if not doc.entries]

    def get_documents_with_approved_entries(self) -> List[RequiredDocument]:
        """Get documents that have at least one approved entry"""
        return [doc for doc in self.required_documents if any(entry.status == DocumentEntryStatus.APPROVED for entry in doc.entries)]

    def get_documents_with_pending_entries(self) -> List[RequiredDocument]:
        """Get documents that have at least one pending entry"""
        return [doc for doc in self.required_documents if any(entry.status == DocumentEntryStatus.PENDING for entry in doc.entries)]

    def get_documents_with_rejected_entries(self) -> List[RequiredDocument]:
        """Get documents that have at least one rejected entry"""
        return [doc for doc in self.required_documents if any(entry.status == DocumentEntryStatus.REJECTED for entry in doc.entries)]

    def get_info(self) -> str:
        """Get formatted required documents information for the agent"""
        if not self._is_loaded:
            self.load()

        if not self._required_documents:
            return "Nenhum documento obrigatório encontrado para este caso."

        info_sections = []
        info_sections.append(self._get_summary_section())
        info_sections.extend(self._get_status_sections())
        info_sections.extend(self._get_document_details_section())

        return "\n\n".join(info_sections)

    def _get_summary_section(self) -> str:
        """Get the summary section with document counts"""
        total_docs = len(self._required_documents or [])
        pending_count = len(self.get_pending_documents())
        approved_count = len(self.get_approved_documents())
        rejected_count = len(self.get_rejected_documents())
        mandatory_count = len(self.get_mandatory_documents())
        optional_count = len(self.get_optional_documents())

        return f"""RESUMO DOS DOCUMENTOS OBRIGATÓRIOS:
```
- Total: {total_docs}
- Pendentes: {pending_count}
- Aprovados: {approved_count}
- Rejeitados: {rejected_count}
- Obrigatórios: {mandatory_count}
- Opcionais: {optional_count}
```"""

    def _get_status_sections(self) -> List[str]:
        """Get status alert sections (pending, mandatory pending, etc.)"""
        sections = []

        alert_configs = [
            (self.get_pending_documents(), self._format_pending_document, "📋 DOCUMENTOS PENDENTES:"),
            (self.get_mandatory_documents(), self._format_mandatory_document, "⚠️ DOCUMENTOS OBRIGATÓRIOS:"),
            (self.get_documents_without_entries(), self._format_document_without_entries, "📄 DOCUMENTOS SEM ENTRADAS:"),
            (self.get_documents_with_approved_entries(), self._format_document_with_approved_entries, "✅ DOCUMENTOS COM ENTRADAS APROVADAS:"),
        ]

        for documents, formatter, header in alert_configs:
            if documents:
                section = self._format_alert_section(documents, formatter, header)
                sections.append(section)

        return sections

    def _format_alert_section(self, documents: List[RequiredDocument], formatter, header: str) -> str:
        """Format an alert section with consistent structure"""
        doc_list = ""
        for doc in documents[:3]:  # Show first 3 documents
            doc_list += formatter(doc)

        if len(documents) > 3:
            doc_type = header.split()[-1].lower().rstrip(":")  # Extract doc type from header
            doc_list += f"... e mais {len(documents) - 3} documentos {doc_type}"

        return f"""{header}
```
{doc_list.strip()}
```"""

    def _format_pending_document(self, doc: RequiredDocument) -> str:
        """Format a single pending document"""
        mandatory_text = " (Obrigatório)" if doc.is_mandatory else " (Opcional)"
        return f"- [{doc.required_document_id}] {doc.name} ({doc.document_type.value}){mandatory_text}\n"

    def _format_mandatory_document(self, doc: RequiredDocument) -> str:
        """Format a single mandatory document"""
        status_text = f" [{doc.status.value.upper()}]" if doc.status != RequiredDocumentStatus.PENDING else ""
        return f"- [{doc.required_document_id}] {doc.name} ({doc.document_type.value}){status_text}\n"

    def _format_document_without_entries(self, doc: RequiredDocument) -> str:
        """Format a single document without entries"""
        mandatory_text = " (Obrigatório)" if doc.is_mandatory else " (Opcional)"
        return f"- [{doc.required_document_id}] {doc.name} ({doc.document_type.value}){mandatory_text}\n"

    def _format_document_with_approved_entries(self, doc: RequiredDocument) -> str:
        """Format a single document with approved entries"""
        approved_entries = [entry for entry in doc.entries if entry.status == DocumentEntryStatus.APPROVED]
        return f"- [{doc.required_document_id}] {doc.name} ({len(approved_entries)} entrada(s) aprovada(s))\n"

    def _get_document_details_section(self) -> List[str]:
        """Get document details section"""
        if not self._required_documents:
            return []

        doc_details = ""
        for doc in self._required_documents[:5]:  # Show first 5 documents
            doc_details += self._format_document_detail(doc)

        if len(self._required_documents) > 5:
            doc_details += f"... e mais {len(self._required_documents) - 5} documentos"

        details_info = f"""DETALHES DOS DOCUMENTOS:
```
{doc_details.strip()}
```"""

        return [details_info]

    def _format_document_detail(self, doc: RequiredDocument) -> str:
        """Format a single document detail"""
        mandatory_text = "Obrigatório" if doc.is_mandatory else "Opcional"
        entries_count = len(doc.entries)

        entries_info = ""
        if entries_count > 0:
            approved_count = len([e for e in doc.entries if e.status == DocumentEntryStatus.APPROVED])
            pending_count = len([e for e in doc.entries if e.status == DocumentEntryStatus.PENDING])
            rejected_count = len([e for e in doc.entries if e.status == DocumentEntryStatus.REJECTED])
            entries_info = f"\n  Entradas: {entries_count} total ({approved_count} aprovadas, {pending_count} pendentes, {rejected_count} rejeitadas)"

        description_line = ""
        if doc.description:
            description_line = f"\n  Descrição: {doc.description[:100]}{'...' if len(doc.description) > 100 else ''}"

        notes_line = ""
        if doc.notes:
            notes_line = f"\n  Observações: {doc.notes[:100]}{'...' if len(doc.notes) > 100 else ''}"

        return f"""- [{doc.required_document_id}] {doc.name}
  Tipo: {doc.document_type.value} | Status: {doc.status.value} | {mandatory_text}{entries_info}{description_line}{notes_line}

"""

    def has_required_documents(self) -> bool:
        """Check if there are any required documents for this claim"""
        return len(self.required_documents) > 0

    def has_pending_documents(self) -> bool:
        """Check if there are any pending documents for this claim"""
        return len(self.get_pending_documents()) > 0

    def has_mandatory_pending_documents(self) -> bool:
        """Check if there are any mandatory pending documents for this claim"""
        pending_mandatory = [doc for doc in self.get_pending_documents() if doc.is_mandatory]
        return len(pending_mandatory) > 0

    def has_documents_without_entries(self) -> bool:
        """Check if there are any documents without entries for this claim"""
        return len(self.get_documents_without_entries()) > 0

    def get_document_by_id(self, required_document_id: str) -> Optional[RequiredDocument]:
        """Get a specific required document by ID"""
        for doc in self.required_documents:
            if doc.required_document_id == required_document_id:
                return doc
        return None


if __name__ == "__main__":
    # Example usage
    claim_id = "684ae33f838c2d98373df75b"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    # Create and load required documents memory
    required_docs_memory = RequiredDocumentsMemoryPiece(partner_id=partner_id, claim_id=claim_id)
    self = required_docs_memory

    # Load required documents from API
    required_docs_memory.load()

    # Get information
    print(required_docs_memory.get_info())

    # Get specific document types
    print(f"Pending documents: {len(required_docs_memory.get_pending_documents())}")
    print(f"Mandatory documents: {len(required_docs_memory.get_mandatory_documents())}")
    print(f"Documents without entries: {len(required_docs_memory.get_documents_without_entries())}")

    my_content = """
    Meu prompt

    {{/memory/REQUIRED_DOCUMENTS}}
"""
    print(required_docs_memory.replace_memory_placeholders(my_content))
