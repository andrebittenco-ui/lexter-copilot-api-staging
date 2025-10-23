import json

from lexter_copilot.core.settings import PROJ_DIR


def create_matrix():
    tests_folder_key = "tests/integration"
    tests_folder = PROJ_DIR / tests_folder_key
    test_files = sorted(tests_folder.rglob("*test*.py"))
    names = [str(f.relative_to(PROJ_DIR)) for f in test_files]

    return '::set-output name=matrix::{"names":%s}' % json.dumps(names)


print(create_matrix())
