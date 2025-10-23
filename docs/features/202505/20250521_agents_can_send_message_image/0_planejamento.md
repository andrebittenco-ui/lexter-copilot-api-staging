# Planejamento

- Agentes devem poder enviar mensagem de Whatsapp via `lexter_copilot/external_services/bsp_server/api_client.py` com anexos
    - Atualização do schema para suportar mídia no postMessage:
    - Atualização da action SEND_WPP_MSG no callback para incluir mídia:
- O agente de `Ask Docs to Clients` ter a tool de poder mandar o arquivo "como tirar fotos.jpg"

Arquivos:

    lexter_copilot/external_services/bsp_server/
    ├── __init__.py
    ├── api_client.py
    ├── schemas
    │   ├── __init__.py
    │   ├── chat.py
    │   └── message.py
    └── schemas.py

- Snippests
    ```python
    from enum import Enum
    from typing import Optional, Union
    from pydantic import BaseModel

    class MediaType(str, Enum):
        AUDIO = "audio"
        IMAGE = "image"
        VIDEO = "video"
        DOCUMENT = "document"

    class MediaLocation(BaseModel):
        mimeType: str
        filename: str
        location: str

    class MediaDocument(BaseModel):
        documentId: str

    class MessageMedia(BaseModel):
        type: MediaType
        body: str
        media: Union[MediaLocation, MediaDocument]
        replyToMessageId: Optional[str] = None
    ```
    - Atualização da action SEND_WPP_MSG no callback para incluir mídia:
    ```python
    from enum import Enum
    from typing import Optional, Dict, Any
    from pydantic import BaseModel

    class WhatsappChatActionId(str, Enum):
        SEND_WPP_MSG = "SEND_WPP_MSG"

    class CortexResponseActionBase(BaseModel):
        pass

    class SendWhatsAppMessageAction(CortexResponseActionBase):
        id: WhatsappChatActionId
        message: str
        audio_message_url: Optional[str] = None
        media: Optional[Dict[str, Any]] = None  # type: {'type': 'audio'|'image'|'video'|'document', 'body': str, 'documentId': str}
    ```
