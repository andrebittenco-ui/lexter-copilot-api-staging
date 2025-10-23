# TODO: Break and refactor this file so it doesnt depend on the whole project
import re
from typing import Dict, List, Optional

import tiktoken

import lexter_copilot
from lexter_copilot import schemas, styles, styles_contestation
from lexter_copilot.external_services.lexter_nlp_light.utils import get_hash_from_str
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

TAG_NAMES = ["page", "header", "footer", "body"]


def normalize_text(
    text: str,
    max_len: Optional[int] = None,
) -> str:
    text = remove_tags_from_str(text)
    text = strip_text_and_empty_lines(text)
    return text[:max_len]


def remove_tags_from_str(text: str, tag_names: List[str] = TAG_NAMES) -> str:
    tag_pattern = "|".join(f"</?{tag}[^>]*>" for tag in tag_names)
    return re.sub(tag_pattern, "", text, flags=re.IGNORECASE)


def strip_text_and_empty_lines(text: str) -> str:
    return "\n".join([i.strip() for i in text.splitlines() if i.strip()])


def num_tokens_from_string(string: str, encoding_name: str) -> int:
    encoding = tiktoken.encoding_for_model(encoding_name)
    num_tokens = len(encoding.encode(string))
    return num_tokens


GPT_35 = "gpt-3.5-turbo"


def prepare_external_id(
    prefix: str,
    llm_msgs: List[Dict[str, str]],
    chat_parameters: llm.schemas.ChatParameters,
):
    """
    Prepares a deterministic external_id for the llm input.
    Uses the prefix, the hash of the llm_msgs and the hash of the chat_parameters.
    The external_id is limited to 80 characters (32 + 32 + 2).
        Each hash is 32 characters long.
        The prefix must be less than 15 characters.
    """
    assert len(prefix) < 15, "Prefix must be less than 14 characters"
    return "{}-{}-{}".format(
        prefix,
        get_hash_from_str(str(llm_msgs)),
        get_hash_from_str(str(chat_parameters) + lexter_copilot.__version__),
    )


def clean_title(text: str) -> str:
    text = text.replace("\n", "")
    text = text.replace("#", "")
    text = text.replace("*", "")
    text = re.sub("SUBCAPÍTULO:", "", text, flags=re.I)
    text = re.sub("SUBCAPITULO:", "", text, flags=re.I)
    text = re.sub("SUBCAPÍTULO", "", text, flags=re.I)
    text = re.sub("SUBCAPITULO", "", text, flags=re.I)
    text = re.sub("TÍTULO:", "", text, flags=re.I)
    text = re.sub("TITULO:", "", text, flags=re.I)
    text = re.sub("TÍTULO", "", text, flags=re.I)
    text = re.sub("TITULO", "", text, flags=re.I)
    text = text.strip()
    return text


def check_text_is_fatos_header(text: str) -> bool:
    is_fatos_header = "DOS FATOS".lower() in text.lower()
    return is_fatos_header


def check_text_is_merito_header(text: str) -> bool:
    is_merito_header = "DO MÉRITO" in text or "MÉRITO" in text
    return is_merito_header


def check_text_is_pedido_header(text: str) -> bool:
    is_pedido_header = "PEDIDOS" in text
    return is_pedido_header


def prepare_pedidos_lines(pedidos: str) -> List[schemas.LineContestation]:
    """
    Prepare pedidos lines from pedidos text.
    Start with a header line.
    If the first text line is a header, ignore it.
    Then, add the rest of the lines as p style lines.
    """
    pedidos_ = pedidos.replace("**", "")
    text_lines = pedidos_.split("\n")

    pedidos_lines = [prep_header_line("DOS PEDIDOS")]

    if check_text_is_pedido_header(text_lines[0]):
        text_lines = text_lines[1:]

    for text in text_lines:
        if text == "":
            continue
        else:
            pedidos_lines.append(prep_p_style_line(text.replace("**", "").strip()))

    return pedidos_lines


