import json
from pathlib import Path

from docx import Document

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.schemas.base import HeaderArgs


class DocumentPlaceholderManager:
    """Manages placeholder operations in Word documents."""

    def __init__(self, input_fpath: Path):
        """
        Initialize the manager with an input document.
        Args:
            input_file: Path to the input .docx file.
        """
        self.doc = Document(input_fpath)
        self.input_file = input_fpath
        logger.info(f"Initialized DocumentPlaceholderManager with file: {input_fpath}")

    def replace_placeholders(self, output_path: str, user_info: str | dict):
        """
        Replace placeholders in the document and review all text for gender consistency.
        Args:
            output_path (str): Path to save the updated .docx file.
            user_info (dict): Dictionary containing user details such as name, CPF, gender (optional), and role (optional).
        Returns:
            bool: True if operation was successful.
        """
        logger.info(f"Starting document processing for output: {output_path}")

        if isinstance(user_info, str):
            try:
                user_info = json.loads(user_info)
                logger.info("Successfully parsed user_info from string to dictionary")
            except json.JSONDecodeError:
                user_info = {}
                logger.warning("Failed to parse user_info string, using empty dictionary")

        user_info.setdefault("gender", "")
        user_info.setdefault("role", "")

        # Build document structure with ALL paragraphs
        document_structure = self._build_document_structure()
        logger.info(f"Built document structure with {len(document_structure)} paragraphs")

        # Process entire document with LLM
        max_retries = 3
        processed_structure = None
        while max_retries > 0 and not processed_structure:
            processed_structure = self._process_document_with_llm(document_structure, user_info)
            max_retries -= 1

        # Apply processed structure back to document
        if processed_structure:
            self._apply_processed_structure(processed_structure)
            logger.info("Successfully applied processed structure to document")
        else:
            logger.error("Failed to process document structure, document remains unchanged")

        # Save the document
        try:
            self.doc.save(output_path)
            logger.info(f"Document processing completed successfully. Saved to: {output_path}")
        except Exception as e:
            logger.error(f"Failed to save document: {e}")
            return None
        return output_path

    def _build_document_structure(self):
        """
        Build a structured representation of the entire document, including ALL paragraphs.

        Returns:
            list: List of paragraph dictionaries, each containing runs and metadata
        """
        document_structure = []

        # Process all paragraphs in the document
        for index, paragraph in enumerate(self.doc.paragraphs):
            # Include even empty paragraphs to maintain structure
            is_empty = not paragraph.text.strip()

            # Determine if paragraph contains placeholders by checking for [[[ ]]] pattern
            has_placeholders = "[[[" in paragraph.text and "]]]" in paragraph.text

            # Extract runs with their formatting
            runs = [
                {
                    "text": run.text if run.text.strip() else "",
                    "bold": run.bold,
                    "italic": run.italic,
                    "underline": run.underline,
                }
                for run in paragraph.runs
            ]

            # If no runs but paragraph exists, add an empty run to maintain structure
            if not runs and not is_empty:
                runs = [{"text": paragraph.text, "bold": None, "italic": None, "underline": None}]
            elif not runs and is_empty:
                runs = [{"text": "", "bold": None, "italic": None, "underline": None}]

            # Add paragraph to document structure
            document_structure.append({"paragraph_index": index, "has_placeholders": has_placeholders, "is_empty": is_empty, "runs": runs})

        return document_structure

    def _process_document_with_llm(self, document_structure, user_info):
        """
        Process the entire document structure with LLM in a single call.

        Args:
            document_structure (list): The structured document content
            user_info (dict): User information for replacements

        Returns:
            list: Processed document structure
        """
        logger.info("Sending entire document to LLM for processing")

        system_message = llm_schemas.Message(
            role="system",
            content="""
                You are an expert in Brazilian legal document processing tasked with performing intelligent placeholder substitution and gender consistency adjustments in structured legal documents.

                # DEFINITIONS
                A placeholder is a specific piece of text in a document intended to be replaced with custom user-provided information. Typical placeholders include but are not limited to: name (NOME), CPF, RG, Carteira de Identidade Nacional (CIN), address (ENDEREÇO), nationality (nacionalidade), marital status (estado civil), profession (profissão), bank details, and postal code (CEP). A single run of text may contain multiple placeholders. For example, in a run like "[[[NOME, nacionalidade, CPF]]]", you have three distinct placeholders: NOME, nacionalidade, and CPF.

                # DOCUMENT STRUCTURE
                You will receive a JSON array of paragraph objects. Each paragraph contains:
                1. "paragraph_index": Sequential number indicating paragraph position
                2. "has_placeholders": Boolean flag for paragraphs containing placeholders
                3. "is_empty": Boolean indicating empty paragraphs (formatting only)
                4. "runs": Array of text segments with individual formatting properties (text, bold, italic, underline)

                # FORMATTING EXPLANATION
                The "runs" array divides each paragraph into separately formatted text segments. Each run maintains its own styling attributes (bold, italic, underline). This division preserves mixed formatting within single paragraphs. You must maintain this exact structure in your output.

                # REQUIRED OPERATIONS

                ## 1. PLACEHOLDER REPLACEMENT
                For paragraphs where "has_placeholders" is true:
                - Identify placeholders clearly (e.g., NOME, CPF, ENDEREÇO, etc.) in each run
                - Replace placeholders with corresponding values from the user_info object
                - Mantain spacing correctly
                - If user_info lacks a required field, just remove the placeholder"
                - Ensure proper gender agreement in all replacements based on user's gender
                - CRITICAL: Maintain the exact number and formatting attributes of the original runs

                ## 2. GENDER CONSISTENCY
                For all paragraphs (with or without placeholders):
                - Modify gender-specific terms that directly reference the user to match user.gender
                - Male: "O CONTRATANTE", "contratado", "ele", "inscrito", etc.
                - Female: "A CONTRATANTE", "contratada", "ela", "inscrita", etc.
                - ONLY modify terms directly referring to the user/client
                - DO NOT modify terms referring to the law firm, legal entities, or generic language
                - Preserve all original formatting while making these changes

                # CRITICAL REQUIREMENTS

                1. OUTPUT STRUCTURE
                - Return a valid JSON object with EXACTLY the same structure as input
                - Include ALL paragraphs, including empty ones
                - Maintain all original paragraph_index values
                - Preserve the exact number and sequence of runs with their original formatting attributes
                - Do not add explanatory text or commentary to your response

                2. GENDER ADJUSTMENT EXAMPLES
                - Male user: "O CONTRATANTE", "o cliente", "contratado", "inscrito", "ele", "seu"
                - Female user: "A CONTRATANTE", "a cliente", "contratada", "inscrita", "ela", "sua"
                - Adjust articles, pronouns, and adjectives accordingly
                - Only modify terms directly referring to the user

                3. DO NOT MODIFY
                - Legal terminology not directly referencing the user
                - Company/law firm references (regardless of gender)
                - Empty paragraphs or purely formatting runs
                - The original document structure

                4. PLACEHOLDER IDENTIFICATION
                - Look for standard placeholders like: NOME, CPF, RG, ENDEREÇO, TELEFONE, nacionalidade, estado civil, profissão, CEP, etc.
                - Also identify variations: [NOME], {CPF}, <<ENDEREÇO>>, etc.
                - Match placeholders to user_info fields using semantic understanding, not just exact matches

                # EXECUTION PRIORITY
                1. First identify all paragraphs with placeholders
                2. Replace placeholders with appropriate user information
                3. Then scan all paragraphs for gender-specific terms referring to the user
                4. Adjust those terms for proper gender agreement
                5. Verify the output maintains exact original structure before returning

                Return the complete document structure with all required modifications, preserving the exact format of the input JSON.
                DO NOT RETURN explanatory text or additional information in your response.
            """,
        )

        user_prompt_content = f"""
            DOCUMENT STRUCTURE:
            ```
            {json.dumps(document_structure, indent=2)}
            ```

            USER DETAILS:
            ```
            {json.dumps(user_info, indent=2)}
            ```
        """

        user_message = llm_schemas.Message(role="user", content=user_prompt_content)
        messages = [system_message, user_message]

        sample_headers = HeaderArgs.model_validate({})

        try:
            response = try_call_load_balancer_proxy(
                filtered_messages=messages,
                base_agent=None,
                params=llm_schemas.ChatParameters(deployment_name="gpt-4.1", temperature=0, timeout=600),
                header_args=sample_headers,
                action="document_processing",
                external_id="document_processing",
                base_metadata_dict={
                    "tags": ["document_processing"],
                    "trace_id": "document-processing-trace",
                    "session_id": "test-session-id",
                    "trace_user_id": "ivan-test",
                },
            )
            logger.info(f"Response: {response}")

            import re

            if response.chat_completion:
                response_content = response.chat_completion.choices[0].message.content
            else:
                response_content = ""

            # Extract JSON from the response
            cleaned_response = re.sub(r"```json|```", "", response_content).strip()

            try:
                result = json.loads(cleaned_response)
                logger.info("Successfully processed entire document structure with LLM")
                return result
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
                logger.error(f"Response content: {cleaned_response}")
                return None

        except Exception as e:
            logger.error(f"Error in LLM document processing: {str(e)}")
            logger.error(f"Response content: {response_content if 'response_content' in locals() else 'No response'}")
            return None  # Return None to indicate failure

    def _apply_processed_structure(self, processed_structure):
        """
        Apply the processed document structure back to the Word document.

        Args:
            processed_structure (list): The processed document structure
        """
        logger.info("Applying processed structure to document")

        # Create a mapping from paragraph_index to processed paragraph
        processed_map = {p["paragraph_index"]: p for p in processed_structure}

        # Apply changes to each paragraph
        paragraphs_modified = 0
        for index, paragraph in enumerate(self.doc.paragraphs):
            if index not in processed_map:
                logger.warning(f"Paragraph index {index} not found in processed structure")
                continue

            processed_paragraph = processed_map[index]

            # Skip empty paragraphs
            if processed_paragraph.get("is_empty", False):
                continue

            processed_runs = processed_paragraph["runs"]

            # Clear the paragraph and add the processed runs
            paragraph.clear()

            for run_dict in processed_runs:
                text = run_dict.get("text", "")

                text = text.replace("[[[", "").replace("]]]", "").strip()

                if not text:
                    continue

                # Add run with proper formatting
                run = paragraph.add_run(text)
                run.bold = run_dict.get("bold", False)
                run.italic = run_dict.get("italic", False)
                run.underline = run_dict.get("underline", False)

            paragraphs_modified += 1

        logger.info(f"Applied changes to {paragraphs_modified} paragraphs")


if __name__ == "__main__":
    input_fpath = Path(
        "/workspaces/lexter-copilot-api/lexter_copilot/agents/communication/laas_whatsapp_internal/assets/documents/lara_contract.docx"
    )
    output_fpath = Path("lexter_copilot/agents/communication/laas_whatsapp_internal/assets/documents/contract_output.docx")
    user_info = {
        "name": "Romulo Ferrer",
        "nationality": "Brasileiro",
        "maritalStatus": "Casado",
        "rg": "1234567890",
        "cpf": "01234567890",
        "occupation": "Engenheiro",
        "streetName": "Rua das Flores",
        "houseNumber": "123",
        "complement": "Apto 101",
        "neighborhood": "Jardim",
        "zipCode": "1234567890",
        "city": "São Paulo",
        "state": "SP",
        "airline": "LATAM",
        "phone_number": "1234567890",
        "partner_id": "1234567890",
    }
    document_placeholder_manager = DocumentPlaceholderManager(input_fpath)
    document_placeholder_manager.replace_placeholders(output_fpath, user_info)
