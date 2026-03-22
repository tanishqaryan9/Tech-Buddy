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
import tkinter as tk
from tkinter import ttk
import threading

class OverlayWindow:
    """Transparent overlay window to show highlights on screen"""
    
    def __init__(self, coordinates, screen_width, screen_height):
        self.coordinates = coordinates
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.root = None
        self.canvas = None
        
    def create_overlay(self):
        """Create the transparent overlay window"""
        self.root = tk.Tk()
        self.root.title("Screen Assistant Overlay")
        
        # Make window fullscreen and transparent
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-topmost', True)
        self.root.attributes('-alpha', 0.7)  # Semi-transparent
        
        # Remove window decorations
        self.root.overrideredirect(True)
        
        # Make window click-through on Windows
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            style = style | 0x80000 | 0x20  # WS_EX_LAYERED | WS_EX_TRANSPARENT
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
        except:
            pass
        
        # Create canvas
        self.canvas = tk.Canvas(
            self.root,
            width=self.screen_width,
            height=self.screen_height,
            bg='black',
            highlightthickness=0
        )
        self.canvas.pack()
        
        # Set canvas transparency
        self.root.wm_attributes('-transparentcolor', 'black')
        
        # Draw highlights
        self.draw_highlights()
        
        # Add instructions
        self.show_instructions()
        
        # Bind escape key to close
        self.root.bind('<Escape>', lambda e: self.close())
        self.root.bind('<space>', lambda e: self.close())
        self.root.bind('<q>', lambda e: self.close())
        
        # Auto-close after 30 seconds
        self.root.after(30000, self.close)
        
        self.root.mainloop()
    
    def draw_highlights(self):
        """Draw all highlight boxes and numbers"""
        for i, coord in enumerate(self.coordinates):
            x = coord.get('x', 0)
            y = coord.get('y', 0)
            width = coord.get('width', 150)
            height = coord.get('height', 50)
            
            # Draw multiple layers for visibility
            
            # Outer glow (yellow)
            for offset in range(8, 0, -2):
                self.canvas.create_rectangle(
                    x - offset, y - offset,
                    x + width + offset, y + height + offset,
                    outline='#FFFF00',
                    width=2
                )
            
            # Main red box with semi-transparent fill
            self.canvas.create_rectangle(
                x, y, x + width, y + height,
                outline='#FF0000',
                fill='#FF0000',
                stipple='gray50',  # Makes it semi-transparent
                width=6
            )
            
            # Inner white border
            self.canvas.create_rectangle(
                x + 3, y + 3,
                x + width - 3, y + height - 3,
                outline='#FFFFFF',
                width=2
            )
            
            # Step number circle
            step_num = i + 1
            circle_radius = 30
            
            # Position circle
            circle_x = x + width + circle_radius + 10
            circle_y = y + height // 2
            
            # Keep on screen
            if circle_x + circle_radius > self.screen_width:
                circle_x = x - circle_radius - 10
            
            # Draw circle shadow
            self.canvas.create_oval(
                circle_x - circle_radius + 3,
                circle_y - circle_radius + 3,
                circle_x + circle_radius + 3,
                circle_y + circle_radius + 3,
                fill='#000000',
                outline=''
            )
            
            # Draw circle
            self.canvas.create_oval(
                circle_x - circle_radius,
                circle_y - circle_radius,
                circle_x + circle_radius,
                circle_y + circle_radius,
                fill='#FF0000',
                outline='#FFFFFF',
                width=4
            )
            
            # Draw number
            self.canvas.create_text(
                circle_x,
                circle_y,
                text=str(step_num),
                font=('Arial', 24, 'bold'),
                fill='#FFFFFF'
            )
            
            # Draw coordinate label
            label_text = f"Step {step_num}\n({x}, {y})"
            label_y = y - 60 if y > 60 else y + height + 20
            
            # Label background
            self.canvas.create_rectangle(
                x - 5, label_y - 5,
                x + 150, label_y + 35,
                fill='#000000',
                outline='#FFFF00',
                width=2
            )
            
            # Label text
            self.canvas.create_text(
                x + 5,
                label_y + 5,
                text=label_text,
                font=('Arial', 12, 'bold'),
                fill='#FFFF00',
                anchor='nw'
            )
    
    def show_instructions(self):
        """Show instructions banner at bottom of screen"""
        banner_height = 80
        banner_y = self.screen_height - banner_height
        
        # Banner background
        self.canvas.create_rectangle(
            0, banner_y,
            self.screen_width, self.screen_height,
            fill='#000000',
            outline='#FF0000',
            width=3
        )
        
        # Instructions text
        instructions = "Press ESC, SPACE, or Q to close overlay | Overlay auto-closes in 30 seconds"
        self.canvas.create_text(
            self.screen_width // 2,
            banner_y + banner_height // 2,
            text=instructions,
            font=('Arial', 16, 'bold'),
            fill='#FFFFFF'
        )
        
        # Blinking effect for visibility
        self.blink_banner(banner_y, banner_height)
    
    def blink_banner(self, banner_y, banner_height, count=0):
        """Make banner blink for attention"""
        if count < 6 and self.root:  # Blink 3 times
            color = '#FF0000' if count % 2 == 0 else '#00FF00'
            items = self.canvas.find_overlapping(0, banner_y, self.screen_width, self.screen_height)
            for item in items:
                if self.canvas.type(item) == 'rectangle':
                    self.canvas.itemconfig(item, outline=color)
            self.root.after(500, lambda: self.blink_banner(banner_y, banner_height, count + 1))
    
    def close(self):
        """Close the overlay"""
        if self.root:
            self.root.quit()
            self.root.destroy()