def prep_header_line(text: str) -> schemas.LineContestation:
    return schemas.LineContestation(
        type=styles_contestation.H1_STYLE.type,
        text=text,
        listId="header_title",
    )


def prep_subheader_line(text: str) -> schemas.LineContestation:
    if check_if_first_word_is_roman_number(text):
        text = " ".join(text.split()[1:])

    if check_if_first_word_is_number(text):
        text = " ".join(text.split()[1:])

    if check_if_first_word_is_hifen(text):
        text = " ".join(text.split()[1:])

    text = text.strip()

    return schemas.LineContestation(
        type=styles_contestation.H2_STYLE.type,
        text=text,
        listId="subheader_title",
    )


def prep_p_style_line(text: str) -> schemas.LineContestation:
    return schemas.LineContestation(
        type=styles_contestation.P_STYLE.type,
        text=text,
        listId="P_STYLE",
    )


def prep_appeal_p_style_line(text: str) -> schemas.LineContestation:
    return schemas.LineContestation(
        type=styles_contestation.APPEAL_P_STYLE.type,
        text=text,
        listId="P_STYLE",
    )


def prep_endere_header_style_line(text: str) -> schemas.LineContestation:
    return schemas.LineContestation(
        type=styles_contestation.ENDERECAMENTO_STYLE.type,
        text=text,
        listId="header_title",
    )


def prepare_fatos_lines(fatos: str) -> List[schemas.LineContestation]:
    """
    Prepare fatos lines from fatos text.
    Start with a header line.
    If the first text line is a header, ignore it.
    Then, add the rest of the lines as p style lines.
    """
    fatos_ = fatos.replace("**", "")
    text_lines = fatos_.split("\n")

    fatos_lines = [prep_header_line("DOS FATOS")]

    if check_text_is_fatos_header(text_lines[0]):
        text_lines = text_lines[1:]

    for text in text_lines:
        if text == "":
            continue
        else:
            fatos_lines.append(prep_p_style_line(text.replace("**", "").strip()))
    return fatos_lines


def prepare_meritos_lines(meritos: Dict[str, str]) -> List[schemas.LineContestation]:
    """
    Prepare meritos lines from meritos text.
    Start with a header line.
    Then, add the lines from each merito.
    """
    meritos_lines = [prep_header_line("DO MÉRITO")]
    for merito in meritos.values():
        merito_lines = prepare_merito_lines(merito)
        meritos_lines += merito_lines
    return meritos_lines


def prepare_merito_lines(merito: str) -> List[schemas.LineContestation]:
    """
    Prepares "merito" text lines for contestation.
    Skips header if present.
    Treats first text line as subheader.
    Converts remaining text lines to p style.
    """
    text_lines = merito.split("\n")

    merito_lines = []

    if check_text_is_merito_header(text_lines[0]):
        text_lines = text_lines[1:]

    text_lines = [line for line in text_lines if line.strip()]

    merito_lines.append(prep_subheader_line(clean_title(text_lines[0])))

    for text in text_lines[1:]:
        merito_lines.append(prep_p_style_line(text.replace("**", "").strip()))
    return merito_lines


def prepare_contrato_lines(contrato: str) -> List[schemas.LineContestation]:
    """
    Prepare contrato lines from contrato text.
    Start with a header line.
    If the first text line is a header, ignore it.
    Then, add the rest of the lines as p style lines.
    """
    contrato_ = contrato.replace("**", "")
    text_lines = contrato_.split("\n")

    contrato_lines = [prep_header_line("DO CONTRATO DE TRABALHO")]

    if check_text_is_contrato_header(text_lines[0]):
        text_lines = text_lines[1:]

    for text in text_lines:
        if text == "":
            continue
        else:
            contrato_lines.append(prep_p_style_line(text.replace("**", "").strip()))
    return contrato_lines


