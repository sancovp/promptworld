"""The PromptWorld server: a CAVE server whose agent is the instance's lead, with its wizards beside it."""
import os

import settings


def keep_to_own_folder() -> None:
    """Gives CAVE the instance's own data folder. CAVE reads its folder from `HEAVEN_DATA_DIR` as its modules load, and
    what it finds there it runs: schedules, a Discord channel, rituals. So it is never the one the machine's other
    programs share, and this is called before anything of CAVE is imported."""
    os.environ["HEAVEN_DATA_DIR"] = str(settings.data_dir() / "cave")


keep_to_own_folder()