class ScreenAssistant:
    def __init__(self):
        self.running = False
        self.config_file = "config.json"
        self.api_key = self.load_api_key()
        self.screen_info = self.get_screen_info()
        self.last_request_time = 0
        self.min_request_interval = 4
        self.calibration_offset_x = 0
        self.calibration_offset_y = 0
        self.load_calibration()
        
    def get_screen_info(self):
        """Get detailed screen information with proper DPI handling"""
        try:
            user32 = ctypes.windll.user32
            shcore = ctypes.windll.shcore
            
            # Set process DPI awareness to Per-Monitor V2 (most accurate)
            try:
                # Try Per-Monitor V2 (Windows 10 1703+)
                shcore.SetProcessDpiAwareness(2)
            except:
                try:
                    # Fallback to Per-Monitor (Windows 8.1+)
                    shcore.SetProcessDpiAwareness(1)
                except:
                    # Fallback to System DPI Aware
                    user32.SetProcessDPIAware()
            
            # Get actual screen dimensions (physical pixels)
            screen_width = user32.GetSystemMetrics(0)
            screen_height = user32.GetSystemMetrics(1)
            
            # Get DPI
            hdc = user32.GetDC(0)
            dpi_x = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
            dpi_y = ctypes.windll.gdi32.GetDeviceCaps(hdc, 90)  # LOGPIXELSY
            user32.ReleaseDC(0, hdc)
            
            # Calculate scaling factor
            scaling = dpi_x / 96.0
            
            # Get the actual screenshot dimensions to verify
            test_screenshot = ImageGrab.grab()
            screenshot_width, screenshot_height = test_screenshot.size
            
            # Calculate the actual scaling factor based on screenshot vs display
            actual_scaling_x = screenshot_width / screen_width
            actual_scaling_y = screenshot_height / screen_height
            
            info = {
                'width': screen_width,
                'height': screen_height,
                'screenshot_width': screenshot_width,
                'screenshot_height': screenshot_height,
                'dpi_x': dpi_x,
                'dpi_y': dpi_y,
                'scaling': scaling,
                'scaling_percent': int(scaling * 100),
                'actual_scaling_x': actual_scaling_x,
                'actual_scaling_y': actual_scaling_y
            }
            
            return info
        except Exception as e:
            print(f"⚠️  Could not get screen info: {e}")
            return {
                'width': 1920,
                'height': 1080,
                'screenshot_width': 1920,
                'screenshot_height': 1080,
                'dpi_x': 96,
                'dpi_y': 96,
                'scaling': 1.0,
                'scaling_percent': 100,
                'actual_scaling_x': 1.0,
                'actual_scaling_y': 1.0
            }
    
    def display_screen_info(self):
        """Display screen information"""
        info = self.screen_info
        print("\n" + "="*70)
        print("🖥️  SCREEN INFORMATION")
        print("="*70)
        print(f"Display Resolution: {info['width']}x{info['height']}")
        print(f"Screenshot Size: {info['screenshot_width']}x{info['screenshot_height']}")
        print(f"DPI: {info['dpi_x']}x{info['dpi_y']}")
        print(f"Windows Scaling: {info['scaling_percent']}%")
        print(f"Actual Scaling Factor: {info['actual_scaling_x']:.3f}x")
        
        if info['actual_scaling_x'] != 1.0:
            print(f"\n⚠️  HIGH SCALING DETECTED ({info['scaling_percent']}%)!")
            print(f"   Screenshot is {info['actual_scaling_x']:.1f}x larger than display")
            print(f"   All coordinates will be divided by {info['actual_scaling_x']:.3f}")
            
        if info['scaling_percent'] == 150:
            print(f"\n💡 150% Scaling Example:")
            print(f"   AI sees: (1500, 900) → Display shows at: (1000, 600)")
        elif info['scaling_percent'] == 175:
            print(f"\n💡 175% Scaling Example:")
            print(f"   AI sees: (1750, 1050) → Display shows at: (1000, 600)")
        elif info['scaling_percent'] == 125:
            print(f"\n💡 125% Scaling Example:")
            print(f"   AI sees: (1250, 750) → Display shows at: (1000, 600)")
        
        print("="*70)
        
    def load_api_key(self):
        """Load API key from config file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    return config.get('api_key', '')
            except:
                return ''
        return ''
    
    def load_calibration(self):
        """Load calibration offsets"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.calibration_offset_x = config.get('offset_x', 0)
                    self.calibration_offset_y = config.get('offset_y', 0)
                    if self.calibration_offset_x != 0 or self.calibration_offset_y != 0:
                        print(f"✅ Loaded calibration: X offset={self.calibration_offset_x}, Y offset={self.calibration_offset_y}")
            except:
                pass
    
    def save_calibration(self, offset_x, offset_y):
        """Save calibration offsets"""
        config = {'api_key': self.api_key, 'offset_x': offset_x, 'offset_y': offset_y}
        with open(self.config_file, 'w') as f:
            json.dump(config, f)
        self.calibration_offset_x = offset_x
        self.calibration_offset_y = offset_y
        print(f"✅ Calibration saved: X offset={offset_x}, Y offset={offset_y}")
    
    def save_api_key(self, api_key):
        """Save API key to config file"""
        config = {'api_key': api_key}
        with open(self.config_file, 'w') as f:
            json.dump(config, f)
        self.api_key = api_key
        print("✅ API key saved successfully!")
    
    def calibrate_coordinates(self):
        """Interactive calibration tool to fix coordinate offsets"""
        print("\n" + "="*70)
        print("🎯 COORDINATE CALIBRATION TOOL")
        print("="*70)
        print("\n📋 This tool helps fix coordinate offsets.")
        print("\n📝 Instructions:")
        print("  1. We'll show a TEST overlay with a box at screen center")
        print("  2. You tell us if it's off (left/right/up/down)")
        print("  3. We'll calculate the offset and save it")
        
        input("\n👉 Press ENTER to show test overlay...")
        
        # Get screen center
        center_x = self.screen_info['width'] // 2
        center_y = self.screen_info['height'] // 2
        
        # Create test coordinate at center
        test_coord = {
            'x': center_x - 100,
            'y': center_y - 50,
            'width': 200,
            'height': 100
        }
        
        print(f"\n🎯 Showing test box at screen center: ({center_x}, {center_y})")
        print("   The red box should appear in the EXACT center of your screen")
        
        # Show overlay
        overlay = OverlayWindow(
            [test_coord],
            self.screen_info['width'],
            self.screen_info['height']
        )
        
        overlay_thread = threading.Thread(target=overlay.create_overlay)
        overlay_thread.daemon = True
        overlay_thread.start()
        overlay_thread.join()
        
        print("\n" + "="*70)
        print("📍 Where was the red box?")
        print("="*70)
        print("1. Perfect center (no adjustment needed)")
        print("2. Too far LEFT")
        print("3. Too far RIGHT")
        print("4. Too far UP")
        print("5. Too far DOWN")
        print("6. Diagonal offset (both X and Y)")
        
        choice = input("\n👉 Choose (1-6): ").strip()
        
        if choice == '1':
            print("✅ No calibration needed!")
            self.save_calibration(0, 0)
            return
        
        offset_x = 0
        offset_y = 0
        
        if choice in ['2', '3', '6']:
            offset_str = input("📏 How many pixels off horizontally? (e.g., 50, -30): ").strip()
            try:
                offset_x = int(offset_str)
                if choice == '2':  # Too far left, need to move right
                    offset_x = abs(offset_x)
                elif choice == '3':  # Too far right, need to move left
                    offset_x = -abs(offset_x)
            except:
                print("❌ Invalid input")
                return
        
        if choice in ['4', '5', '6']:
            offset_str = input("📏 How many pixels off vertically? (e.g., 40, -20): ").strip()
            try:
                offset_y = int(offset_str)
                if choice == '4':  # Too far up, need to move down
                    offset_y = abs(offset_y)
                elif choice == '5':  # Too far down, need to move up
                    offset_y = -abs(offset_y)
            except:
                print("❌ Invalid input")
                return
        
        self.save_calibration(offset_x, offset_y)
        
        print("\n✅ Calibration complete!")
        print(f"   All coordinates will be adjusted by: X+{offset_x}, Y+{offset_y}")
        
        # Show test again
        retry = input("\n🔄 Test again? (y/n): ").strip().lower()
        if retry == 'y':
            self.calibrate_coordinates()
        """Interactive setup for API key"""
        print("\n" + "="*70)
        print("       🆓 FREE GOOGLE GEMINI API KEY SETUP")
        print("="*70)
        print("\n📌 Get your FREE API key from Google AI Studio")
        print("\n🔗 Visit: https://aistudio.google.com/app/apikey")
        print("\n✨ Benefits:")
        print("  • Completely FREE")
        print("  • 15 requests per minute")
        print("  • 1 million tokens per day")
        print("  • No credit card required!")
        print("\n📝 Steps:")
        print("  1. Go to https://aistudio.google.com/app/apikey")
        print("  2. Sign in with your Google account")
        print("  3. Click 'Create API Key' or 'Get API Key'")
        print("  4. Copy the key (starts with 'AIza')")
        
        api_key = input("\n🔑 Paste your API key here: ").strip()
        
        if api_key and len(api_key) > 20:
            self.save_api_key(api_key)
            return True
        else:
            print("❌ Invalid API key. Please try again.")
            return False
        
    def capture_screen(self):
        """Capture the current screen"""
        screenshot = ImageGrab.grab()
        
        buffered = BytesIO()
        screenshot.save(buffered, format="JPEG", quality=75)
        img_str = base64.b64encode(buffered.getvalue()).decode()
        return img_str, screenshot
    
    def parse_coordinates_from_response(self, ai_response):
        """Parse coordinates from AI response and adjust for DPI scaling"""
        coordinates = []
        
        print("\n🔍 DEBUG: Parsing coordinates from response...")
        
        # Pattern: [x:123, y:456, width:100, height:50]
        pattern = r'\[x[:=]\s*(\d+)\s*,\s*y[:=]\s*(\d+)(?:\s*,\s*width[:=]\s*(\d+))?(?:\s*,\s*height[:=]\s*(\d+))?\]'
        matches = re.findall(pattern, ai_response, re.IGNORECASE)
        
        # Get scaling factor
        scaling_x = self.screen_info['actual_scaling_x']
        scaling_y = self.screen_info['actual_scaling_y']
        
        print(f"\n📐 SCALING ADJUSTMENT:")
        print(f"   Windows Scaling: {self.screen_info['scaling_percent']}%")
        print(f"   Scaling Factor: {scaling_x:.3f}x (X), {scaling_y:.3f}x (Y)")
        print(f"   Formula: display_coord = screenshot_coord / {scaling_x:.3f}")
        print()
        
        for i, match in enumerate(matches, 1):
            # AI provides coordinates based on screenshot (which may be scaled)
            # We need to convert to display coordinates
            original_x = int(match[0])
            original_y = int(match[1])
            original_width = int(match[2]) if match[2] else 100
            original_height = int(match[3]) if match[3] else 50
            
            # Adjust coordinates for scaling
            # At 175% scaling (1.75x), divide by 1.75 to get display coordinates
            adjusted_x = int(round(original_x / scaling_x))
            adjusted_y = int(round(original_y / scaling_y))
            adjusted_width = int(round(original_width / scaling_x))
            adjusted_height = int(round(original_height / scaling_y))
            
            # Apply calibration offset
            adjusted_x += self.calibration_offset_x
            adjusted_y += self.calibration_offset_y
            
            coord = {
                'x': adjusted_x,
                'y': adjusted_y,
                'width': adjusted_width,
                'height': adjusted_height,
                'original_x': original_x,
                'original_y': original_y
            }
            coordinates.append(coord)
            
            offset_info = ""
            if self.calibration_offset_x != 0 or self.calibration_offset_y != 0:
                offset_info = f" + calibration({self.calibration_offset_x:+d}, {self.calibration_offset_y:+d})"
            
            print(f"Step {i}:")
            print(f"  📸 Screenshot coords: ({original_x}, {original_y})")
            print(f"  📐 After scaling:     ({adjusted_x - self.calibration_offset_x}, {adjusted_y - self.calibration_offset_y})")
            print(f"  🎯 Final display:     ({adjusted_x}, {adjusted_y}){offset_info}")
            print(f"  📏 Size: {adjusted_width}×{adjusted_height}")
            print()
        
        # Fallback pattern
        if not coordinates:
            print("⚠️  No standard format found. Trying fallback pattern...")
            lines = ai_response.split('\n')
            for line in lines:
                x_match = re.search(r'x[:=]\s*(\d+)', line, re.IGNORECASE)
                y_match = re.search(r'y[:=]\s*(\d+)', line, re.IGNORECASE)
                
                if x_match and y_match:
                    original_x = int(x_match.group(1))
                    original_y = int(y_match.group(1))
                    
                    coord = {
                        'x': int(round(original_x / scaling_x)) + self.calibration_offset_x,
                        'y': int(round(original_y / scaling_y)) + self.calibration_offset_y,
                        'width': int(round(150 / scaling_x)),
                        'height': int(round(50 / scaling_y)),
                        'original_x': original_x,
                        'original_y': original_y
                    }
                    coordinates.append(coord)
                    print(f"✅ Fallback: ({original_x}, {original_y}) → ({coord['x']}, {coord['y']})")
        
        print(f"\n📊 Total coordinates found: {len(coordinates)}")
        
        if coordinates and scaling_x != 1.0:
            print(f"✅ All coordinates adjusted for {self.screen_info['scaling_percent']}% scaling")
        
        return coordinates
    
    def show_overlay(self, coordinates):
        """Show the transparent overlay on screen"""
        print("\n🎨 Creating live overlay on your screen...")
        print("💡 The overlay will appear in 2 seconds...")
        print("⚠️  Press ESC, SPACE, or Q to close the overlay")
        
        time.sleep(2)  # Give user time to read
        
        overlay = OverlayWindow(
            coordinates,
            self.screen_info['width'],
            self.screen_info['height']
        )
        
        # Run overlay in separate thread
        overlay_thread = threading.Thread(target=overlay.create_overlay)
        overlay_thread.daemon = True
        overlay_thread.start()
        overlay_thread.join()  # Wait for overlay to close
        
        print("\n✅ Overlay closed!")
    
    def analyze_task_with_gemini(self, screen_base64, task):
        """Use Google Gemini API to analyze screen"""
        if not self.api_key:
            return None, "Error: No API key found. Please run setup first."
        
        # Rate limiting
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_request_interval:
            wait_time = self.min_request_interval - time_since_last
            print(f"⏰ Rate limiting: Waiting {wait_time:.1f} seconds...")
            time.sleep(wait_time)
        
        try:
            print("🤖 Analyzing your screen with Google Gemini AI...")
            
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
- Display Resolution: {info['width']}x{info['height']}
- Screenshot Resolution: {info['screenshot_width']}x{info['screenshot_height']}
- DPI: {info['dpi_x']}x{info['dpi_y']}
- Windows Scaling: {info['scaling_percent']}%
- Scaling Factor: {info['actual_scaling_x']:.2f}x

