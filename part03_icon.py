import os
from PIL import Image, ImageDraw
from part01_config import ICON_PATH

def get_jabe_icon() -> str:
    if os.path.exists(ICON_PATH):
        return ICON_PATH

    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Тень
    draw.rounded_rectangle([24, 28, 236, 240], radius=24, fill=(15, 15, 20, 180))

    # Верх (Трава - Java)
    draw.rectangle([28, 24, 228, 88], fill="#4CAF50")
    draw.rectangle([28, 76, 228, 92], fill="#388E3C")

    # Середина (Земля)
    draw.rectangle([28, 92, 228, 158], fill="#795548")

    # Низ (Бедрок - Bedrock)
    draw.rectangle([28, 158, 228, 224], fill="#37474F")
    draw.rectangle([48, 172, 92, 196], fill="#263238")
    draw.rectangle([140, 180, 198, 210], fill="#263238")

    # Эмблема JB по центру
    draw.rectangle([82, 78, 174, 170], fill=(24, 26, 31, 220), outline="#81C784", width=5)
    draw.rectangle([110, 96, 122, 148], fill="#FFFFFF")
    draw.rectangle([94, 138, 122, 150], fill="#FFFFFF")
    draw.rectangle([134, 96, 144, 150], fill="#4CAF50")
    draw.rectangle([144, 96, 160, 106], fill="#4CAF50")
    draw.rectangle([144, 118, 158, 128], fill="#4CAF50")
    draw.rectangle([144, 140, 160, 150], fill="#4CAF50")
    draw.rectangle([156, 104, 164, 142], fill="#4CAF50")

    img.save(ICON_PATH)
    return ICON_PATH
