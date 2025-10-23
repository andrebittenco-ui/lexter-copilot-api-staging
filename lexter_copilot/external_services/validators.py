import re
import unicodedata
import uuid
from collections import Counter
from typing import Callable, List, Optional, Tuple

from pydantic import BaseModel, ValidationError


def validate_no_repeated_words(
    max_repetitions: int = 100,
    ignore_words: Optional[List[str]] = None,
    ignore_stopwords: bool = True,
) -> Callable[[str], Tuple[bool, Optional[str]]]:
    """
    Creates a validator function that checks if words are not repeated more than max_repetitions times consecutively.

    Args:
        max_repetitions (int): Maximum number of allowed consecutive repetitions of a word
        ignore_words (Optional[List[str]]): List of words to ignore when checking for repetition.
                                          Includes stopwords and user defined words.
        ignore_stopwords (bool): Whether to use default stopwords list. Defaults to True.

    Returns:
        Callable[[str], Tuple[bool, Optional[str]]]: A validator function that returns:
            - bool: True if validation passes, False otherwise
            - Optional[str]: Error message if validation fails, None if passes
    """
    # Default Portuguese stopwords to ignore
    default_stopwords = {
        "a",
        "ao",
        "aos",
        "aquela",
        "aquelas",
        "aquele",
        "aqueles",
        "aquilo",
        "as",
        "ate",
        "com",
        "como",
        "da",
        "das",
        "de",
        "dela",
        "delas",
        "dele",
        "deles",
        "depois",
        "do",
        "dos",
        "e",
        "ela",
        "elas",
        "ele",
        "eles",
        "em",
        "entre",
        "era",
        "eram",
        "essa",
        "essas",
        "esse",
        "esses",
        "esta",
        "estas",
        "este",
        "estes",
        "eu",
        "foi",
        "foram",
        "ha",
        "isso",
        "isto",
        "ja",
        "lhe",
        "lhes",
        "mais",
        "mas",
        "me",
        "mesmo",
        "meu",
        "meus",
        "minha",
        "minhas",
        "muito",
        "na",
        "nao",
        "nas",
        "nem",
        "no",
        "nos",
        "nossa",
        "nossas",
        "nosso",
        "nossos",
        "num",
        "numa",
        "o",
        "os",
        "ou",
        "para",
        "pela",
        "pelas",
        "pelo",
        "pelos",
        "por",
        "qual",
        "quando",
        "que",
        "quem",
        "sao",
        "se",
        "sem",
        "seu",
        "seus",
        "so",
        "sua",
        "suas",
        "tambem",
        "te",
        "tem",
        "tal",
        "teu",
        "teus",
        "tu",
        "tua",
        "tuas",
        "um",
        "uma",
        "umas",
        "uns",
        "voce",
        "voces",
        "vos",
        "vosso",
        "vossos",
    }

    # Combine default stopwords with user provided ignore words based on ignore_stopwords flag
    words_to_ignore = set(ignore_words or [])
    if ignore_stopwords:
        words_to_ignore = words_to_ignore.union(default_stopwords)

    def validator(content: str) -> Tuple[bool, Optional[str]]:
        # Function to normalize text - remove accents and special chars
        def normalize_text(text: str) -> str:
            # Convert to NFD form and remove diacritics
            text = unicodedata.normalize("NFD", text)
            text = "".join(c for c in text if not unicodedata.combining(c))
            # Convert to lowercase and remove special characters
            text = re.sub(r"[^a-z0-9\s]", "", text.lower())
            return text

        # Normalize content and split into words
        words = normalize_text(content).split()
        word_counts = Counter()
        for word in words:
            if word in words_to_ignore:
                continue
            word_counts[word] += 1

        # Get all words that exceed max_repetitions
        repeated_words = [(word, count) for word, count in word_counts.items() if count > max_repetitions]
        total_repeated = len(repeated_words)

        # Sort by count and get top 3 for display
        top_repeated_words = sorted(repeated_words, key=lambda x: x[1], reverse=True)[:3]

        if top_repeated_words:
            words = [word for word, _ in top_repeated_words]
            return False, f"Found {total_repeated} words repeated more than {max_repetitions} times. Top 3 repeated words: '{words}'"
        return True, None

    return validator


