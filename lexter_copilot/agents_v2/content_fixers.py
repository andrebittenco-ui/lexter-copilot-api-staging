import re

NORMALIZAR_STRING = "normalizar_string"
AJUSTAR_REFERENCIAS_DOCUMENTOS = "ajustar_referencias_documentos"
REMOVER_FORMATACAO = "remover_formatacao"
REMOVER_TAGS_ARGUMENTOS = "remover_tags_argumentos"


def remover_tags_argumentos(content: str) -> str:
    """Remove argument tags like '(ARG_XXX)' or 'ARG_XXX' from text."""
    # Remove tags with parentheses
    content = re.sub(r"\(ARG_[^)]+\)", "", content)

    # Remove tags without parentheses
    content = re.sub(r"ARG_\w+", "", content)

    # Remove multiple spaces
    content = re.sub(r"\s+", " ", content)

    return content.strip()


def test_remover_tags_argumentos():
    """Test remover_tags_argumentos function."""
    test_cases = [
        ("Text with (ARG_1) tag", "Text with tag"),
        ("Text with ARG_TEST", "Text with"),
        ("Multiple (ARG_1) and ARG_2 tags", "Multiple and tags"),
        ("No tags here", "No tags here"),
        ("(ARG_123)(ARG_456)", ""),
    ]

    for input_text, expected in test_cases:
        result = remover_tags_argumentos(input_text)
        assert result == expected, f"Failed for input '{input_text}'"


def remover_formatacao(content: str) -> str:
    """Remove asterisks and HTML-style tags from text."""
    # Remove asterisks
    content = content.replace("*", "")

    # Remove HTML-style tags
    content = re.sub(r"<[^>]+>", "", content)

    return content


def test_remover_formatacao():
    """Test remover_formatacao function."""
    test_cases = [
        ("Text with *emphasis*", "Text with emphasis"),
        ("Text with <b>bold</b> tag", "Text with bold tag"),
        ("Multiple *formats* and <i>tags</i>", "Multiple formats and tags"),
        ("No formatting here", "No formatting here"),
        ("*<b>Both</b>*", "Both"),
    ]

    for input_text, expected in test_cases:
        result = remover_formatacao(input_text)
        assert result == expected, f"Failed for input '{input_text}'"
