from pathlib import Path
from PIL import Image
import io

AVATAR_DIR = Path("media/avatars")
AVATAR_DIR.mkdir(parents=True, exist_ok=True)

def save_avatar(user_id: str, image_bytes: bytes) -> None:
    
    img = Image.open(io.BytesIO(image_bytes))
    
    if img.mode != "RGB":
        img = img.convert("RGB")
    
    img = img.resize((80, 80), Image.LANCZOS)
    
    avatar_path = AVATAR_DIR / f"{user_id}.png"
    img.save(avatar_path, format="PNG")