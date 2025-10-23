from lexter_copilot.enums import StyleTypeContestation
from lexter_copilot.schemas import Style

PAGE_BREAK = StyleTypeContestation.PAGE_BREAK

STRATEGY_H_STYLE = Style(
    type=StyleTypeContestation.STRATEGY_H,
    alignment="JUSTIFY",
    font_size=11,
    font_name="Arial",
    bold=True,
    uppercase=True,
    underline=True,
    outlineNumbered=True,
)

STRATEGY_P_STYLE = Style(
    type=StyleTypeContestation.STRATEGY_P,
    alignment="JUSTIFY",
    font_size=11,
    font_name="Arial",
    outlineNumbered=True,
)

H1_STYLE = Style(
    type=StyleTypeContestation.H1,
    alignment="CENTER",
    font_size=12,
    font_name="Arial",
    bold=True,
    underline=True,
    uppercase=True,
    outlineNumbered=True,
    lines_after=1,
)

H2_STYLE = Style(
    type=StyleTypeContestation.H2,
    alignment="CENTER",
    font_size=12,
    font_name="Arial",
    bold=True,
    underline=True,
    uppercase=True,
    outlineNumbered=True,
    lines_after=1,
)


P_STYLE = Style(
    type=StyleTypeContestation.P,
    alignment="JUSTIFY",
    font_size=12,
    font_name="Arial",
    outlineNumbered=True,
    lines_after=1,
)

ENDERECAMENTO_CONTESTATION_STYLE = Style(
    type=StyleTypeContestation.ENDERECAMENTO_CONTESTATION,
    alignment="CENTER",
    font_size=12,
    font_name="Arial",
    bold=True,
    lines_after=2,
)

ENDERECAMENTO_PROCESS_STYLE = Style(
    type=StyleTypeContestation.ENDERECAMENTO_PROCESS_CONTESTATION,
    alignment="LEFT",
    font_size=12,
    font_name="Arial",
    bold=True,
    lines_after=2,
)

ENDERECAMENTO_P_STYLE = Style(
    type=StyleTypeContestation.ENDERECAMENTO_P,
    alignment="JUSTIFY",
    font_size=12,
    font_name="Arial",
    outlineNumbered=True,
    lines_after=1,
)

ENDERECAMENTO_STYLE = Style(
    type=StyleTypeContestation.ENDERECAMENTO,
    alignment="JUSTIFY",
    font_size=12,
    font_name="Arial",
    bold=True,
    lines_after=14,
)

REQUERENTE_STYLE = Style(
    type=StyleTypeContestation.REQUERENTE,
    alignment="JUSTIFY",
    font_size=12,
    font_name="Arial",
    lines_after=2,
)

ACTION_TITLE_STYLE = Style(
    type=StyleTypeContestation.ACTION_TITLE,
    alignment="CENTER",
    font_size=12,
    font_name="Arial",
    bold=True,
    underline=True,
    uppercase=True,
    lines_after=2,
)

REQUERIDO_STYLE = Style(
    type=StyleTypeContestation.REQUERIDO,
    alignment="JUSTIFY",
    font_size=12,
    font_name="Arial",
    lines_after=1,
)

END_OF_DOC_STYLE = Style(
    type=StyleTypeContestation.END_OF_DOC,
    alignment="CENTER",
    font_size=12,
    font_name="Arial",
    lines_after=1,
)

APPEAL_P_STYLE = Style(
    type=StyleTypeContestation.APPEAL_P,
    alignment="JUSTIFY",
    font_size=12,
    font_name="Arial",
    outlineNumbered=True,
    lines_after=0,
)


STYLES_MAP_1 = {  # Usando os mesmos de contestação que é mais completo
    style.type: style
    for style in [
        H1_STYLE,
        H2_STYLE,
        P_STYLE,
        APPEAL_P_STYLE,
        ENDERECAMENTO_STYLE,
        ENDERECAMENTO_CONTESTATION_STYLE,
        ENDERECAMENTO_P_STYLE,
        REQUERENTE_STYLE,
        ENDERECAMENTO_PROCESS_STYLE,
        REQUERIDO_STYLE,
        END_OF_DOC_STYLE,
    ]
}


STYLES_MAP_2 = {
    style.type: style
    for style in [
        H1_STYLE,
        H2_STYLE,
        P_STYLE,
        ENDERECAMENTO_STYLE,
        ENDERECAMENTO_CONTESTATION_STYLE,
        ENDERECAMENTO_P_STYLE,
        REQUERENTE_STYLE,
        ENDERECAMENTO_PROCESS_STYLE,
        REQUERIDO_STYLE,
        END_OF_DOC_STYLE,
    ]
}