def check_text_is_contrato_header(text: str) -> bool:
    is_contrato_header = "DO CONTRATO".lower() in text.lower()
    return is_contrato_header


def prepare_reasons_lines(reasons: Dict[str, str]) -> List[schemas.LineContestation]:
    """
    Prepare reasons lines from reasons text.
    Start with a header line.
    Then, add the lines from each reason.
    """
    reasons_lines = [prep_header_line("DAS RAZÕES RECURSAIS")]
    for key, reason in reasons.items():
        if key == "razao_1":  # Razao um possui um preambulo, separando ele que é praticamente hardcodado
            aux_reasons = reason.split("\n")
            aux_reasons = [line for line in aux_reasons if (line.strip()) and ("RECURSO ORDINÁRIO" not in line)]
            reason_preamb = "\n".join(aux_reasons[0:5])
            reason = "\n".join(aux_reasons[5:])

            reason_lines = prepare_reason_lines(reason_preamb)
            reasons_lines += reason_lines

        reason_lines = prepare_reason_lines(reason)
        reasons_lines += reason_lines
    return reasons_lines


def prepare_reasons_lines_appeal(reasons: Dict[str, str]) -> List[schemas.LineContestation]:
    """
    Prepare reasons lines from reasons text.
    Start with a header line.
    Then, add the lines from each reason.
    """
    reasons_lines = []
    for reason in reasons.values():
        reason_lines = prepare_reason_lines(reason)
        reasons_lines += reason_lines
    return reasons_lines


def prepare_reason_lines(reason: str) -> List[schemas.LineContestation]:
    """
    Prepares "reason" text lines for ordinary appeal.
    Skips header if present.
    Treats first text line as subheader.
    Converts remaining text lines to p style.
    """
    text_lines = reason.split("\n")

    reason_lines = []

    if check_text_is_reason_header(text_lines[0]):
        text_lines = text_lines[1:]

    text_lines = [line for line in text_lines if line.strip()]

    reason_lines.append(prep_subheader_line(clean_title(text_lines[0])))

    for text in text_lines[1:]:
        if text:
            reason_lines.append(prep_p_style_line(text.replace("**", "").strip()))
    return reason_lines


def check_text_is_reason_header(text: str) -> bool:
    is_reason_header = "DAS RAZÕES RECURSAIS".lower() in text.lower()
    return is_reason_header


ROMAN_CONSTANTS = [
    "I",
    "II",
    "III",
    "IV",
    "V",
    "VI",
    "VII",
    "VIII",
    "IX",
    "X",
    "XX",
    "XXX",
    "XL",
    "L",
    "LX",
    "LXX",
    "LXXX",
    "XC",
    "C",
    "CC",
    "CCC",
    "CD",
    "D",
    "DC",
    "DCC",
    "DCCC",
    "CM",
    "M",
    "MM",
    "MMM",
]


def check_if_first_word_is_roman_number(text: str) -> bool:
    if not text.strip():
        return False

    first_word = text.split()[0]

    if "." in first_word:
        first_word = first_word.split(".")[0]  # Remover casos III.1
    elif ":" in first_word:
        first_word = first_word.split(":")[0]  # Remover casos III: Text

    is_roman_number = first_word in ROMAN_CONSTANTS

    return is_roman_number


def check_if_first_word_is_number(text: str) -> bool:
    if not text.strip():
        return False

    first_word = text.split()[0]

    if "." in first_word:
        first_word = first_word.split(".")[0]  # Remover casos como 1.
    elif ":" in first_word:
        first_word = first_word.split(":")[0]  # Remover casos como 1: Text

    is_number = first_word.isdigit()

    return is_number


def check_if_first_word_is_hifen(text: str) -> bool:
    if not text.strip():
        return False

    first_word = text.split()[0]

    is_hifen = first_word == "–"

    return is_hifen


