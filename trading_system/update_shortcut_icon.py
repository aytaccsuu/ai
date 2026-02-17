from PIL import Image
import os

# 1. Convert JPG to ICO
img_path = 'logo.jpg'
ico_path = 'logo.ico'

if os.path.exists(img_path):
    try:
        img = Image.open(img_path)
        # Resize to standard icon sizes
        img.save(ico_path, format='ICO', sizes=[(256, 256)])
        print(f"✅ Converted {img_path} to {ico_path}")
    except Exception as e:
        print(f"❌ Icon conversion failed: {e}")
else:
    print(f"❌ {img_path} not found")

