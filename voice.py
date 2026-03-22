import speech_recognition as sr
import pyttsx3
import pyautogui
import webbrowser
import os
import time
import pygetwindow as gw

class VoiceHandler:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 170)
        self.recognizer = sr.Recognizer()
        
    def speak(self, text):
        self.engine.say(text)
        self.engine.runAndWait()

    def listen(self):
        with sr.Microphone() as source:
            print("Listening...")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            self.recognizer.pause_threshold = 1
            
            try:
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                print("Processing...")
                command = self.recognizer.recognize_google(audio, language="en-in")
                print(f"You said: {command}")
                return command.lower()
            except sr.WaitTimeoutError:
                print("No speech detected")
                return ""
            except sr.UnknownValueError:
                print("Could not understand")
                return ""
            except Exception as e:
                print(f"Error: {e}")
                return ""

class ActionExecutor:
    def __init__(self, voice_handler):
        self.voice = voice_handler
        self.shortcuts = {
            "open notepad": "notepad",
            "open calculator": "calc",
            "open camera": "start microsoft.windows.camera:",
            "open vs code": "code",
        }

    def focus_window(self, title):
        windows = gw.getWindowsWithTitle(title)
        if windows:
            win = windows[0]
            win.activate()
            time.sleep(0.3)
            return win
        return None

    def execute(self, command):
        if not command:
            return True

        for phrase, cmd in self.shortcuts.items():
            if phrase in command:
                self.voice.speak(f"Opening {phrase.split()[-1]}")
                os.system(cmd)
                return True

        if 'minimize window' in command or 'minimise window' in command:
            win = self.focus_window("Visual Studio Code")
            if win:
                win.minimize()
                self.voice.speak("Window minimized")
            else:
                self.voice.speak("Window not found")

        elif 'maximize window' in command or 'maximise window' in command:
            win = self.focus_window("Visual Studio Code")
            if win:
                win.maximize()
                self.voice.speak("Window maximized")
            else:
                self.voice.speak("Window not found")

        elif 'close window' in command or 'close vscode' in command:
            win = self.focus_window("Visual Studio Code")
            if win:
                win.close()
                self.voice.speak("Window closed")
            else:
                self.voice.speak("Window not found")

        elif 'lock screen' in command:
            self.voice.speak("Locking screen")
            pyautogui.hotkey('win', 'l')

        elif 'show desktop' in command:
            self.voice.speak("Showing Desktop")
            pyautogui.hotkey('win', 'd')

        elif 'shutdown' in command:
            self.voice.speak("Shutting down")
            os.system("shutdown /s /t 1")

        elif 'restart' in command:
            self.voice.speak("Restarting")
            os.system("shutdown /r /t 1")

        elif 'sleep' in command:
            self.voice.speak("Sleep mode activated")
            os.system("rundll32.exe powrprof.dll,SetSuspendState Sleep")

        elif 'logout' in command or 'log out' in command:
            self.voice.speak("Logging out")
            os.system("shutdown /l")

        elif 'open command prompt' in command or 'open cmd' in command:
            self.voice.speak("Opening Command Prompt")
            os.system("start cmd")

        elif 'open task manager' in command:
            pyautogui.hotkey('ctrl', 'shift', 'esc')
            self.voice.speak("Opening Task Manager")

        elif 'open run' in command:
            pyautogui.hotkey('win', 'r')
            self.voice.speak("Opening Run")

        elif 'open file' in command or 'open explorer' in command:
            pyautogui.hotkey('win', 'e')
            self.voice.speak("Opening File Explorer")

        elif 'open google' in command:
            webbrowser.open("https://www.google.com")
            self.voice.speak("Opening Google")

        elif 'open youtube' in command:
            webbrowser.open("https://www.youtube.com")
            self.voice.speak("Opening YouTube")

        elif 'take screenshot' in command or 'screenshot' in command:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            pyautogui.screenshot(f"screenshot_{timestamp}.png")
            self.voice.speak("Screenshot saved")

        elif 'volume up' in command:
            pyautogui.press("volumeup")
            self.voice.speak("Volume increased")

        elif 'volume down' in command:
            pyautogui.press("volumedown")
            self.voice.speak("Volume decreased")

        elif 'mute' in command:
            pyautogui.press("volumemute")
            self.voice.speak("Volume muted")

        elif 'exit' in command or 'quit' in command:
            self.voice.speak("Goodbye")
            return False

        else:
            self.voice.speak("Command not recognized")
        
        return True