def prepare_reason_preamble_lines(
    reason_preamble: str,
) -> List[schemas.LineContestation]:
    """
    Prepare pedidos lines from pedidos text.
    All lines as p style lines.
    """
    reason_preamble_ = reason_preamble.replace("**", "")
    text_lines = reason_preamble_.split("\n")

    text_lines = [line for line in text_lines if line.strip()]

    reason_preamble_lines = []

    for text in text_lines:
        if "RAZÕES DE RECURSO" in text:
            reason_preamble_lines.append(prep_p_style_line(text.replace("**", "").strip()))
        if "RAZÕES DE APELAÇÃO" in text:
            reason_preamble_lines.append(prep_subheader_line(text.replace("**", "").strip()))
        elif "EGRÉGIO TRIBUNAL" in text:
            reason_preamble_lines.append(prep_header_line(text.replace("**", "").strip()))
        elif "Com a devida" in text:
            reason_preamble_lines.append(prep_p_style_line(""))
            reason_preamble_lines.append(prep_p_style_line(text.replace("**", "").strip()))
        else:
            reason_preamble_lines.append(prep_appeal_p_style_line(text.replace("**", "").strip()))

    return reason_preamble_lines


def prepare_requests_lines(requests: str) -> List[schemas.LineContestation]:
    """
    Prepare pedidos lines from pedidos text.
    Start with a header line.
    If the first text line is a header, ignore it.
    Then, add the rest of the lines as p style lines.
    """
    requests_ = requests.replace("**", "")
    text_lines = requests_.split("\n")

    requests_lines = [prep_header_line(clean_title(text_lines[0]))]

    text_lines = text_lines[1:]

    text_lines = [line for line in text_lines if line.strip()]

    for text in text_lines:
        requests_lines.append(prep_p_style_line(text.replace("**", "").strip()))

    return requests_lines


def if_other_get_content(text: str) -> str:
    if text.startswith("outros: "):
        text = text[8:].strip()
    return text


def prep_markdown_action_style_line(text: str) -> schemas.LineMarkdown:
    return schemas.LineMarkdown(
        type=styles.ACTION_TITLE_STYLE.type,
        text=text,
        listId="ACTION_STYLE",
    )


def prep_markdown_p_style_line(text: str) -> schemas.LineMarkdown:
    return schemas.LineMarkdown(
        type=styles.P_STYLE.type,
        text=text,
        listId="P_STYLE",
    )


def prep_markdown_addressing_header_line(text: str) -> schemas.LineMarkdown:
    type = styles.ENDERECAMENTO_STYLE.type

    text = clean_markdown(text)

    return schemas.LineMarkdown(
        type=type,
        text=text,
        listId="header_title",
    )


def prep_markdown_process_style_line(text: str) -> schemas.LineMarkdown:
    return schemas.LineMarkdown(
        type=styles.PROCESS_ADDRESSING.type,
        text=text,
        listId="PROCESS_STYLE",
    )


def prep_markdown_header_line(text: str, clean_numbers: bool = True) -> schemas.LineMarkdown:
    if clean_numbers is True:
        if check_if_first_word_is_roman_number(text):
            text = " ".join(text.split()[1:])

        if check_if_first_word_is_number(text):
            text = " ".join(text.split()[1:])

        if check_if_first_word_is_hifen(text):
            text = " ".join(text.split()[1:])

    text = text.strip()

    return schemas.LineMarkdown(
        type=styles.H1_STYLE.type,
        text=text,
        listId="header",
    )


def clean_markdown(text: str) -> str:
    text = text.replace("**", "")
    text = text.replace("--", "")
    text = text.replace("__", "")
    text = text.replace("#", "")
    text = text.strip()

    return text


