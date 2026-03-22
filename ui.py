import time

class UI:
    def show_header(self):
        print("\n" + "="*50)
        print("Voice & Screen Assistant")
        print("="*50)

    def show_mode_menu(self):
        print("\nSelect Mode:")
        print("1. Action Mode - Execute tasks automatically")
        print("2. Guide Mode - Get AI help with screen")
        print("3. Exit")

    def get_choice(self):
        return input("\nEnter choice: ").strip().lower()

    def show_message(self, msg):
        print(f"\n{msg}")

    def show_error(self, msg):
        print(f"\nError: {msg}")

    def show_success(self, msg):
        print(f"\nSuccess: {msg}")

    def get_api_key(self):
        return input("\nEnter API key: ").strip()

    def show_countdown(self, seconds):
        for i in range(seconds, 0, -1):
            print(f"Capturing in {i}...", end="\r")
            time.sleep(1)
        print("Capturing now...     ")

    def show_processing(self, msg):
        print(f"\n{msg}")

    def show_instructions(self, text):
        print("\n" + "-"*50)
        print("Instructions:")
        print("-"*50)
        print(text)
        print("-"*50)

    def show_coordinates(self, coords):
        if coords:
            print("\nCoordinates found:")
            for coord in coords:
                print(f"  - {coord}")
        else:
            print("\nNo specific coordinates found")

    def ask_retry(self):
        return input("\nRetry API setup? (y/n): ").strip().lower()