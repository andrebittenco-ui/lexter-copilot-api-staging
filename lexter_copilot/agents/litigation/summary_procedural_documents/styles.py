from lexter_copilot.enums import StyleType
from lexter_copilot.schemas import Style

H1_STYLE = Style(
    type=StyleType.H1,
    alignment="LEFT",
    font_size=12,
    font_name="Arial",
    bold=True,
    underline=False,
    uppercase=False,
    outlineNumbered=True,
    lines_after=0,
)

H2_STYLE = Style(
    type=StyleType.H2,
    alignment="LEFT",
    font_size=12,
    font_name="Arial",
    bold=True,
    underline=False,
    uppercase=False,
    outlineNumbered=True,
    lines_after=0,
)

P_STYLE = Style(
    type=StyleType.P,
    alignment="LEFT",
    font_size=11,
    font_name="Arial",
    outlineNumbered=True,
    lines_after=0,
)

ENDERECAMENTO_STYLE = Style(
    type=StyleType.ENDERECAMENTO,
    alignment="CENTER",
    font_size=14,
    font_name="Arial",
    bold=True,
    uppercase=True,
    lines_after=2,
)

ACTION_TITLE_STYLE = Style(
    type=StyleType.ACTION_TITLE,
    alignment="CENTER",
    font_size=12,
    font_name="Arial",
    bold=True,
    underline=True,
    uppercase=True,
    lines_after=0,
)

PROCESS_ADDRESSING = Style(
    type=StyleType.PROCESS_ADDRESSING,
    alignment="LEFT",
    font_size=12,
    font_name="Arial",
    bold=True,
    lines_after=0,
)

STYLES_MAP = {style.type: style for style in [H1_STYLE, H2_STYLE, P_STYLE, ENDERECAMENTO_STYLE, ACTION_TITLE_STYLE, PROCESS_ADDRESSING]}
