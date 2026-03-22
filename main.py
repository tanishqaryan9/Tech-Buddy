import time
from ui import UI
from voice import VoiceHandler, ActionExecutor
from logic import ScreenLogic, ConfigManager
from api import APIHandler

class Assistant:
    def __init__(self):
        self.ui = UI()
        self.voice = VoiceHandler()
        self.executor = ActionExecutor(self.voice)
        self.logic = ScreenLogic()
        self.config = ConfigManager()
        self.api = APIHandler()
        self.mode = None

    def setup_api(self):
        self.ui.show_message("API Setup Required")
        api_key = self.ui.get_api_key()
        
        if self.config.validate_api_key(api_key):
            self.config.save_api_key(api_key)
            self.ui.show_success("API key saved")
            return True
        else:
            self.ui.show_error("Invalid API key")
            return False

    def run_guide_mode(self, task):
        if not self.config.api_key:
            if not self.setup_api():
                return False

        self.ui.show_countdown(5)
        self.ui.show_processing("Capturing screen...")
        
        screen_data, screenshot = self.logic.capture_screen()
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        screenshot.save(f"screenshot_{timestamp}.png")
        
        self.ui.show_processing("Analyzing with AI...")
        success, result = self.api.analyze_screen(
            self.config.api_key, 
            screen_data, 
            task, 
            self.logic.screen_info
        )
        
        if success:
            self.ui.show_instructions(result)
            coords = self.logic.parse_coordinates(result)
            self.ui.show_coordinates(coords)
            
            if coords:
                highlighted = self.logic.create_highlighted_screenshot(screenshot, coords)
                highlighted.save(f"highlighted_{timestamp}.png")
                self.ui.show_success(f"Saved highlighted_{timestamp}.png")
            return True
        else:
            self.ui.show_error(result)
            if "API" in result or "key" in result.lower():
                if self.ui.ask_retry() == 'y':
                    if self.setup_api():
                        return self.run_guide_mode(task)
            return False

    def run(self):
        self.ui.show_header()
        
        while True:
            if self.mode is None:
                self.ui.show_mode_menu()
                choice = self.ui.get_choice()
                
                if choice in ['3', 'exit', 'quit']:
                    self.ui.show_message("Goodbye")
                    break
                elif choice in ['1', 'action']:
                    self.mode = 'action'
                    self.ui.show_message("Action Mode activated")
                elif choice in ['2', 'guide']:
                    self.mode = 'guide'
                    self.ui.show_message("Guide Mode activated")
                    if not self.config.api_key:
                        if not self.setup_api():
                            self.mode = 'action'
                else:
                    self.ui.show_error("Invalid choice")
                    continue

            if self.mode == 'action':
                print("\n" + "-"*50)
                user_input = input("Type command or press Enter to speak: ").strip().lower()
                
                if user_input == 'menu':
                    self.mode = None
                    continue
                elif user_input == 'guide':
                    self.mode = 'guide'
                    self.ui.show_message("Switched to Guide Mode")
                    continue
                elif user_input in ['exit', 'quit']:
                    self.ui.show_message("Goodbye")
                    break
                elif user_input:
                    command = user_input
                else:
                    command = self.voice.listen()
                
                if command:
                    if not self.executor.execute(command):
                        break

            elif self.mode == 'guide':
                print("\n" + "-"*50)
                task = input("Describe task (or 'voice' to speak): ").strip().lower()
                
                if not task:
                    continue
                
                if task == 'menu':
                    self.mode = None
                    continue
                elif task == 'action':
                    self.mode = 'action'
                    self.ui.show_message("Switched to Action Mode")
                    continue
                elif task in ['exit', 'quit']:
                    self.ui.show_message("Goodbye")
                    break
                elif task in ['voice', 'speak']:
                    task = self.voice.listen()
                    if not task:
                        continue
                elif task == 'setup':
                    self.setup_api()
                    continue
                
                self.run_guide_mode(task)

if __name__ == "__main__":
    assistant = Assistant()
    assistant.run()