from datetime import datetime, timedelta
from typing import List, Optional

import pytz

from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claim_notes import ClaimNote, ClaimNoteStatus
from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey


class NotesMemoryPiece(BaseMemoryPiece):
    """Memory component that stores and manages notes for a claim"""

    key: MemoryKey = MemoryKey.NOTES
    partner_id: str
    claim_id: str
    _notes: Optional[List[ClaimNote]] = None

    def load(self) -> None:
        """Load notes from LaaS Core API if not loaded"""
        if self._is_loaded:
            self._log.debug("Notes already loaded, skipping load")
            return

        self._log.info(f"Loading notes for claim {self.claim_id}")
        try:
            notes_response = laas_client.get_claim_notes(claim_id=self.claim_id)
            self._notes = notes_response.data
            self._is_loaded = True
            self._log.debug(f"Loaded {len(self._notes)} notes successfully")
        except Exception as e:
            self._log.error(f"Error loading notes: {e}")
            self._notes = []

    @property
    def notes(self) -> List[ClaimNote]:
        """Get all notes, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._notes or []

    def get_active_notes(self) -> List[ClaimNote]:
        """Get notes that are active (not archived)"""
        return [note for note in self.notes if note.status == ClaimNoteStatus.ACTIVE]

    def get_archived_notes(self) -> List[ClaimNote]:
        """Get notes that are archived"""
        return [note for note in self.notes if note.status == ClaimNoteStatus.INACTIVE]

    def get_summary_notes(self) -> List[ClaimNote]:
        """Get notes that are included in the summary"""
        return [note for note in self.notes if note.in_summary]

    def get_notes_by_author(self, author_id: str) -> List[ClaimNote]:
        """Get notes filtered by author ID"""
        return [note for note in self.notes if note.author.id == author_id]

    def get_recent_notes(self, days: int = 7) -> List[ClaimNote]:
        """Get notes created in the last N days"""
        # Create timezone-aware cutoff date using UTC
        cutoff_date = datetime.now(pytz.UTC).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days)

        recent_notes = []
        notes = self.get_active_notes()
        for note in notes:
            # Ensure note.created_at is timezone-aware for comparison
            if note.created_at:
                # If the note datetime is timezone-naive, assume it's in UTC
                note_datetime = note.created_at
                if note_datetime.tzinfo is None:
                    note_datetime = pytz.UTC.localize(note_datetime)

                if note_datetime >= cutoff_date:
                    recent_notes.append(note)

        return recent_notes

    def get_info(self) -> str:
        """Get formatted notes information for the agent"""
        if not self._is_loaded:
            self.load()

        if not self._notes:
            return "Nenhuma nota encontrada para este caso."

        info_sections = []

        # Add all sections
        info_sections.append(self._get_summary_section())
        info_sections.extend(self._get_notes_sections())

        return "\n\n".join(info_sections)

    def _get_summary_section(self) -> str:
        """Get the summary section with note counts"""
        total_notes = len(self._notes or [])
        active_count = len(self.get_active_notes())
        archived_count = len(self.get_archived_notes())
        summary_count = len(self.get_summary_notes())

        return f"""RESUMO DAS NOTAS:
- Total: {total_notes}
- Ativas: {active_count}
- Arquivadas: {archived_count}
- No Resumo: {summary_count}"""

    def _get_notes_sections(self) -> List[str]:
        """Get notes sections (summary notes, recent notes, all active notes)"""
        sections = []

        # Summary notes
        summary_section = self._get_summary_notes_section()
        if summary_section:
            sections.append(summary_section)

        # Recent notes
        recent_section = self._get_recent_notes_section()
        if recent_section:
            sections.append(recent_section)

        # All active notes
        active_section = self._get_active_notes_section()
        if active_section:
            sections.append(active_section)

        return sections

    def _get_summary_notes_section(self) -> Optional[str]:
        """Get summary notes section"""
        summary_notes = self.get_summary_notes()
        if not summary_notes:
            return None

        summary_info = "📋 NOTAS NO RESUMO:\n"
        for note in summary_notes[:5]:  # Show first 5 summary notes
            summary_info += self._format_note_summary(note)

        if len(summary_notes) > 5:
            summary_info += f"... e mais {len(summary_notes) - 5} notas no resumo"

        return summary_info.strip()

    def _get_recent_notes_section(self) -> Optional[str]:
        """Get recent notes section"""
        recent_notes = self.get_recent_notes()
        if not recent_notes:
            return None

        recent_info = "🕒 NOTAS RECENTES (7 dias):\n"
        for note in recent_notes[:3]:  # Show first 3 recent notes
            recent_info += self._format_note_summary(note)

        if len(recent_notes) > 3:
            recent_info += f"... e mais {len(recent_notes) - 3} notas recentes"

        return recent_info.strip()

    def _get_active_notes_section(self) -> Optional[str]:
        """Get active notes detail section"""
        active_notes = self.get_active_notes()
        if not active_notes:
            return None

        active_info = "NOTAS ATIVAS:\n"
        for note in active_notes[:5]:  # Show first 5 active notes
            active_info += self._format_note_detail(note)

        if len(active_notes) > 5:
            active_info += f"... e mais {len(active_notes) - 5} notas ativas"

        return active_info.strip()

    def _format_note_summary(self, note: ClaimNote) -> str:
        """Format a single note summary"""
        created_date = note.created_at.strftime("%d/%m/%Y") if note.created_at else "Data desconhecida"
        return f"- {note.content[:100]}{'...' if len(note.content) > 100 else ''} (por {note.author.name}, {created_date})\n"

    def _format_note_detail(self, note: ClaimNote) -> str:
        """Format a single note detail"""
        created_date = note.created_at.strftime("%d/%m/%Y %H:%M") if note.created_at else "Data desconhecida"
        updated_date = note.updated_at.strftime("%d/%m/%Y %H:%M") if note.updated_at else "Data desconhecida"
        in_summary = "✅" if note.in_summary else "❌"

        detail = f"- {note.content}\n"
        detail += f"  Autor: {note.author.name} | Criada: {created_date}\n"
        detail += f"  Atualizada: {updated_date} | No Resumo: {in_summary}\n"
        detail += "\n"
        return detail

    def has_notes(self) -> bool:
        """Check if there are any notes for this claim"""
        return len(self.notes) > 0

    def has_active_notes(self) -> bool:
        """Check if there are any active notes for this claim"""
        return len(self.get_active_notes()) > 0

    def has_summary_notes(self) -> bool:
        """Check if there are any notes in the summary for this claim"""
        return len(self.get_summary_notes()) > 0

    def get_note_by_id(self, note_id: str) -> Optional[ClaimNote]:
        """Get a specific note by ID"""
        for note in self.notes:
            if note.id == note_id:
                return note
        return None

    def create_note(self, content: str, author_id: str, author_name: str) -> Optional[ClaimNote]:
        """Create a new note for this claim"""
        try:
            note = laas_client.create_claim_note(
                claim_id=self.claim_id,
                content=content,
                author_id=author_id,
                author_name=author_name,
            )
            # Reload notes to include the new one
            self._is_loaded = False
            self.load()
            return note
        except Exception as e:
            self._log.error(f"Error creating note: {e}")
            return None

    def update_note_content(self, note_id: str, content: str) -> Optional[ClaimNote]:
        """Update the content of a note"""
        try:
            note = laas_client.update_claim_note_content(
                claim_id=self.claim_id,
                note_id=note_id,
                content=content,
            )
            # Reload notes to include the updated one
            self._is_loaded = False
            self.load()
            return note
        except Exception as e:
            self._log.error(f"Error updating note content: {e}")
            return None

    def add_note_to_summary(self, note_id: str) -> Optional[ClaimNote]:
        """Add a note to the summary"""
        try:
            note = laas_client.add_claim_note_to_summary(
                claim_id=self.claim_id,
                note_id=note_id,
            )
            # Reload notes to include the updated one
            self._is_loaded = False
            self.load()
            return note
        except Exception as e:
            self._log.error(f"Error adding note to summary: {e}")
            return None

    def remove_note_from_summary(self, note_id: str) -> Optional[ClaimNote]:
        """Remove a note from the summary"""
        try:
            note = laas_client.remove_claim_note_from_summary(
                claim_id=self.claim_id,
                note_id=note_id,
            )
            # Reload notes to include the updated one
            self._is_loaded = False
            self.load()
            return note
        except Exception as e:
            self._log.error(f"Error removing note from summary: {e}")
            return None

    def archive_note(self, note_id: str) -> Optional[ClaimNote]:
        """Archive a note"""
        try:
            note = laas_client.archive_claim_note(
                claim_id=self.claim_id,
                note_id=note_id,
            )
            # Reload notes to include the updated one
            self._is_loaded = False
            self.load()
            return note
        except Exception as e:
            self._log.error(f"Error archiving note: {e}")
            return None

    def restore_note(self, note_id: str) -> Optional[ClaimNote]:
        """Restore an archived note"""
        try:
            note = laas_client.restore_claim_note(
                claim_id=self.claim_id,
                note_id=note_id,
            )
            # Reload notes to include the updated one
            self._is_loaded = False
            self.load()
            return note
        except Exception as e:
            self._log.error(f"Error restoring note: {e}")
            return None


if __name__ == "__main__":
    # Example usage
    claim_id = "683e1ad19ad72237f469d093"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    # Create and load notes memory
    notes_memory = NotesMemoryPiece(partner_id=partner_id, claim_id=claim_id)

    self = notes_memory

    # Load notes from API
    notes_memory.load()

    # Get all notes
    all_notes = notes_memory.notes
    print(f"Total notes loaded: {len(all_notes)}")

    # Get information
    print("\n" + "=" * 50)
    print("NOTES INFORMATION:")
    print("=" * 50)
    print(notes_memory.get_info())

    # Get specific note types
    print("\n" + "=" * 50)
    print("NOTES SUMMARY:")
    print("=" * 50)
    print(f"Active notes: {len(notes_memory.get_active_notes())}")
    print(f"Archived notes: {len(notes_memory.get_archived_notes())}")
    print(f"Summary notes: {len(notes_memory.get_summary_notes())}")
    print(f"Recent notes (7 days): {len(notes_memory.get_recent_notes())}")