IMPORTANT: Provide coordinates based on the SCREENSHOT resolution ({info['screenshot_width']}x{info['screenshot_height']}), not the display resolution.
The coordinates will be automatically adjusted for Windows scaling.

CRITICAL: For EVERY clickable element, provide exact coordinates in this format:
[x:pixel_x, y:pixel_y, width:element_width, height:element_height]

Every step with clicking MUST have coordinates!

Example:
1. Click Start button [x:10, y:1050, width:40, height:40]
2. Type in search box [x:50, y:1000, width:300, height:40]
3. Click result [x:60, y:950, width:200, height:50]

**Current Screen:**
[Brief description]

**Steps:**
1. [Action] [x:X, y:Y, width:W, height:H]
2. [Action] [x:X, y:Y, width:W, height:H]
..."""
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
            
            print(f"🔄 Connecting to Gemini API...")
            
            response = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=30
            )
            
            self.last_request_time = time.time()
            
            if response.status_code == 200:
                data = response.json()
                
                if 'candidates' in data and len(data['candidates']) > 0:
                    try:
                        candidate = data['candidates'][0]
                        
                        finish_reason = candidate.get('finishReason', '')
                        if finish_reason == 'MAX_TOKENS':
                            return False, "❌ Response too long. Try simpler task."
                        
                        content = candidate.get('content', {})
                        if 'parts' in content and len(content['parts']) > 0:
                            text = content['parts'][0].get('text', '')
                            if text:
                                print("✅ API call successful!")
                                return True, text
                        
                        return False, f"❌ Unexpected response structure"
                    except Exception as e:
                        return False, f"❌ Error parsing: {str(e)}"
                else:
                    return False, f"❌ No valid response"
            elif response.status_code == 400:
                error_data = response.json()
                error_msg = error_data.get('error', {}).get('message', 'Unknown error')
                return False, f"❌ API Error: {error_msg}"
            elif response.status_code == 403:
                return False, "❌ Invalid API Key\n\n💡 Run 'setup' command"
            elif response.status_code == 429:
                return False, "❌ Rate limit exceeded.\n\n💡 Wait 60 seconds and try again"
            else:
                return False, f"❌ API Error (Status {response.status_code})"
                
        except requests.exceptions.Timeout:
            return False, "❌ Request timed out."
        except Exception as e:
            return False, f"❌ Error: {str(e)}"
    
    def display_instructions(self, instructions_text):
        """Display AI instructions"""
        print("\n" + "="*70)
        print("📋 AI ASSISTANT RESPONSE")
        print("="*70)
        print(instructions_text)
        print("="*70 + "\n")

    def run_task(self, task):
        """Main function to process a task"""
        if not self.api_key:
            print("\n❌ No API key found!")
            if self.setup_api_key():
                print("\n✅ Setup complete! Let's try again.\n")
            else:
                return False
        
        print(f"\n📝 Task: {task}")
        print("📸 Capturing your screen...")
        
        screen_base64, screenshot = self.capture_screen()
        
        # Save screenshot
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        screenshot_path = f"screenshot_{timestamp}.png"
        screenshot.save(screenshot_path)
        print(f"✅ Screen captured: {screenshot_path}")
        
        # Get AI instructions
        success, result = self.analyze_task_with_gemini(screen_base64, task)
        
        if success:
            self.display_instructions(result)
            
            # Parse coordinates
            coordinates = self.parse_coordinates_from_response(result)
            
            if coordinates:
                print(f"\n🎯 Found {len(coordinates)} clickable areas!")
                
                # Display coordinates
                print("\n📍 Clickable Coordinates:")
                for i, coord in enumerate(coordinates, 1):
                    print(f"  Step {i}: X={coord.get('x')}, Y={coord.get('y')}, "
                          f"Width={coord.get('width')}, Height={coord.get('height')}")
                
                # Show live overlay
                print("\n" + "="*70)
                print("🎨 SHOWING LIVE OVERLAY ON YOUR SCREEN!")
                print("="*70)
                self.show_overlay(coordinates)
                
            else:
                print("\n⚠️  No coordinates found in AI response!")
                print("💡 Follow the text instructions above.")
            
            return True
        else:
            print(f"\n{result}")
            if "API" in result or "key" in result.lower():
                retry = input("\n🔄 Setup API key again? (y/n): ").strip().lower()
                if retry == 'y':
                    if self.setup_api_key():
                        return self.run_task(task)
            return False

def main():
    print("="*70)
    print("   🖥️  AI SCREEN ASSISTANT WITH LIVE OVERLAY  🎯")
    print("="*70)
    print("\n✨ NEW: Live transparent overlay on your screen!")
    print("✨ Powered by Google Gemini (FREE API)")
    print("\n✨ FEATURES:")
    print("  • Real-time transparent overlay on your actual screen")
    print("  • Bright red boxes show exactly where to click")
    print("  • Step numbers with coordinates")
    print("  • Press ESC/SPACE/Q to close overlay")
    print("  • Auto-closes after 30 seconds")
    print("  • 100% FREE!")
    
    assistant = ScreenAssistant()
    
    assistant.display_screen_info()
    
    if not assistant.api_key:
        print("\n" + "="*70)
        print("🔧 FIRST TIME SETUP REQUIRED")
        print("="*70)
        if not assistant.setup_api_key():
            print("\n❌ Setup failed. Exiting...")
            return
    else:
        print("\n✅ API key loaded from config")
    
    print("\n" + "="*70)
    print("🎯 COMMANDS:")
    print("="*70)
    print("  • Type a task (e.g., 'Open Chrome')")
    print("  • 'calibrate' - Fix coordinate offsets")
    print("  • 'info' - Show screen information")
    print("  • 'setup' - Change API key")
    print("  • 'quit' - Exit program")
    print("="*70)
    
    while True:
        print("\n" + "-"*70)
        task = input("👉 What to do? (or 'quit'/'info'/'setup'/'calibrate'): ").strip()
        
        if not task:
            print("⚠️  Please enter a task.")
            continue
        
        if task.lower() in ['quit', 'exit', 'q']:
            print("\n👋 Goodbye!")
            break
        
        if task.lower() == 'info':
            assistant.display_screen_info()
            continue
            
        if task.lower() == 'setup':
            assistant.setup_api_key()
            continue
        
        if task.lower() == 'calibrate':
            assistant.calibrate_coordinates()
            continue
        
        assistant.run_task(task)

if __name__ == "__main__":
    main()