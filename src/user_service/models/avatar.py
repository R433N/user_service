import os, sys
import io
from PIL import Image
from pathlib import Path
from fastapi import Depends, Response
from shared.database import get_db
from sqlalchemy import String, select, insert, delete, Column, UUID, Integer, update
from sqlalchemy.orm import declarative_base, Session, mapped_column, Mapped

AVATAR_DIR = Path("media/avatars")
AVATAR_DIR.mkdir(parents=True, exist_ok=True)


class AvatarRespository:
    def __init__(self, session: Session):
        self.session = session

    def save_avatar(self, user_id: str, image_bytes: bytes) -> None:
        img = Image.open(io.BytesIO(image_bytes))

        if img.mode != "RGB":
            img = img.convert("RGB")

        img = img.resize((80, 80), Image.LANCZOS)

        avatar_path = AVATAR_DIR / f"{user_id}.png"
        img.save(avatar_path, format="PNG")

    def delete_avatar(self, user_id: str) -> bool:
        path = AVATAR_DIR / f"{user_id}.png"
        if not path.exists():
            return False
        path.unlink()
        # self.session.delete(path)
        # self.session.commit()
        return True


# return AvatarRespository
def get_avatar_repository(db: Session = Depends(get_db)) -> AvatarRespository:
    return AvatarRespository(db)
