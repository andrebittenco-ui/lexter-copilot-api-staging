from typing import List, Literal, Optional

from pydantic import BaseModel, HttpUrl

COLORS_MAP = {
    "green": "#36a64f",
    "yellow": "#FFA500",
    "red": "#FF0000",
}


class SlackField(BaseModel):
    """Field within a Slack attachment"""

    title: str
    value: str
    short: bool = True


class SlackAttachmentBlock(BaseModel):
    """Block within a Slack attachment"""

    pass


class SlackAttachment(BaseModel):
    """Slack message attachment"""

    blocks: List[SlackAttachmentBlock] = []
    fallback: str
    color_name: Literal["green", "yellow", "red"]
    pretext: Optional[str] = None
    author_name: Optional[str] = None
    author_link: Optional[HttpUrl] = None
    author_icon: Optional[HttpUrl] = None
    title: Optional[str] = None
    title_link: Optional[HttpUrl] = None
    text: Optional[str] = None
    fields: List[SlackField] = []
    image_url: Optional[HttpUrl] = None
    thumb_url: Optional[HttpUrl] = None
    footer: Optional[str] = None
    footer_icon: Optional[HttpUrl] = None
    ts: Optional[int] = None

    @property
    def color(self) -> str:
        return COLORS_MAP[self.color_name]

    def model_dump(self, *args, **kwargs):
        data = super().model_dump(*args, **kwargs)
        data["color"] = self.color
        return data


class SlackMessage(BaseModel):
    """Slack message with optional text and attachments"""

    text: Optional[str] = None
    attachments: List[SlackAttachment] = []


class SlackUser(BaseModel):
    """Slack user information"""

    id: str
    name: str
    real_name: str = ""
    display_name: str = ""
    email: str = ""
    is_admin: bool = False
    is_owner: bool = False
    status: str = ""
    timezone: str = ""


class SlackChannel(BaseModel):
    """Slack channel information"""

    id: str
    name: str
    is_private: bool = False
    is_general: bool = False
    purpose: str = ""
    topic: str = ""
    num_members: int = 0
    created: int = 0
    creator: str = ""