def format_addressing(text: str) -> List[schemas.LineMarkdown]:
    text = text.replace("```markdown", "").replace("```", "")
    text = text.replace("\n\n", "\n")  # Padronizar para quebra sempre ser igual
    list_text = text.split("\n")

    lines = []

    if list_text[0] == "":
        list_text = list_text[1:]

    header = list_text[0].strip().upper()

    if header[-1] == ",":
        header = header[:-1]

    lines.append(prep_markdown_addressing_header_line(header))

    list_text = list_text[1:]

    for text in list_text:
        if text.isupper():
            text = clean_markdown(text)
            lines.append(prep_markdown_p_style_line(""))
            lines.append(prep_markdown_action_style_line(text))
            lines.append(prep_markdown_p_style_line(""))
        elif text.lower().startswith("processo n") or text.lower().startswith("número do processo") or text.lower().startswith("processo digital n"):
            lines.append(prep_markdown_process_style_line(text))
        elif text.startswith("##"):
            lines.append(prep_markdown_header_line(clean_title(text).upper()))
        else:
            text = clean_markdown(text)
            lines.append(prep_markdown_p_style_line(text))

    lines.append(prep_markdown_p_style_line(""))

    return lines


def format_markdown(
    text: str,
    clean_text: bool = True,
    clean_numbers: bool = True,
) -> List[schemas.LineMarkdown]:
    text = text.replace("```markdown", "").replace("```", "")
    lines_str = text.splitlines()
    lines = []

    # Remove empty first line if present
    if lines_str[0] == "":
        lines_str = lines_str[1:]

    for line_str in lines_str:
        if line_str.startswith("##"):
            lines.append(prep_markdown_header_line(clean_title(line_str), clean_numbers=clean_numbers))
        elif line_str.startswith("Processo n"):
            lines.append(prep_markdown_process_style_line(line_str))
        else:
            if clean_text is True:
                line_str = clean_markdown(line_str)
            lines.append(prep_markdown_p_style_line(line_str))
    lines.append(prep_markdown_p_style_line(""))  # Ter espaço no fim do capitulo e próximo título
    return lines


def format_markdown_with_header(text: str, clean_text: bool = True) -> List[schemas.LineMarkdown]:
    text = text.replace("```markdown", "").replace("```", "")
    list_text = [tl.strip() for tl in text.split("\n") if tl.strip()]

    lines = []

    header = list_text[0].strip().upper()

    if header[-1] == ",":
        header = header[:-1]

    lines.append(prep_markdown_addressing_header_line(header))

    list_text = list_text[1:]

    for text in list_text:
        if text.startswith("##"):
            lines.append(prep_markdown_header_line(clean_title(text).upper()))
        elif text.startswith("Processo n"):
            lines.append(prep_markdown_process_style_line(text))
        else:
            if clean_text is True:
                text = clean_markdown(text)
            lines.append(prep_markdown_p_style_line(text))

    lines.append(prep_markdown_p_style_line(""))  # Ter espaço no fim do capitulo e próximo título

    return lines


def format_pure_text_with_section(
    text: str,
    clean_text: bool = True,
    clean_numbers_section: bool = False,
) -> List[schemas.LineMarkdown]:
    text = text.replace("```markdown", "").replace("```", "")
    list_text = text.split("\n")

    lines = []

    if list_text[0] == "":
        list_text = list_text[1:]

    section = clean_title(list_text[0]).strip().upper()

    lines.append(prep_markdown_header_line(section, clean_numbers=clean_numbers_section))
    list_text = list_text[1:]

    for text in list_text:
        if clean_text is True:
            text = clean_markdown(text)
        lines.append(prep_markdown_p_style_line(text))

    lines.append(prep_markdown_p_style_line(""))  # Ter espaço no fim do capitulo e próximo título

    return lines


def chunk_text(text: str, chunk_size: int) -> List[str]:
    """
    Chunks the given text into pieces of the specified size.

    :param text: The input text to be chunked.
    :param chunk_size: The size of each chunk.
    :return: A list of text chunks.
    """

    chunks = []

    for i in range(0, len(text), chunk_size):
        chunks.append(text[i : i + chunk_size])

    return chunks