def validate_regex_pattern(pattern: str, flags: int = re.MULTILINE | re.DOTALL) -> Callable[[str], Tuple[bool, Optional[str]]]:
    """
    Creates a validator function that checks if content matches a regex pattern.

    Args:
        pattern (str): The regex pattern to match against

    Returns:
        Callable[[str], Tuple[bool, Optional[str]]]: A validator function that returns:
            - bool: True if validation passes, False otherwise
            - Optional[str]: Error message if validation fails, None if passes
    """
    compiled_pattern = re.compile(pattern, flags)

    def validator(content: str) -> Tuple[bool, Optional[str]]:
        if not compiled_pattern.search(content):
            return False, f"Content does not match required pattern: {pattern}"
        return True, None

    return validator


def validate_pydantic_schema(schema: str) -> Callable[[str], Tuple[bool, Optional[str]]]:
    """
    Creates a validator function that checks if content matches a Pydantic schema.

    Args:
        schema (str): The Pydantic schema definition as a string

    Returns:
        Callable[[str], Tuple[bool, Optional[str]]]: A validator function that returns:
            - bool: True if validation passes, False otherwise
            - Optional[str]: Error message if validation fails, None if passes
    """
    # Generate unique class name with UUID
    unique_class_name = f"DynamicSchema_{uuid.uuid4().hex}"

    # Replace original class name with unique name
    schema = re.sub(r"class\s+\w+\s*\(", f"class {unique_class_name}(", schema)

    # Create schema class from string definition
    namespace = {}
    exec(schema, globals(), namespace)

    schema_class = namespace[unique_class_name]
    if not issubclass(schema_class, BaseModel):
        raise ValueError("Schema must define a class that inherits from BaseModel")

    def validator(content: str) -> Tuple[bool, Optional[str]]:
        try:
            import json

            data = json.loads(content)
            schema_class(**data)
            return True, None
        except ValidationError as e:
            return False, f"Content does not match Pydantic schema: {str(e)}"
        except json.JSONDecodeError as e:
            return False, f"Invalid JSON content: {str(e)}"

    return validator


def test_validate_pydantic_schema():
    # Test schema from tasks_preparacao.yaml
    schema = "class EvidenciaOutput(BaseModel):\n    usar_em_enderecamento: bool\n    usar_em_fatos: bool\n    usar_em_merito: bool\n    instrucoes_enderecamento: Optional[str]\n    instrucoes_fatos: Optional[str]\n    instrucoes_merito: Optional[str]\n    informacoes_relevantes: str\n"

    validator = validate_pydantic_schema(schema)

    # Test valid input
    valid_json = """{
        "usar_em_enderecamento": true,
        "usar_em_fatos": true,
        "usar_em_merito": false,
        "instrucoes_enderecamento": "Usar dados da procuração",
        "instrucoes_fatos": "Mencionar data do contrato",
        "instrucoes_merito": null,
        "informacoes_relevantes": "Contrato assinado em 01/01/2023"
    }"""
    is_valid, error = validator(valid_json)
    assert is_valid
    assert error is None

    # Test invalid input - missing required field
    invalid_json = """{
        "usar_em_enderecamento": true,
        "usar_em_fatos": true,
        "usar_em_merito": false,
        "instrucoes_enderecamento": "Usar dados da procuração",
        "instrucoes_fatos": "Mencionar data do contrato",
        "instrucoes_merito": null
    }"""
    is_valid, error = validator(invalid_json)
    assert not is_valid
    assert "informacoes_relevantes" in error

    # Test invalid JSON
    invalid_json = "not a json"
    is_valid, error = validator(invalid_json)
    assert not is_valid
    assert "Invalid JSON" in error


def normalize(
    text: str,
    use_lowercase: bool = True,
    remove_accents: bool = True,
    strip_spaces: bool = True,
    strip_breaklines: bool = True,
    strip_quotes: bool = True,
) -> str:
    if use_lowercase:
        text = text.lower()
    if remove_accents:
        text = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    if strip_spaces:
        text = text.replace(" ", "")
    if strip_breaklines:
        text = text.replace("\n", "").replace("\r", "")
    if strip_quotes:
        text = text.replace("'", "").replace('"', "")
    return text


