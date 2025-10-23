import json
import re
import uuid
from typing import Dict, Optional

import streamlit as st
from pydantic import BaseModel

from lexter_copilot.schemas import cases as c_schemas


class MeritChapter(BaseModel):
    id: str
    title: str
    strategy: str
    arguments: Optional[str] = None
    laws: Optional[str] = None
    documents: Optional[str] = None
    chapter_text: Optional[str] = None


class MeritsData(BaseModel):
    chapters: Dict[str, MeritChapter]


def show_case_ui(col: st, case: c_schemas.Case):
    """Show case UI with all case details."""
    st.header("🔍 Caso")
    if case.documents:
        _show_documents_ui(col, case.documents)

    if case.task_executions:
        _show_task_executions_ui(col, case.task_executions)


def _show_documents_ui(col: st, documents: list):
    """Show documents section of case UI."""
    col.markdown("---")
    col.subheader("📋 Documentos Processados")
    col1, col2 = col.columns([1, 1])
    for i, doc in enumerate(documents):
        target_col = col1 if i % 2 == 0 else col2
        _render_document_card(target_col, doc)


def _render_document_card(col: st, doc: c_schemas.CaseDocument):
    """Render a single document card."""
    text_sections = {
        "Resumo": doc.summary,
        "Descrição Detalhada": doc.detailed_description,
        "Descrição Relacionada ao Caso": doc.case_related_description,
        "Tags": ", ".join(doc.tags) if doc.tags else None,
        "Texto OCR": doc.ocr_text,
    }

    with col.expander(f"📄 {doc.name} (ID: {doc.document_id})"):
        st.markdown(f"Tipo: {doc.doc_type}")

        for title, content in text_sections.items():
            if content:
                st.text_area(
                    label=f"**{title}**",
                    value=content,
                    height=_calculate_text_area_height(content),
                )


def _show_task_executions_ui(col: st, task_executions: Dict[str, c_schemas.TaskExecution]):
    """Show task executions section of case UI."""
    merits_data = _prepare_merits_data(task_executions)
    _show_merit_chapters(col, task_executions, merits_data)


def _prepare_merits_data(task_executions: Dict[str, c_schemas.TaskExecution]) -> MeritsData:
    """Prepare merits data from task executions."""
    estrategia_meritos_0 = task_executions.get("estrategia_meritos_0")
    if not estrategia_meritos_0:
        return MeritsData(chapters={})

    merits_chapters = re.findall(r"^##\s+.*?(?=^##\s+|\Z)", estrategia_meritos_0.task_result, re.MULTILINE | re.DOTALL)
    chapters = {}

    for i, chapter in enumerate(merits_chapters):
        if not chapter.strip():
            continue

        chapter_id = f"MMM_{str(i + 1).zfill(2)}"
        chapter_title = chapter.split("\n")[0].replace("##", "").strip()

        args_task = task_executions.get(f"listar_argumentos_da_parte_contraria_capitulo_{chapter_id}")
        laws_task = task_executions.get(f"listar_artigos_e_leis_capitulo_{chapter_id}") or task_executions.get(f"listar_artigos_e_leis_{chapter_id}")
        text_task = task_executions.get(f"formatar_capitulo_merito_{chapter_id}")

        chapters[chapter_id] = MeritChapter(
            id=chapter_id,
            title=chapter_title,
            strategy=chapter,
            arguments=args_task.task_result if args_task else None,
            laws=laws_task.task_result if laws_task else None,
            chapter_text=text_task.task_result if text_task else None,
        )

    return MeritsData(chapters=chapters)


def _calculate_text_area_height(text: str, max_height: int = 1000) -> int:
    """Calculate text area height based on content length and line count.

    Args:
        text: Text content to display
        max_height: Maximum allowed height in pixels

    Returns:
        Calculated height in pixels
    """
    if not text:
        return 150

    # Count lines and characters
    line_count = text.count("\n") + 1
    char_count = len(text)

    # Base height calculation
    # Assume ~25px per line and adjust for long lines
    base_height = line_count * 30
    width_factor = max(1, char_count / (line_count * 80))  # Assume 80 chars per line is standard

    height = int(base_height * width_factor)
    return max(68, min(height, max_height))


def _show_merit_chapters(col: st, task_executions: Dict[str, c_schemas.TaskExecution], merits_data: MeritsData):
    """Extract and display merit chapters with their related information."""
    col.markdown("---")
    col.subheader("Capítulos de Méritos:")
    show_chapter_text = col.checkbox("Mostrar capítulos gerado", value=True, key=f"show_chapter_text_{uuid.uuid4()}")
    for chapter in merits_data.chapters.values():
        _show_single_merit_chapter(col, chapter, task_executions, show_chapter_text)


def _show_single_merit_chapter(col: st, chapter: MeritChapter, task_executions: Dict[str, c_schemas.TaskExecution], show_chapter_text: bool):
    """Display a single merit chapter with all its components."""
    if show_chapter_text:
        left_col, right_col = col.columns([2, 3])
        main_col = left_col

        # Show formatted chapter text in left column
        if chapter.chapter_text:
            with right_col.expander("", expanded=True):
                st.html(chapter.chapter_text.strip("```"))
    else:
        main_col = col

    # Show all chapter information in one expander
    with main_col.expander(f"**{chapter.title.upper()}**", expanded=True):
        # Show strategy
        if chapter.strategy:
            height = _calculate_text_area_height(chapter.strategy)
            st.text_area("📝 Estratégia do Capítulo", value=chapter.strategy, height=height, key=f"strategy_text_{chapter.id}_{uuid.uuid4()}")

        # Show laws and articles
        if chapter.laws:
            height = _calculate_text_area_height(chapter.laws)
            st.text_area("📚 Leis e Artigos Aplicáveis", value=chapter.laws, height=height, key=f"laws_{chapter.id}_{uuid.uuid4()}")

        # Show arguments
        if chapter.arguments:
            height = _calculate_text_area_height(chapter.arguments)
            st.text_area("⚖️ Argumentos da Parte Contrária", value=chapter.arguments, key=f"arguments_{chapter.id}_{uuid.uuid4()}")

        # Show related documents
        docs_key = "relacionar_meritos_com_documentos_0"
        if docs_key in task_executions and task_executions[docs_key].task_result:
            try:
                docs_data = json.loads(task_executions[docs_key].task_result)
                if chapter_docs := docs_data.get("document_relations", {}).get(chapter.id, {}):
                    instructions = chapter_docs.get("instructions", "Sem documentos relacionados")
                    height = _calculate_text_area_height(instructions)
                    st.text_area("📎 Documentos Relacionados", value=instructions, height=height, key=f"docs_{chapter.id}_{uuid.uuid4()}")
            except json.JSONDecodeError:
                pass
