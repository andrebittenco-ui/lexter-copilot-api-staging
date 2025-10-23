import asyncio
import base64
import copy
import io
import json
import re
from typing import Dict, List

import requests

from lexter_copilot import schemas, styles
from lexter_copilot.agents_v2 import base
from lexter_copilot.agents_v2.logic.html_to_lines import html_to_lines
from lexter_copilot.agents_v2.utils import convert_action_to_case, convert_user_inputs_to_case_documents_async
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.crud import cases as cases_crud
from lexter_copilot.external_services.clients import documents_pipeline_client
from lexter_copilot.schemas import cases as case_schemas
from lexter_copilot.styles import StyleType

PAGE_BREAK = '<div class="page-break" style=" page-break-after: always; position: absolute; background-color: #F1F1F1; width: 100%; height: 10px; left: 0; user-select: none; pointer-events: none;"></div><br></br>\n\n'


class Agent(base.BaseAgent):
    def __init__(self, **kwargs):
        super().__init__(agent_location="pieces/agnostic_reply/v7", **kwargs)
        self.STYLES_MAP = styles.STYLES_MAP_4

    def predict(
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateOnePieceAction,
    ) -> schemas.OutputBody:
        """Execute the async prediction function."""
        # Create new event loop for Lambda environment
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            # Run prediction in event loop
            return loop.run_until_complete(self.apredict(input_, action))
        except Exception as e:
            logger.error(f"Error in prediction: {str(e)}")
            raise
        finally:
            # Proper cleanup
            try:
                # Cancel all running tasks
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    task.cancel()

                # Wait for tasks to finish cancellation
                if pending:
                    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))

                loop.run_until_complete(loop.shutdown_asyncgens())
                loop.close()
            except Exception as e:
                logger.error(f"Error cleaning up event loop: {str(e)}")

    async def apredict(
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateOnePieceAction,
    ) -> schemas.OutputBody:
        """Main entry point to process a legal case."""
        try:
            self.case = await self._prepare_case(input_, action)

            # These tasks are run sequentially
            await self._run_initial_tasks()
            await self._classify_evidence()
            await self._process_evidence_instructions()
            await self._run_facts_strategy_tasks()
            await self._run_merits_strategy_tasks()

            # Run facts, merits and requests tasks concurrently
            tasks = [
                self._run_addressing_tasks(),
                self._run_facts_tasks(),
                self._run_merits_tasks(),
                self._run_requests_tasks(),
            ]
            await asyncio.gather(*tasks)

            output = self._prepare_output()

            if cfg.DEBUG_MODE:
                output = await self._handle_debug_mode(output)

            return output

        except Exception as e:
            logger.error(f"Error in apredict: {str(e)}")
            raise

    async def _run_initial_tasks(self):
        """Run the initial set of tasks to gather basic case information."""
        summary_task = self.start_task(self.tasks_cfg["summary_reference_piece"])
        terms_task = self.start_task(self.tasks_cfg["definir_termos_padrao"])
        await asyncio.gather(summary_task, terms_task)

        parties_task = self.start_task(self.tasks_cfg["qualificar_partes_processo"])
        process_type_task = self.start_task(self.tasks_cfg["classificar_tipo_processo"])
        await asyncio.gather(parties_task, process_type_task)

    async def _run_addressing_tasks(self):
        """Run tasks related to addressing section."""
        addressing_task = self.start_task(self.tasks_cfg["elaborar_enderecamento"])
        await asyncio.gather(addressing_task)
        format_addressing_task = self.start_task(self.tasks_cfg["formatar_enderecamento"])
        await asyncio.gather(format_addressing_task)

    async def _classify_evidence(self):
        """Classify evidence documents."""
        classify_evidence_tasks = []
        for doc in self.case.documents:
            if doc.doc_type == "evidence":
                custom_case_dict = copy.deepcopy(self.case.model_dump(exclude_none=True))
                custom_case_dict["document_to_classify"] = doc.model_dump(
                    include={"document_id", "summary", "detailed_description", "case_related_description"}, exclude_none=True
                )
                task_cfg = copy.deepcopy(self.tasks_cfg["classificar_documento_evidencia"])
                task_cfg.iteration = doc.document_id
                classify_evidence_tasks.append(self.start_task(task_cfg, case_dict=custom_case_dict))
        await asyncio.gather(*classify_evidence_tasks)

    async def _process_evidence_instructions(self):
        """Process evidence documents and extract instructions for different sections.

        This method:
        1. Processes classified evidence documents
        2. Sets the following case object attributes:
            - case.instrucoes_enderecamento: Instructions for addressing section
            - case.instrucoes_fatos: Instructions for facts section
            - case.instrucoes_merito: Instructions for merits section

        Each attribute contains formatted instructions that include:
        - Document IDs
        - Document summaries
        - Relevant information extracted from classifications
        """
        if not getattr(self.case, "classificar_documento_evidencia", None):
            return
        instruction_types = ["instrucoes_enderecamento", "instrucoes_fatos", "instrucoes_merito"]
        instructions_by_type = {type_: [] for type_ in instruction_types}

        # Collect instructions from evidence documents
        for doc_id, result in self.case.classificar_documento_evidencia.items():
            try:
                evidence = json.loads(result["output"])
                doc = next((d for d in self.case.documents if d.document_id == doc_id), None)
                if not doc:
                    continue

                doc_info = {k: getattr(doc, k) for k in ["document_id", "summary"]}

                for type_ in instruction_types:
                    if evidence.get(type_):
                        instructions_by_type[type_].append(
                            {
                                "documento": doc_info,
                                "instrucoes": evidence[type_],
                                "informacoes_relevantes": evidence.get("informacoes_relevantes"),
                            }
                        )

            except json.JSONDecodeError:
                continue

        # Format and set instructions for each type
        for type_, instructions in instructions_by_type.items():
            if not instructions:
                setattr(self.case, type_, "")
                continue

            formatted = []
            for item in instructions:
                doc = item["documento"]
                formatted.append(
                    f"ID do documento: {doc['document_id']}\n"
                    f"Resumo: {doc['summary']}\n"
                    f"Instruções: {item['instrucoes']}\n"
                    f"Informações Relevantes: {item['informacoes_relevantes']}\n"
                    f"{'-' * 80}"
                )

            setattr(self.case, type_, "\n".join(formatted))

    async def _run_facts_strategy_tasks(self):
        if getattr(self.case, "instrucoes_fatos", None):
            narrative_task = self.start_task(self.tasks_cfg["estruturar_narrativa_fatica_com_documentos"])
            await narrative_task
        else:
            narrative_task = self.start_task(self.tasks_cfg["estruturar_narrativa_fatica"])
            await narrative_task

    async def _run_facts_tasks(self):
        """Run narrative and facts tasks."""
        if getattr(self.case, "instrucoes_fatos", None):
            facts_chapter_task = self.start_task(self.tasks_cfg["redigir_capitulo_fatos_com_documentos"])
            await facts_chapter_task

            format_facts_task = self.start_task(self.tasks_cfg["formatar_capitulo_fatos_com_documentos"])
            await format_facts_task
        else:
            facts_chapter_task = self.start_task(self.tasks_cfg["redigir_capitulo_fatos"])
            await facts_chapter_task

            format_facts_task = self.start_task(self.tasks_cfg["formatar_capitulo_fatos"])
            await format_facts_task

    async def _run_merits_strategy_tasks(self):
        ref_piece_requests_task = self.start_task(self.tasks_cfg["listar_argumentos_da_parte_contraria"])
        merits_task = self.start_task(self.tasks_cfg["listar_meritos"])
        await asyncio.gather(ref_piece_requests_task, merits_task)

        # self._load_tasks_config()
        merits_strategy_task = self.start_task(self.tasks_cfg["estrategia_meritos"])
        await merits_strategy_task

        merits_chapters_full_ = re.findall(r"^##\s+.*?(?=^##\s+|\Z)", self.case.estrategia_meritos["0"]["output"], re.MULTILINE | re.DOTALL)
        merits_chapters_full = [chapter.strip() for chapter in merits_chapters_full_ if chapter.strip()]
        merits_chapters_full_map = {f"MMM_{str(i + 1).zfill(2)}": chapter for i, chapter in enumerate(merits_chapters_full)}
        self.case.estrategia_meritos_map = merits_chapters_full_map

    async def _run_merits_tasks(self):
        """Run merits related tasks."""
        self._load_tasks_config()
        merits_arguments_tasks = []
        for chapter_id in self.case.estrategia_meritos_map.keys():
            task_cfg = copy.deepcopy(self.tasks_cfg["listar_argumentos_da_parte_contraria_capitulo"])
            task_cfg.iteration = chapter_id
            merits_arguments_tasks.append(self.start_task(task_cfg))
        await asyncio.gather(*merits_arguments_tasks)

        merits_articles_tasks = []
        for chapter_id in self.case.estrategia_meritos_map.keys():
            task_cfg = copy.deepcopy(self.tasks_cfg["listar_artigos_e_leis_capitulo"])
            task_cfg.iteration = chapter_id
            merits_articles_tasks.append(self.start_task(task_cfg))
        await asyncio.gather(*merits_articles_tasks)

        if getattr(self.case, "instrucoes_merito", None):
            relacionar_meritos_com_documentos_task = self.start_task(self.tasks_cfg["relacionar_meritos_com_documentos"])
            await relacionar_meritos_com_documentos_task
            docs_merits_map = json.loads(self.case.relacionar_meritos_com_documentos["0"]["output"])
            docs_merits_map = docs_merits_map.get("document_relations", {})
            for chapter_id, chapter_data in docs_merits_map.items():
                if not chapter_data.get("document_ids"):
                    chapter_data["instructions"] = "Não há documentos relacionados a este capítulo."
                else:
                    instructions = ""
                    if chapter_data.get("rationale"):
                        instructions += f"\nRacional: {chapter_data['rationale']}"
                    instructions += "\nDocumentos:"
                    instructions += "\n----------------------------"
                    for doc_id in chapter_data["document_ids"]:
                        doc = next((d for d in self.case.documents if d.document_id == doc_id), None)
                        if doc:
                            instructions += f"\n- DOC {doc.document_id} - {doc.name}"
                            if doc.summary:
                                instructions += f"\n  Resumo: {doc.summary}"
                            instructions += "\n----------------------------"
                    chapter_data["instructions"] = instructions
            self.case.meritos_documentos_map = docs_merits_map
        else:
            self.case.meritos_documentos_map = {}

        merits_chapters_tasks = []
        for chapter_id in self.case.estrategia_meritos_map.keys():
            has_documents = self.case.meritos_documentos_map.get(chapter_id, {}).get("document_ids", [])
            if has_documents:
                task_cfg = copy.deepcopy(self.tasks_cfg["redigir_capitulo_merito_com_documentos"])
            else:
                task_cfg = copy.deepcopy(self.tasks_cfg["redigir_capitulo_merito"])
            task_cfg.iteration = chapter_id
            merits_chapters_tasks.append(self.start_task(task_cfg))
        await asyncio.gather(*merits_chapters_tasks)

        merits_formatted_chapters_tasks = []
        for chapter_id in self.case.estrategia_meritos_map.keys():
            has_documents = self.case.meritos_documentos_map.get(chapter_id, {}).get("document_ids", [])
            if has_documents:
                task_cfg = copy.deepcopy(self.tasks_cfg["formatar_capitulo_merito_com_documentos"])
            else:
                task_cfg = copy.deepcopy(self.tasks_cfg["formatar_capitulo_merito"])
            task_cfg.iteration = chapter_id
            merits_formatted_chapters_tasks.append(self.start_task(task_cfg))
        await asyncio.gather(*merits_formatted_chapters_tasks)

    async def _run_requests_tasks(self):
        """Run tasks related to requests section."""
        requests_chapter_task = self.start_task(self.tasks_cfg["redigir_capitulo_pedidos"])
        await requests_chapter_task

        format_requests_task = self.start_task(self.tasks_cfg["formatar_capitulo_pedidos"])
        await asyncio.gather(format_requests_task)

    async def _handle_debug_mode(self, output):
        """Handle debug mode specific operations."""
        self.log("Handling debug output")
        action = output.messages[0].actions[0]
        lines = action.lines

        self.log("Adding legal strategy section")
        self._add_legal_strategy_section(lines)

        output_copy = copy.deepcopy(output)
        zip_url = await self._handle_debug_output(output_copy)

        self.log("Adding download link to output")
        self._add_download_link(lines, zip_url)

        return output

    async def _prepare_case(
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateOnePieceAction,
    ) -> case_schemas.Case:
        """Prepare the legal case with initial data and documents."""
        # Try to load existing case first if not overwriting
        if not self.overwrite:
            case_id = input_.header_args.request_id or input_.messages[-1].id
            case = cases_crud.get_case(self.table, case_id, load_documents=True, load_task_executions=True, include_runtime_fields=True)
            if case:
                self.log(f"Loaded existing case: '{case.id}' with {len(case.documents)} documents and {len(case.task_executions)} task executions")
                self.load_configs(input_.header_args, case)
                case.documents = sorted(case.documents, key=lambda x: x.document_id)
                return case

        # If case doesn't exist, create new one
        case = convert_action_to_case(action, input_)
        self.load_configs(input_.header_args, case)
        self.log(f"Processing new case: '{case.id}'")

        # Process all documents together
        documents = []
        if action.evidence_documents:
            evidence_docs = await convert_user_inputs_to_case_documents_async(action.evidence_documents, case.id, "evidence")
            documents.extend(evidence_docs)
        if action.reference_piece:
            reference_docs = await convert_user_inputs_to_case_documents_async([action.reference_piece], case.id, "reference_piece")
            documents.extend(reference_docs)
        case.documents = await self.process_documents(documents)

        # Set basic case fields (not used yet)
        case.reference_piece = action.reference_piece
        case.user_theses = self._prepare_field_str("Tese(s) obrigatória(s) dada(s) pelo usuário (obrigatórias)", action.theses)
        case.user_evidence_text = self._prepare_field_str("Texto de evidências fornecido pelo usuário", action.evidence_text)
        case.user_requests = self._prepare_field_str("Pedidos fornecidos pelo usuário (obrigatórios)", action.requests)
        case.user_preliminary_objections = self._prepare_field_str("Preliminar de contestação fornecida pelo usuário", action.preliminary_objections)

        # Save initial case
        cases_crud.insert_case_documents(self.table, case.documents)
        cases_crud.insert_case(self.table, case)

        case.documents = sorted(case.documents, key=lambda x: x.document_id)
        return case

    def _prepare_output(self) -> schemas.OutputBody:
        """Prepare output for the agent and store it in the case."""
        lines = self._prepare_lines()
        action = schemas.ReplaceEntireDocumentActionFormatted(
            lines=lines,
            stylesMap=self.STYLES_MAP,
        )
        resp_msg = schemas.Message(text="Sua peça foi criada.", actions=[action])
        output = schemas.OutputBody(success=True, messages=[resp_msg])
        return output

    def _prepare_lines(self) -> List[schemas.LineMarkdown]:
        """Prepare lines from task outputs."""
        lines: List[schemas.LineMarkdown] = []

        # Build main document sections
        lines.extend(self._get_addressing_section())
        lines.extend(self._get_facts_section())
        lines.extend(self._get_merits_section())
        lines.extend(self._get_requests_section())

        # Replace document IDs with numbers and add document pages
        lines = self._process_document_references(lines)

        return lines

    def _get_addressing_section(self) -> List[schemas.LineMarkdown]:
        """Get formatted addressing section lines."""
        lines = []
        if hasattr(self.case, "formatar_enderecamento") and "0" in self.case.formatar_enderecamento:
            text = self.case.formatar_enderecamento["0"]["output"].strip("```")
            all_lines = html_to_lines(text)

            # Update first line style
            if len(all_lines) > 0:
                first_line = all_lines[0]
                all_lines[0] = schemas.LineMarkdown(type=styles.ENDERECAMENTO_STYLE.type, text=first_line.text, listId="header_title")

            # Update second line if it contains "processo n" in lowercase
            if len(all_lines) > 1:
                second_line = all_lines[1]
                if "processo n" in second_line.text.lower():
                    all_lines[1] = schemas.LineMarkdown(type=styles.ENDERECAMENTO_STYLE.type, text=second_line.text, listId="header_title")

            lines.extend(all_lines)
            lines.append(schemas.LineMarkdown(type=StyleType.PAGE_BREAK))
        return lines

    def _get_facts_section(self) -> List[schemas.LineMarkdown]:
        """Get formatted facts section lines."""
        lines = []
        if hasattr(self.case, "formatar_capitulo_fatos"):
            facts_sections = sorted(self.case.formatar_capitulo_fatos.items(), key=lambda x: int(x[0]))
            if facts_sections:
                for section_num, section in facts_sections:
                    section_str = section["output"].strip("```").strip()
                    if int(section_num) == 0 and "DOS FATOS" not in section_str:
                        lines.append(schemas.LineMarkdown(type=StyleType.H1, text="DOS FATOS"))
                    lines.extend(html_to_lines(section_str))
                lines.append(schemas.LineMarkdown(type=StyleType.PAGE_BREAK))
        return lines

    def _get_merits_section(self) -> List[schemas.LineMarkdown]:
        """Get formatted merits section lines."""
        lines = []
        if hasattr(self.case, "formatar_capitulo_merito"):
            merits_sections = sorted(self.case.formatar_capitulo_merito.items(), key=lambda x: x[0])
            if merits_sections:
                lines.append(schemas.LineMarkdown(type=StyleType.H1, text="DO MÉRITO"))
                for _, section in merits_sections:
                    lines.extend(html_to_lines(section["output"].strip("```")))
                lines.append(schemas.LineMarkdown(type=StyleType.PAGE_BREAK))
        return lines

    def _get_requests_section(self) -> List[schemas.LineMarkdown]:
        """Get formatted requests section lines."""
        lines = []
        if hasattr(self.case, "formatar_capitulo_pedidos") and "0" in self.case.formatar_capitulo_pedidos:
            lines.extend(html_to_lines(self.case.formatar_capitulo_pedidos["0"]["output"].strip("```")))
        return lines

    def _process_document_references(self, lines: List[schemas.LineMarkdown]) -> List[schemas.LineMarkdown]:
        """Process document references and add document pages."""
        logger.info("Processing document references and adding document pages")

        # Replace document IDs with numbers
        text = "\n".join(line.text for line in lines if line.text)
        ref_docs_map = self._map_referenced_document_ids_to_numbers(text)
        logger.info(f"Found {len(ref_docs_map)} document references to process")

        for doc_num, doc_original_id in ref_docs_map.items():
            logger.debug(f"Processing document {doc_num} (original ID: {doc_original_id})")

            # Replace IDs in text
            for line in lines:
                if line.text:
                    line.text = line.text.replace(doc_original_id, doc_num)

            # Add document pages
            doc = [doc for doc in self.case.documents if doc.document_id == doc_original_id][0]
            logger.debug(f"Adding pages for document {doc_num} ({doc.name})")
            lines.extend(self._get_document_page_lines(doc_num, doc))

        logger.info("Finished processing document references")
        return lines

    def _get_document_page_lines(self, doc_num: str, doc: case_schemas.CaseDocument) -> List[schemas.LineMarkdown]:
        """Get document page lines with images."""
        doc_name = doc.name.rsplit(".", 1)[0]
        annexes_lines = [
            schemas.LineMarkdown(type=StyleType.PAGE_BREAK),
            schemas.LineMarkdown(type=StyleType.DOC_TAB_BREAK, tabName=doc_name),
            schemas.LineMarkdown(type=StyleType.H1, text=f"DOC. {doc_num}"),
            schemas.LineMarkdown(type=StyleType.H2, text=doc_name),
        ]

        for i, image in enumerate(doc.images):
            try:
                img_name = f"{doc_name}_{i}.png"
                upld_url = documents_pipeline_client.post_documents_upload_url(img_name)
                buffered = io.BytesIO()
                image.save(buffered, format="PNG")
                bytes_data = buffered.getvalue()

                resp_put = requests.put(upld_url["url"], data=bytes_data)
                resp_put.raise_for_status()

                # Post image to get upload URL
                response = documents_pipeline_client.post_image(
                    company_id=self.header_args.company_id or "test",
                    user_id=self.header_args.user_id or "test",
                    name=img_name,
                    location=upld_url["location"],
                    skip_processing=True,
                )
                annexes_lines.append(schemas.LineMarkdown(type=StyleType.PAGE_BREAK))
                annexes_lines.append(
                    schemas.LineMarkdown(
                        type=StyleType.IMAGE,
                        document_id=response["document_id"],
                        location=upld_url["location"],
                    ),
                )
            except Exception as e:
                self.log(f"Error processing image {i} for document {doc_num}: {str(e)}")
        return annexes_lines

    async def _handle_debug_output(self, output_copy: schemas.OutputBody) -> str:
        """Handle debug mode output processing including QA tasks and file exports.

        This method:
        1. Adds debug information to the output lines
        2. Converts lines to HTML
        3. Runs QA tasks
        4. Exports and uploads case files to S3

        Args:
            output: The output object to process
        """
        self.log("Starting debug output processing")

        # Get action and lines from output
        action = output_copy.messages[0].actions[0]
        lines = action.lines
        self.log(f"Processing {len(lines)} output lines")

        # Generate S3 paths for zip file
        zip_bucket = cfg.BUCKET_ML_WORKER
        zip_key = self._get_zip_file_key()
        self.log(f"Generated S3 path: s3://{zip_bucket}/{zip_key}")
        zip_url = self._generate_zip_download_url(zip_bucket, zip_key)
        self.log("Generated presigned URL with 1 hour expiry")

        # Convert lines to HTML and update action
        self.log("Converting lines to HTML")
        action.html_str = self._convert_lines_and_styles_to_html(lines)

        # Save output to case
        self.log(f"Saving output to case attribute: {self.__full_name__}")
        setattr(self.case, self.__full_name__, output_copy)

        # Run QA and export files
        if cfg.RUN_QA_TASKS:
            self.log("Running QA tasks")
            await self._run_qa_tasks()
        self.log("Exporting case files")
        zip_path = self.save_and_export_case(export_all_files=True)

        # Upload zip file to S3
        self.log(f"Exported case to {zip_path.name}")

        self.log(f"Uploading zip file to S3: s3://{zip_bucket}/{zip_key}")
        self.s3_client.upload_file(zip_path, zip_bucket, zip_key)
        self.log(f"Successfully uploaded case to s3://{zip_bucket}/{zip_key}")

        return zip_url

    def _add_legal_strategy_section(self, lines: List[schemas.LineMarkdown]) -> None:
        """Add legal strategy section to output lines if available."""
        if hasattr(self.case, "estrategia_meritos") and "0" in self.case.estrategia_meritos:
            lines.append(schemas.LineMarkdown(type=StyleType.PAGE_BREAK))
            lines.append(schemas.LineMarkdown(type=StyleType.H2, text="ESTRATÉGIA (DEBUG MODE)"))
            lines.extend(html_to_lines(self.case.estrategia_meritos["0"]["output"].strip("```")))

    def _get_zip_file_key(self) -> str:
        """Generate S3 key for zip file."""
        return f"lexter_copilot/agents_v2/pieces/agnostic_reply/v7/{self.case.id}.zip"

    def _generate_zip_download_url(self, bucket: str, key: str) -> str:
        """Generate presigned download URL for zip file."""
        return self.s3_client.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=7 * 24 * 3600)

    def _add_download_link(self, lines: List[schemas.LineMarkdown], url: str) -> None:
        """Add download link to output lines."""
        lines.append(
            schemas.LineMarkdown(
                type=StyleType.P, text=f"[DEBUG] Você pode baixar a versão completa da peça com todos os arquivos de debug no link:\n{url}"
            )
        )

    def _convert_lines_and_styles_to_html(self, lines: List[schemas.LineMarkdown]) -> str:
        html_elements = []
        images_signed_urls_map = self._get_signed_urls_for_images(lines)

        for line in lines:
            if line.type == StyleType.PAGE_BREAK:
                html_elements.append(PAGE_BREAK)
                continue

            if line.type == StyleType.DOC_TAB_BREAK:
                continue

            if line.type == StyleType.IMAGE:
                html_elements.append(self._process_image_line(line, images_signed_urls_map))
                continue

            line_style = self.STYLES_MAP.get(line.type.value)
            if not line_style:
                continue

            html_elements.append(self._create_html_element(line, line_style))

        html_content = "\n".join(html_elements)
        return self._wrap_html_template(html_content)

    def _get_signed_urls_for_images(self, lines: List[schemas.LineMarkdown]) -> Dict[str, str]:
        image_locations = [line.location for line in lines if line.type == StyleType.IMAGE]
        if not image_locations:
            return {}
        signed_urls = documents_pipeline_client.get_images_presigned_urls(image_locations)
        return dict(zip(image_locations, signed_urls))

    def _process_image_line(self, line: schemas.LineMarkdown, signed_urls_map: Dict[str, str]) -> str:
        try:
            signed_url = signed_urls_map[line.location]
            response = requests.get(signed_url)
            response.raise_for_status()
            img_str = base64.b64encode(response.content).decode()
            return (
                f'<div style="text-align: center;">'
                f'<img src="data:image/png;base64,{img_str}" '
                f'style="max-width: 100%; max-height: 100vh;"/>'
                f"</div>"
            )
        except Exception as e:
            self.log(f"Error processing image from location {line.location}: {str(e)}")
            return ""

    def _create_html_element(self, line: schemas.LineMarkdown, style: schemas.Style) -> str:
        css = self._get_css_properties(style)
        html_tag = "h1" if line.type in [StyleType.H1, StyleType.H2] else "p"
        style_attr = f' style="{"; ".join(css)}"' if css else ""
        text = line.text or ""
        return f"<{html_tag}{style_attr}>{text}</{html_tag}>"

    def _get_css_properties(self, style: schemas.Style) -> List[str]:
        css = []
        if style.alignment:
            css.append(f"text-align: {style.alignment.value}")
        if style.font_size:
            css.append(f"font-size: {style.font_size}pt")
        if style.font_name:
            css.append(f"font-family: {style.font_name}")
        if style.bold:
            css.append("font-weight: bold")
        if style.underline:
            css.append("text-decoration: underline")
        if style.uppercase:
            css.append("text-transform: uppercase")
        if style.padding_left:
            css.append(f"padding-left: {style.padding_left}px")
        if style.line_height:
            css.append(f"line-height: {style.line_height}")
        if style.lines_after:
            css.append(f"margin-bottom: {style.lines_after}em")
        return css

    def _wrap_html_template(self, html_content: str) -> str:
        """Wraps content in HTML template with basic styling.

        Args:
            content: HTML content to wrap

        Returns:
            Complete HTML document as string
        """
        return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <title>Petição Inicial</title>
    <style>
        body {{
            max-width: 1200px;
            margin: 0 auto;
        }}
    </style>