def validate_exact_match(
    values: List[str],
    use_lowercase: bool = True,
    remove_accents: bool = True,
    strip_spaces: bool = True,
    strip_breaklines: bool = True,
    strip_quotes: bool = True,
) -> Callable[[str], Tuple[bool, Optional[str]]]:
    """
    Creates a validator function that checks if content exactly matches one of the provided values.

    Args:
        values (List[str]): The list of exact values to match against

    Returns:
        Callable[[str], Tuple[bool, Optional[str]]]: A validator function that returns:
            - bool: True if validation passes, False otherwise
            - Optional[str]: Error message if validation fails, None if passes
    """

    def validator(content: str) -> Tuple[bool, Optional[str]]:
        normalized_content = normalize(content, use_lowercase, remove_accents, strip_spaces, strip_breaklines, strip_quotes)
        normalized_values = [normalize(value, use_lowercase, remove_accents, strip_spaces, strip_breaklines, strip_quotes) for value in values]

        if normalized_content not in normalized_values:
            return False, f"Content does not match any of the required values: {values}"
        return True, None

    return validator


def test_validators():
    # Create validators
    no_repeats = validate_no_repeated_words(max_repetitions=2)
    pattern_validator = validate_regex_pattern(r"^SUMMARY:.*\n.*^DESCRIPTION:")
    exact_match_validator = validate_exact_match(["civil", "penal", "trabalhista"])

    def test_valid_text():
        text = "SUMMARY: This is a summary\nDESCRIPTION: This is a description"
        repeat_result, repeat_error = no_repeats(text)
        pattern_result, pattern_error = pattern_validator(text)
        assert repeat_result is True
        assert repeat_error is None
        assert pattern_result is True
        assert pattern_error is None

    def test_repeated_words():
        text = "SUMMARY: This this this\nDESCRIPTION: Some description"
        repeat_result, repeat_error = no_repeats(text)
        pattern_result, pattern_error = pattern_validator(text)
        assert repeat_result is False
        assert "repeated" in repeat_error
        assert pattern_result is True
        assert pattern_error is None

    def test_missing_pattern():
        text = "This is a text without the required format"
        repeat_result, repeat_error = no_repeats(text)
        pattern_result, pattern_error = pattern_validator(text)
        assert repeat_result is True
        assert repeat_error is None
        assert pattern_result is False
        assert "does not match" in pattern_error

    def test_facts_chapter_validators():
        # Example output from tasks_fatos.yaml
        text = """## DOS FATOS

        **Estrutura e Parágrafos:**
        - Total de parágrafos: 25
        - Desenvolvimento cronológico linear

        Diretrizes por Parágrafo:
        1. Contextualização da Relação entre as Partes
        2. Condições Iniciais da Relação"""

        # Create validators based on tasks_fatos.yaml patterns
        dos_fatos_validator = validate_regex_pattern("DOS FATOS")
        estrutura_validator = validate_regex_pattern("Estrutura e Parágrafos")
        diretrizes_validator = validate_regex_pattern("Diretrizes por Parágrafo")

        # Test all validators
        dos_fatos_result, dos_fatos_error = dos_fatos_validator(text)
        estrutura_result, estrutura_error = estrutura_validator(text)
        diretrizes_result, diretrizes_error = diretrizes_validator(text)

        assert dos_fatos_result is True
        assert dos_fatos_error is None
        assert estrutura_result is True
        assert estrutura_error is None
        assert diretrizes_result is True
        assert diretrizes_error is None

    def test_exact_match():
        text = "civil"
        exact_match_result, exact_match_error = exact_match_validator(text)
        assert exact_match_result is True
        assert exact_match_error is None

        text = "unknown"
        exact_match_result, exact_match_error = exact_match_validator(text)
        assert exact_match_result is False
        assert "does not match" in exact_match_error

    test_valid_text()
    test_repeated_words()
    test_missing_pattern()
    test_facts_chapter_validators()
    test_exact_match()


if __name__ == "__main__":
    content = """
    **Estrutura e Parágrafos:**
    - Total de parágrafos: 25
    - Desenvolvimento cronológico linear
    """
    validator = validate_no_repeated_words(max_repetitions=50, ignore_stopwords=False)
    valid, error = validator(content)
