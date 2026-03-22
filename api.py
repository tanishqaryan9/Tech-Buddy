import google.generativeai as genai
from PIL import Image
import io
import base64

class APIHandler:
    def analyze_screen(self, api_key, image_data, task, screen_info):
        try:
            # Configure the API key
            genai.configure(api_key=api_key)
            
            # Create the model
            model = genai.GenerativeModel('gemini-2.0-flash')
            
            # Convert base64 image data to PIL Image
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            
            # Create the prompt
            prompt = f"""Screen resolution: {screen_info['width']}x{screen_info['height']}

Task: {task}

Provide step-by-step instructions. If you need to specify a location, use coordinates in format (x, y)."""
            
            # Generate response
            response = model.generate_content([prompt, image])
            
            return True, response.text
            
        except Exception as e:
            error_msg = str(e).lower()
            
            # Handle different error types
            if 'api key' in error_msg or 'authentication' in error_msg or 'invalid' in error_msg:
                return False, "Invalid API key"
            elif 'quota' in error_msg or 'rate limit' in error_msg:
                return False, "Rate limit exceeded"
            elif 'resource exhausted' in error_msg:
                return False, "API quota exhausted"
            else:
                return False, f"Error: {str(e)}"