</head>
<body>
{html_content}
</body>
</html>"""

    def _map_referenced_document_ids_to_numbers(self, content: str) -> Dict[str, str]:
        """Maps document IDs that are referenced in the content to numbered keys (01, 02, etc).
        Documents are numbered based on order of first appearance in content.

        Args:
            content: Text content containing document ID references

        Returns:
            Dictionary mapping numbered keys to referenced document IDs (e.g. {'01': 'DDD_abc123'})
        """
        referenced_docs = []

        # Get documents and their first positions
        for document in self.case.documents:
            if document.document_id in content:
                pos = content.index(document.document_id)
                referenced_docs.append((pos, document.document_id))

        # Sort by position of first appearance
        referenced_docs.sort(key=lambda x: x[0])

        # Create mapping with ordered numbers
        referenced_doc_mapping = {}
        for i, (_, doc_id) in enumerate(referenced_docs, 1):
            numbered_key = f"{i:02d}"
            referenced_doc_mapping[numbered_key] = doc_id

        return referenced_doc_mapping


if __name__ == "__main__":
    from lexter_copilot.agents_v2 import helper

    # Initialize agent
    agent = Agent(overwrite=False, tasks_cfg_overwrite=True)
    self = agent

    # Get inputs from case
    request_id = "1ccd61d30e5d49069b3d23a2eb89fee1"
    input_, action = helper.get_inputs_from_request_id_in_db(request_id)

    # Run prediction
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(agent.apredict(input_, action))
    loop.close()
