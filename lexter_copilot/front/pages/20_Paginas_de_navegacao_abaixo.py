from pathlib import Path

from lexter_copilot.front import auth, page_config, sidebar, utils

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")


def main(user: dict):
    utils.title_ui(file)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
