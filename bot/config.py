from dataclasses import dataclass
from dotenv import load_dotenv
import os


@dataclass(frozen=True)
class Settings:
    bot_token: str
    studio_name: str
    work_start: str
    work_end: str
    slot_minutes: int
    db_path: str = "detailing.db"

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            bot_token=os.environ["BOT_TOKEN"],
            studio_name=os.environ.get("STUDIO_NAME", "Детейлинг Студия"),
            work_start=os.environ.get("WORK_START", "09:00"),
            work_end=os.environ.get("WORK_END", "20:00"),
            slot_minutes=int(os.environ.get("SLOT_MINUTES", "120")),
        )


settings = Settings.from_env()
