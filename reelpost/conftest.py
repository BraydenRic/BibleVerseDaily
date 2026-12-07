"""Keep reelpost's tests out of the scripture accounts' test run.

The scripture Preview workflow runs `python -m pytest` from the repo root,
which would otherwise collect these tests too, and a problem here could
then block the scripture preview. These tests run only when reelpost/ is
asked for by name (`python -m pytest reelpost`), when the video accounts change.
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent


def _asked_for_reelpost(config) -> bool:
    for argument in config.args:
        target = Path(argument.split("::")[0]).resolve()
        if target == HERE or HERE in target.parents:
            return True
    return False


def pytest_ignore_collect(collection_path, config):
    if HERE in Path(collection_path).resolve().parents and not _asked_for_reelpost(config):
        return True
    return None
