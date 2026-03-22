import pyautogui
from PIL import Image, ImageDraw
import base64
from io import BytesIO
import re

class ScreenLogic:
    def __init__(self):
        self.screen_info = self.get_screen_info()

    def get_screen_info(self):
        width, height = pyautogui.size()
        return {"width": width, "height": height}

    def capture_screen(self):
        screenshot = pyautogui.screenshot()
        buffered = BytesIO()
        screenshot.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        return img_str, screenshot

    def parse_coordinates(self, text):
        pattern = r'\((\d+),\s*(\d+)\)'
        matches = re.findall(pattern, text)
        return [(int(x), int(y)) for x, y in matches]

    def create_highlighted_screenshot(self, screenshot, coordinates):
        img = screenshot.copy()
        draw = ImageDraw.Draw(img)
        for x, y in coordinates:
            radius = 20
            draw.ellipse([x-radius, y-radius, x+radius, y+radius], 
                        outline='red', width=3)
            draw.line([x-30, y, x+30, y], fill='red', width=2)
            draw.line([x, y-30, x, y+30], fill='red', width=2)
        return img

class ConfigManager:
    def __init__(self):
        self.config_file = "config.txt"
        self.api_key = self.load_api_key()

    def load_api_key(self):
        try:
            with open(self.config_file, 'r') as f:
                return f.read().strip()
        except:
            return None

    def save_api_key(self, key):
        with open(self.config_file, 'w') as f:
            f.write(key)
        self.api_key = key

    def validate_api_key(self, key):
        return key and len(key) > 20