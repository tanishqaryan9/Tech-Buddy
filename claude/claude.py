import numpy as np
from PIL import ImageGrab, Image, ImageDraw, ImageFont
import base64
from io import BytesIO
import time
import os
import requests
import json
import ctypes
from screeninfo import get_monitors
import re
import speech_recognition as sr

class ScreenAssistant:
    def __init__(self):
        self.running = False
        self.config_file = "config.json"
        self.api_key = self.load_api_key()
        self.screen_info = self.get_screen_info()
        self.last_request_time = 0
        self.min_request_interval = 4
        self.recognizer = sr.Recognizer()
        
    def get_screen_info(self):
        try:
            monitors = get_monitors()
            primary = monitors[0]
            user32 = ctypes.windll.user32
            user32.SetProcessDPIAware()
            screen_width = user32.GetSystemMetrics(0)
            screen_height = user32.GetSystemMetrics(1)
            hdc = user32.GetDC(0)
            dpi_x = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)
            dpi_y = ctypes.windll.gdi32.GetDeviceCaps(hdc, 90)
            user32.ReleaseDC(0, hdc)
            scaling = dpi_x / 96.0
            
            info = {
                'width': screen_width,
                'height': screen_height,
                'dpi_x': dpi_x,
                'dpi_y': dpi_y,
                'scaling': scaling,
                'scaling_percent': int(scaling * 100)
            }
            return info
        except Exception as e:
            return {
                'width': 1920,
                'height': 1080,
                'dpi_x': 96,
                'dpi_y': 96,
                'scaling': 1.0,
                'scaling_percent': 100
            }
    
    def load_api_key(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    return config.get('api_key', '')
            except:
                return ''
        return ''
    
    def save_api_key(self, api_key):
        config = {'api_key': api_key}
        with open(self.config_file, 'w') as f:
            json.dump(config, f)
        self.api_key = api_key
        print("\nAPI key saved!\n")
    
    def setup_api_key(self):
        print("\n" + "="*60)
        print("  Get your FREE API key from Google AI Studio")
        print("  Visit: https://aistudio.google.com/app/apikey")
        print("="*60)
        
        api_key = input("\nPaste your API key: ").strip()
        
        if api_key and len(api_key) > 20:
            self.save_api_key(api_key)
            return True
        else:
            print("\nInvalid key. Try again.\n")
            return False
    
    def listen_for_voice_command(self):
        print("\nListening... (speak now)")
        
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            
            try:
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                print("Processing...")
                
                text = self.recognizer.recognize_google(audio)
                print(f"\nYou said: \"{text}\"\n")
                return text
                
            except sr.WaitTimeoutError:
                print("\nNo speech detected. Try again.\n")
                return None
            except sr.UnknownValueError:
                print("\nCouldn't understand. Please try again.\n")
                return None
            except sr.RequestError as e:
                print(f"\nSpeech recognition error: {e}\n")
                return None
            except Exception as e:
                print(f"\nError: {e}\n")
                return None
        
    def capture_screen(self):
        screenshot = ImageGrab.grab()
        buffered = BytesIO()
        screenshot.save(buffered, format="JPEG", quality=75)
        img_str = base64.b64encode(buffered.getvalue()).decode()
        return img_str, screenshot
    
    def parse_coordinates_from_response(self, ai_response):
        coordinates = []
        
        pattern1 = r'\[x[:=]\s*(\d+)\s*,\s*y[:=]\s*(\d+)(?:\s*,\s*width[:=]\s*(\d+))?(?:\s*,\s*height[:=]\s*(\d+))?\]'
        matches1 = re.findall(pattern1, ai_response, re.IGNORECASE)
        
        for match in matches1:
            coord = {
                'x': int(match[0]),
                'y': int(match[1]),
                'width': int(match[2]) if match[2] else 100,
                'height': int(match[3]) if match[3] else 50
            }
            coordinates.append(coord)
        
        if not coordinates:
            lines = ai_response.split('\n')
            for line in lines:
                x_match = re.search(r'x[:=]\s*(\d+)', line, re.IGNORECASE)
                y_match = re.search(r'y[:=]\s*(\d+)', line, re.IGNORECASE)
                
                if x_match and y_match:
                    coord = {
                        'x': int(x_match.group(1)),
                        'y': int(y_match.group(1)),
                        'width': 150,
                        'height': 50
                    }
                    coordinates.append(coord)
        
        return coordinates
    
    def create_highlighted_screenshot(self, screenshot, coordinates, labels=None):
        img = screenshot.copy()
        draw = ImageDraw.Draw(img, 'RGBA')
        
        try:
            font = ImageFont.truetype("arial.ttf", 32)
            small_font = ImageFont.truetype("arial.ttf", 20)
        except:
            try:
                font = ImageFont.truetype("C:\\Windows\\Fonts\\Arial.ttf", 32)
                small_font = ImageFont.truetype("C:\\Windows\\Fonts\\Arial.ttf", 20)
            except:
                font = ImageFont.load_default()
                small_font = ImageFont.load_default()
        
        for i, coord in enumerate(coordinates):
            x = max(0, coord.get('x', 0))
            y = max(0, coord.get('y', 0))
            width = max(50, coord.get('width', 150))
            height = max(50, coord.get('height', 50))
            
            x2 = x + width
            y2 = y + height
            
            for offset in range(8, 0, -2):
                draw.rectangle(
                    [x - offset, y - offset, x2 + offset, y2 + offset],
                    outline=(255, 255, 0, 100),
                    width=2
                )
            
            draw.rectangle(
                [x, y, x2, y2],
                fill=(255, 0, 0, 80),
                outline=None
            )
            
            draw.rectangle(
                [x, y, x2, y2],
                outline=(255, 0, 0, 255),
                width=6
            )
            
            if width > 20 and height > 20:
                inner_x1 = x + 3
                inner_y1 = y + 3
                inner_x2 = x2 - 3
                inner_y2 = y2 - 3
                
                if inner_x2 > inner_x1 and inner_y2 > inner_y1:
                    draw.rectangle(
                        [inner_x1, inner_y1, inner_x2, inner_y2],
                        outline=(255, 255, 255, 255),
                        width=2
                    )
            
            step_num = i + 1
            circle_radius = 30
            circle_x = x2 + circle_radius + 10
            circle_y = y + height // 2
            
            if circle_x + circle_radius > img.width:
                circle_x = x - circle_radius - 10
            
            draw.ellipse(
                [circle_x - circle_radius + 3, circle_y - circle_radius + 3,
                 circle_x + circle_radius + 3, circle_y + circle_radius + 3],
                fill=(0, 0, 0, 150)
            )
            
            draw.ellipse(
                [circle_x - circle_radius, circle_y - circle_radius,
                 circle_x + circle_radius, circle_y + circle_radius],
                fill=(255, 0, 0, 255),
                outline=(255, 255, 255, 255),
                width=4
            )
            
            text = str(step_num)
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            draw.text(
                (circle_x - text_width // 2 + 2, circle_y - text_height // 2 + 2),
                text,
                fill=(0, 0, 0, 200),
                font=font
            )
            
            draw.text(
                (circle_x - text_width // 2, circle_y - text_height // 2),
                text,
                fill=(255, 255, 255, 255),
                font=font
            )
            
            if labels and i < len(labels):
                label_y = y - 40 if y > 40 else y2 + 15
                label_bbox = draw.textbbox((x, label_y), labels[i], font=small_font)
                draw.rectangle(
                    [label_bbox[0] - 5, label_bbox[1] - 5, 
                     label_bbox[2] + 5, label_bbox[3] + 5],
                    fill=(0, 0, 0, 200)
                )
                
                draw.text(
                    (x, label_y),
                    labels[i],
                    fill=(255, 255, 0, 255),
                    font=small_font
                )
        
        return img
    
    def analyze_task_with_gemini(self, screen_base64, task):
        if not self.api_key:
            return None, "No API key found. Please run setup."
        
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_request_interval:
            wait_time = self.min_request_interval - time_since_last
            time.sleep(wait_time)
        
        try:
            info = self.screen_info
            model_id = "gemini-2.5-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={self.api_key}"
            
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": f"""You are a helpful Windows assistant. Analyze this screenshot and provide step-by-step instructions to complete this task: "{task}"

SCREEN INFORMATION:
- Resolution: {info['width']}x{info['height']}
- DPI: {info['dpi_x']}x{info['dpi_y']}
- Scaling: {info['scaling_percent']}%

CRITICAL INSTRUCTION: For EVERY clickable element you mention, you MUST provide exact pixel coordinates in this format:
[x:pixel_x, y:pixel_y, width:element_width, height:element_height]

DO NOT write the instructions without coordinates. Every single step that involves clicking MUST have coordinates in brackets.

Example format:
1. Click the Start button [x:10, y:1050, width:40, height:40]
2. Type "Chrome" in the search box [x:50, y:1000, width:300, height:40]
3. Click on Chrome icon in results [x:60, y:950, width:200, height:50]

Analyze what you see and provide:
1. Brief description of current screen
2. Detailed steps with EXACT coordinates for each clickable area
3. Use actual pixel positions you see in the image

Format:

**Current Screen:**
[What you see]

**Steps:**
1. [Action] [x:X, y:Y, width:W, height:H]
2. [Action] [x:X, y:Y, width:W, height:H]
...

Remember: EVERY step that involves clicking something MUST include the [x:X, y:Y, width:W, height:H] format!"""
                            },
                            {
                                "inline_data": {
                                    "mime_type": "image/jpeg",
                                    "data": screen_base64
                                }
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.4,
                    "topK": 32,
                    "topP": 1,
                    "maxOutputTokens": 8192,
                }
            }
            
            response = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if 'candidates' in data and len(data['candidates']) > 0:
                    try:
                        candidate = data['candidates'][0]
                        finish_reason = candidate.get('finishReason', '')
                        if finish_reason == 'MAX_TOKENS':
                            return False, "Response too long. Try a simpler task."
                        
                        content = candidate.get('content', {})
                        if 'parts' in content and len(content['parts']) > 0:
                            text = content['parts'][0].get('text', '')
                            if text:
                                return True, text
                        
                        return False, "Unexpected response structure"
                    except Exception as e:
                        return False, f"Error parsing response: {str(e)}"
                else:
                    return False, "No valid response from AI"
            elif response.status_code == 400:
                error_data = response.json()
                error_msg = error_data.get('error', {}).get('message', 'Unknown error')
                return False, f"API Error: {error_msg}"
            elif response.status_code == 403:
                return False, "API Key Invalid. Run 'setup' to enter a new key"
            elif response.status_code == 429:
                return False, "Rate limit exceeded. Wait a moment."
            else:
                return False, f"API Error (Status {response.status_code})"
                
        except requests.exceptions.Timeout:
            return False, "Request timed out."
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def display_instructions(self, instructions_text):
        print("\n" + "─"*60)
        print(instructions_text)
        print("─"*60 + "\n")

    def run_task(self, task):
        if not self.api_key:
            print("\nNo API key found!")
            if self.setup_api_key():
                print("\nSetup complete!\n")
            else:
                return False
        
        print(f"\nPreparing to capture screen in 5 seconds...")
        for i in range(5, 0, -1):
            print(f"{i}...", end=" ", flush=True)
            time.sleep(1)
        print("\n")
        
        print(f"Capturing screen...")
        
        screen_base64, screenshot = self.capture_screen()
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        screenshot_path = f"screenshot_{timestamp}.png"
        screenshot.save(screenshot_path)
        
        print(f"Analyzing with AI... (this may take 30-60 seconds)")
        success, result = self.analyze_task_with_gemini(screen_base64, task)
        
        if success:
            self.display_instructions(result)
            coordinates = self.parse_coordinates_from_response(result)
            
            if coordinates:
                print(f"Found {len(coordinates)} clickable areas")
                highlighted = self.create_highlighted_screenshot(screenshot, coordinates)
                highlighted_path = f"highlighted_{timestamp}.png"
                highlighted.save(highlighted_path)
                
                print(f"Saved: {highlighted_path}")
                print(f"\nOpen '{highlighted_path}' to see where to click!\n")
            else:
                print("\nNo coordinates found in response")
                print(f"Screenshot saved: {screenshot_path}\n")
            
            return True
        else:
            print(f"\n{result}\n")
            if "API" in result or "key" in result.lower() or "403" in result:
                retry = input("Try setup again? (y/n): ").strip().lower()
                if retry == 'y':
                    if self.setup_api_key():
                        return self.run_task(task)
            return False

def main():
    print("\n" + "="*60)
    print("        AI Screen Assistant with Voice")
    print("="*60)
    
    assistant = ScreenAssistant()
    
    if not assistant.api_key:
        print("\nFirst time setup required")
        if not assistant.setup_api_key():
            print("\nSetup failed. Exiting...\n")
            return
    
    print("\n" + "-"*60)
    print("  Available Tasks:")
    print("  - Open browser")
    print("  - Open Task Manager")
    print("  - Change wallpaper")
    print("  - Connect to WiFi")
    print("  - Any Windows task!")
    print("-"*60)
    
    while True:
        print("\nHow can I help you?")
        print("  [Type your request]")
        print("  [Say 'voice' to use microphone]")
        print("  [Type 'quit' to exit]\n")
        
        task = input("> ").strip()
        
        if not task:
            continue
        
        if task.lower() in ['quit', 'exit', 'q']:
            print("\nGoodbye!\n")
            break
            
        if task.lower() == 'setup':
            assistant.setup_api_key()
            continue
        
        if task.lower() in ['voice', 'v', 'mic', 'speak']:
            voice_task = assistant.listen_for_voice_command()
            if voice_task:
                task = voice_task
            else:
                continue
        
        assistant.run_task(task)

if __name__ == "__main__":
    main()