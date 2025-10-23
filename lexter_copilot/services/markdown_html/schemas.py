from typing import Optional

from pydantic import BaseModel

from lexter_copilot.services.markdown_html import enums


class LineMarkdown(BaseModel):
    type: enums.StyleType
    text: Optional[str] = None
    listId: Optional[str] = None
    document_id: Optional[str] = None
    location: Optional[str] = None
    tabName: Optional[str] = None


class Style(BaseModel):
    type: str
    alignment: enums.Alignment
    font_size: int
    font_name: str
    bold: Optional[bool] = None
    underline: Optional[bool] = None
    uppercase: Optional[bool] = None
    lines_after: Optional[int] = None
    outlineNumbered: Optional[bool] = None
    padding_left: Optional[int] = None
    line_height: Optional[float] = None
