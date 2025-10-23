from enum import Enum


class JobStatus(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


class FilesStatus(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


class StyleTypeInitialPetition(str, Enum):
    PAGE_BREAK = "PageBreak"
    STRATEGY_H = "CapituloEstrategiaPeticaoInicial"
    STRATEGY_P = "ParagrafoEstrategiaPeticaoInicial"
    H1 = "Capitulo"
    H2 = "Subcapitulo"
    P = "Paragrafo"
    ENDERECAMENTO = "EnderecamentoPeticaoInicial"
    REQUERENTE = "RequerentePeticaoInicial"
    ACTION_TITLE = "AcaoPeticaoInicial"
    REQUERIDO = "RequeridoPeticaoInicial"
    END_OF_DOC = "FimDeDocumentoPeticaoInicial"


class StyleTypeContestation(str, Enum):
    PAGE_BREAK = "PageBreak"
    STRATEGY_H = "CapituloEstrategiaContestacao"
    STRATEGY_P = "ParagrafoEstrategiaContestacao"
    H1 = "Capitulo"
    H2 = "Subcapitulo"
    P = "Paragrafo"
    ENDERECAMENTO = "EnderecamentoContestacao"
    ENDERECAMENTO_CONTESTATION = "PalavraContestacaoNoEnderecamento"
    ENDERECAMENTO_PROCESS_CONTESTATION = "ProcessoNoEnderecamento"
    ENDERECAMENTO_P = "TextoEnderecamentoContestacao"
    REQUERENTE = "RequerenteContestacao"
    ACTION_TITLE = "AcaoContestacao"
    REQUERIDO = "RequeridoContestacao"
    END_OF_DOC = "FimDeDocumentoContestacao"
    APPEAL_P = "TextoPreambuloApelacao"


class StyleType(str, Enum):
    DOC_TAB_BREAK = "DocTabBreak"
    PAGE_BREAK = "PageBreak"
    IMAGE = "Image"
    H1 = "Capitulo"
    H2 = "Subcapitulo"
    H3 = "H3"
    H4 = "H4"
    P = "Paragrafo"
    CITACAO = "Citacao"
    ENDERECAMENTO = "Enderecamento"
    ENDERECAMENTO_LESS_LINE = "EnderecamentoMenosEspaco"
    PROCESS_ADDRESSING = "ProcessoNoEnderecamento"
    ACTION_TITLE = "AcaoEnderecamento"


class StyleTypeSummaryPetition(str, Enum):
    PAGE_BREAK = "PageBreak"
    H1 = "CapituloResumoLexter"
    H2 = "SubcapituloResumoLexter"
    P = "ParagrafoResumoLexter"


class Action(str, Enum):
    CREATE_ONE_PIECE = "CREATE_ONE_PIECE"
    START_INITIAL_PETITION_FLOW = "START_INITIAL_PETITION_FLOW"
    CREATE_INITIAL_PETITION = "CREATE_INITIAL_PETITION"
    START_SEARCH_JURISPRUDENCE = "START_SEARCH_JURISPRUDENCE"
    START_CREATE_CONTESTATION = "START_CREATE_CONTESTATION"
    CREATE_CONTESTATION = "CREATE_CONTESTATION"
    REPLACE_SELECTION = "REPLACE_SELECTION"
    REPLACE_ENTIRE_DOCUMENT = "REPLACE_ENTIRE_DOCUMENT"
    DOWNLOAD_ASSISTANT_ANSWER = "DOWNLOAD_ASSISTANT_ANSWER"
    START_APPEAL_FLOW = "START_APPEAL_FLOW"
    CREATE_APPEAL = "CREATE_APPEAL"
    START_REPLICATION_CONTESTATION = "START_REPLICATION_CONTESTATION"
    CREATE_REPLICATION = "CREATE_REPLICATION"
    SENT_MSG = "SENT_MSG"
    CREATE_LABOR_COMPLAINT = "CREATE_LABOR_COMPLAINT"
    START_LABOR_COMPlAINT_FLOW = "START_LABOR_COMPlAINT_FLOW"
    CREATE_LABOR_CONTESTATION = "CREATE_LABOR_CONTESTATION"
    START_LABOR_CONTESTATION_FLOW = "START_LABOR_CONTESTATION_FLOW"
    START_ORDINARY_APPEAL_FLOW = "START_ORDINARY_APPEAL_FLOW"
    CREATE_ORDINARY_APPEAL = "CREATE_ORDINARY_APPEAL"
    SEND_FAQ = "SEND_FAQ"
    START_LABOR_PLAINTIFF_REPLY_FLOW = "START_LABOR_PLAINTIFF_REPLY_FLOW"
    CREATE_LABOR_PLAINTIFF_REPLY = "CREATE_LABOR_PLAINTIFF_REPLY"
    START_NEW_DOCUMENT_FLOW = "START_NEW_DOCUMENT_FLOW"
    STOP_COPILOT_EXECUTION = "STOP_COPILOT_EXECUTION"
    CREATE_NOTICE_ACTION = "CREATE_NOTICE_ACTION"
    CREATE_CONTRACTS_ACTION = "CREATE_CONTRACTS_ACTION"
    CREATE_EVIDENCE_AND_REQUIRED_DOCUMENT = "CREATE_EVIDENCE_AND_REQUIRED_DOCUMENT"
    CREATE_INTERVIEW_SCRIPT_ACTION = "CREATE_INTERVIEW_SCRIPT_ACTION"
    SEARCH_PRECEDENTS = "SEARCH_PRECEDENTS"


class SubAction(str, Enum):
    START = "START"
    END = "END"


class Intent(str, Enum):
    OTHER = "OTHER"
    START_INITIAL_PETITION_STRATEGY = "START_INITIAL_PETITION_STRATEGY"
    START_INITIAL_PETITION = "START_INITIAL_PETITION"
    START_CONTESTATION = "START_CONTESTATION"
    SEND_FAQ = "SEND_FAQ"
    LIST_PIECES = "LIST_PIECES"


class SourceType(str, Enum):
    CONTENT = "CONTENT"
    FILE = "FILE"
    TEXT = "TEXT"


class Alignment(str, Enum):
    CENTER = "CENTER"
    JUSTIFY = "JUSTIFY"
    LEFT = "LEFT"


class ApplicantFieldNames:
    NOME = "Nome"
    CPF = "CPF"
    ENDERECO = "Endereço"
    PROFISSAO = "Profissão"
    NACIONALIDADE = "Nacionalidade"
    GENERO = "Gênero"
    ESTADO_CIVIL = "Estado Civil"
    RG = "RG"
    CEP = "CEP"
    BAIRRO = "Bairro"
    CIDADE = "Cidade"
    ESTADO = "Estado"
    COMPLEMENTO = "Complemento"
    EMAIL = "Email"
