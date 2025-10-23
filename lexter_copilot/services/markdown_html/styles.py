from lexter_copilot.services.markdown_html.enums import Alignment, StyleType
from lexter_copilot.services.markdown_html.schemas import Style

PAGE_BREAK = StyleType.PAGE_BREAK

H1_STYLE = Style(
    type=StyleType.H1,
    alignment=Alignment.CENTER,
    font_size=16,  # Reduced from 18
    font_name="Times New Roman",
    bold=True,
    uppercase=True,
    lines_after=0,
)

H2_STYLE = Style(
    type=StyleType.H2,
    alignment=Alignment.CENTER,
    font_size=14,  # Reduced from 15.6
    font_name="Times New Roman",
    bold=True,
    uppercase=True,
    lines_after=0,
)

H3_STYLE = Style(
    type=StyleType.H3,
    alignment=Alignment.CENTER,
    font_size=13,  # Reduced from 14.4
    font_name="Times New Roman",
    bold=True,
    uppercase=True,
    lines_after=0,
)

H4_STYLE = Style(
    type=StyleType.H4,
    alignment=Alignment.CENTER,
    font_size=13,  # Reduced from 14.4
    font_name="Times New Roman",
    bold=True,
    uppercase=True,
    lines_after=0,
)

P_STYLE = Style(
    type=StyleType.P,
    alignment=Alignment.JUSTIFY,
    font_size=12,  # Reduced from 14.4 as requested
    font_name="Times New Roman",
    lines_after=0,
)

P_STYLE_CENTER = Style(
    type=StyleType.P_CENTER,
    alignment=Alignment.CENTER,
    font_size=12,  # Reduced from 14.4 as requested
    font_name="Times New Roman",
    lines_after=0,
)

CITACAO_STYLE = Style(
    type=StyleType.CITACAO,
    alignment=Alignment.LEFT,
    font_size=12,  # Reduced from 14.4
    font_name="Times New Roman",
    lines_after=0,
    line_height=2.0,
    padding_left=40,
)

ENDERECAMENTO_STYLE = Style(
    type=StyleType.ENDERECAMENTO,
    alignment=Alignment.JUSTIFY,
    font_size=12,  # Reduced from 14.4
    font_name="Times New Roman",
    bold=True,
    uppercase=True,
    lines_after=8,
)

ENDERECAMENTO_STYLE_LESS_LINES_AFTER = Style(
    type=StyleType.ENDERECAMENTO,
    alignment=Alignment.JUSTIFY,
    font_size=12,  # Reduced from 14.4
    font_name="Times New Roman",
    bold=True,
    uppercase=True,
    lines_after=2,
)

ACTION_TITLE_STYLE = Style(
    type=StyleType.ACTION_TITLE,
    alignment=Alignment.CENTER,
    font_size=14,  # Reduced from 15.6
    font_name="Times New Roman",
    bold=True,
    uppercase=True,
    lines_after=0,
)

PROCESS_ADDRESSING = Style(
    type=StyleType.PROCESS_ADDRESSING,
    alignment=Alignment.LEFT,
    font_size=12,  # Reduced from 14.4
    font_name="Times New Roman",
    bold=True,
    lines_after=0,
)

STYLES_MAP = {
    style.type: style
    for style in [
        H1_STYLE,
        H2_STYLE,
        H3_STYLE,
        H4_STYLE,
        P_STYLE,
        P_STYLE_CENTER,
        CITACAO_STYLE,
        ENDERECAMENTO_STYLE,
        ACTION_TITLE_STYLE,
        PROCESS_ADDRESSING,
    ]
}
