import streamlit as st

from lexter_copilot.front import sidebar, utils


def set_page_config(file, layout: str = "centered", initial_sidebar_state: str = "auto"):
    st.set_page_config(
        page_title=utils.get_title_from_path(file),
        page_icon=sidebar.LOGO_ICON,
        layout=layout,
        initial_sidebar_state=initial_sidebar_state,
        menu_items={
            "Get Help": "https://lexter.ai/",
            "Report a bug": "https://lexter.ai/",
            "About": "# Backoffice Lexter\nUsado pela equipe interna para testes rapidos \n\n Contate lucas@lexter.ai para obter acesso",
        },
    )
