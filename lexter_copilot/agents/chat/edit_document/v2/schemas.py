from pydantic import BaseModel


class AgentInput(BaseModel):
    to_edit_text: str  # texto a ser editado em html
    user_instructions: str  # instruções do usuário
    document_text: str  # texto do documento aberto


class AgentOutput(BaseModel):
    suggested_text: str  # texto editado
    suggested_text_html: str  # texto em html com a sugestão do texto editado