def create_overlapping_chunks(text, chunk_size, overlap_size):
    """
    Splits text into overlapping chunks where each chunk in the middle
    includes some text from the previous and next chunks.

    Parameters:
    - text (str): The text to be split into chunks.
    - chunk_size (int): The size of each chunk.
    - overlap_size (int): The number of characters to overlap between chunks.

    Returns:
    - List of strings, where each string is a chunk of text with overlap.
    """
    chunks = []
    start = 0

    while start < len(text):
        # Define the end of the chunk, including overlap from the next section if not the last chunk
        end = start + chunk_size
        next_start = min(end + overlap_size, len(text))

        chunk = text[start:next_start]
        chunks.append(chunk)

        # Move the start position, adjusting by chunk size minus overlap to create overlapping
        start += chunk_size - overlap_size

    return chunks


def chunk_property_deed(text: str) -> Dict[str, List[str]]:
    """
    Splits a property deed text into a description and individual acts based on specified patterns.

    This function processes a text containing a property deed description followed by multiple acts.
    It identifies and extracts the initial description (if any) and then separates each act based on a
    sequential pattern in the format `(AV|R)[separator][act number][separator]`.

    The function uses regex to locate these patterns and iteratively matches each act,
    ensuring that only the first match following the previous act is considered. If no matches
    are found, the entire text is returned as the property description.

    Args:
        text (str): The input text containing the property deed and acts to be parsed.

    Returns:
        Dict[str, List[str]]: A dictionary with two keys:
            - `property_description` (str): The initial description of the property, located before the first act.
            - `acts` (List[str]): A list of individual acts, each separated based on the match pattern.

    Pattern Details:
        - Pattern format is `(AV|R)[optional separator][act number][separator]`, where:
            - `(AV|R)`: The act prefix.
            - Optional separator `.` `/` `-` `,`: Separators between components.
            - `act number`: A sequential act number starting from 1.
            - Separator `-`, `.`, `/`, or whitespace: Separates the act number from subsequent text.

    Behavior:
        - Continues searching for up to `max_number_acts` (default 1000).
        - Stops after `max_fail_match_attempts` (default 3) consecutive failed attempts without finding a new match.
        - If no matches are found, returns the entire text as `property_description` with an empty `acts` list.

    Example:
        ```
        text = "This is a property description. AV-1 details of act 1... AV-2 details of act 2..."
        chunk_property_deed(text)
        # Returns:
        # {
        #   "property_description": "This is a property description.",
        #   "acts": ["AV-1 details of act 1...", "AV-2 details of act 2..."]
        # }
        ```
    """

    max_number_acts = 1_000
    matches = []
    failed_match_attempts = 0
    max_fail_match_attempts = 3

    # Find all matches first
    for i in range(1, max_number_acts):
        pattern = re.compile(
            rf"(AV|R)\s*(\.|\/|-|,)?\s*0?{i}\s*[-./ ]\s*",
            flags=re.IGNORECASE,
        )
        all_matches = list(pattern.finditer(text))

        if not all_matches:
            failed_match_attempts += 1
            if failed_match_attempts >= max_fail_match_attempts:
                break
            continue

        failed_match_attempts = 0

        for match in all_matches:
            if i > 1 and len(matches) > 0:
                if match.span()[0] > matches[-1].span()[0]:
                    matches.append(match)
                    break
            else:
                matches.append(match)
                break

    # If no matches, return the whole text as description
    if not matches:
        return {"property_description": text.strip(), "acts": []}

    # Extract property description (before the first match)
    property_description = text[: matches[0].start()].strip()
    acts_chunks = []

    # Extract each act based on matches
    for i in range(len(matches)):
        start = matches[i].start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        acts_chunks.append(text[start:end].strip())

    return {"property_description": property_description, "acts": acts_chunks}
