import hashlib
import json
import os
import uuid
from pathlib import Path
from typing import Any, List, Optional, Union
from zipfile import ZipFile

import joblib  # type: ignore

from lexter_copilot.external_services.lexter_nlp_light import errors as err


def get_uuid_str(prefix: str = "") -> str:
    return f"{prefix}-{uuid.uuid4().hex}" if prefix else uuid.uuid4().hex


def _adjust_fpath_and_mkdir(fpath: Union[str, Path], mkdir: bool = True) -> Path:
    if isinstance(fpath, str):
        fpath = Path(fpath)
    if mkdir:
        fpath.parent.mkdir(exist_ok=True, parents=True)
    return fpath


def save_text(text: str, fpath: Union[str, Path], mkdir: bool = True, **kwargs):
    fpath = _adjust_fpath_and_mkdir(fpath, mkdir)
    with open(fpath, "w") as filehandle:
        filehandle.write(text, **kwargs)


def save_json(data: dict, fpath: Union[str, Path], mkdir: bool = True, **kwargs):
    fpath = _adjust_fpath_and_mkdir(fpath, mkdir)
    with open(fpath, "w") as filehandle:
        json.dump(data, filehandle, **kwargs)


def load_json(fpath: Path) -> dict:
    data = json.loads(fpath.open().read())
    return data


def save_model(model, fpath: Union[str, Path], mkdir: bool = True, **kwargs):
    fpath = _adjust_fpath_and_mkdir(fpath, mkdir)
    joblib.dump(model, fpath, **kwargs)


def load_model(fpath):
    model = joblib.load(fpath)
    return model


def chunks(lst, n):
    """Yield successive n-sized chunks from lst."""
    for i in range(0, len(lst), n):
        yield lst[i : i + n]


def get_hash_from_str(string: str):
    return hashlib.md5(string.encode("utf-8")).hexdigest()


def zip_dir_tree(dir_path: Path, output_path: Optional[Path] = None) -> Path:
    output_path = output_path or dir_path.with_suffix(".zip")
    with ZipFile(output_path, "w") as zipObj:
        for folderName, _, filenames in os.walk(dir_path):
            for filename in filenames:
                filePath = os.path.join(folderName, filename)
                zipObj.write(filePath, os.path.relpath(filePath, dir_path))
    return output_path


def unzip_dir_tree(zip_path: Path, output_path: Optional[Path] = None) -> Path:
    output_path = output_path or zip_path.parent
    with ZipFile(zip_path, "r") as zipObj:
        zipObj.extractall(output_path)
    return output_path


def remove_unecessary_breaklines(string: str) -> str:
    return "\n".join(line.strip() for line in string.splitlines() if line.strip())


def filter_messages(messages: List[Any], number_of_messages: Optional[int]) -> List[Any]:
    """
    Function to filter messages from the list

    Parameters:
    messages (List[Any]): List of messages
    number_of_messages (int): Number of last messages to retrieve from the list

    Returns:
    messages List[Any]: Last `number_of_messages` from the messages list.
                        If `number_of_messages` is zero, return an empty list.
                        If `number_of_messages` is None or -1, return all messages.
                        If `number_of_messages` is negative other than -1, raise NegativeNumberError.
    """
    if number_of_messages == 0:
        return []
    elif number_of_messages is None or number_of_messages == -1:
        return messages
    elif number_of_messages < 0:
        raise err.NegativeNumberError("`number_of_messages` should not be a negative integer other than -1.")
    else:
        return messages[-number_of_messages:]
