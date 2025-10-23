from enum import Enum


class StyleType(str, Enum):
    DOC_TAB_BREAK = "DocTabBreak"
    PAGE_BREAK = "PageBreak"
    IMAGE = "Image"
    H1 = "Capitulo"
    H2 = "Subcapitulo"
    H3 = "H3"
    H4 = "H4"
    P = "Paragrafo"
    P_CENTER = "ParagrafoCentro"
    CITACAO = "Citacao"
    ENDERECAMENTO = "Enderecamento"
    ENDERECAMENTO_LESS_LINE = "EnderecamentoMenosEspaco"
    PROCESS_ADDRESSING = "ProcessoNoEnderecamento"
    ACTION_TITLE = "AcaoEnderecamento"


class Alignment(str, Enum):
    CENTER = "CENTER"
    JUSTIFY = "JUSTIFY"
    LEFT = "LEFT"
