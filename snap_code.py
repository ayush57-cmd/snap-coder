import ctypes
import logging
import os
import re
import sys
import threading
import traceback
import winsound
import pyperclip
from PIL import ImageGrab
from pynput import keyboard
from google import genai
from google.genai import types

# Determine base folder (works both for .py and compiled .exe)
BASE_DIR = os.path.dirname(
    sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
)
LOG_PATH = os.path.join(BASE_DIR, "snapcode.log")

# Configure detailed logging to snapcode.log
logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# Fix Windows DPI scaling so screenshots aren't cropped
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception as e:
    logging.warning(f"Could not set DPI awareness: {e}")

def load_config():
    config_path = os.path.join(BASE_DIR, "config.txt")
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    hotkey = "`"  # Default: Single backtick (`) key only

    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f.readlines() if line.strip()]
            if len(lines) >= 1 and lines[0] != "PASTE_YOUR_GEMINI_API_KEY_HERE":
                api_key = lines[0]
            if len(lines) >= 2:
                hotkey = lines[1]

    return api_key, hotkey

MODEL_ID = "gemini-4-hydrogen"
API_KEY, HOTKEY = load_config()

if not API_KEY:
    logging.error("Startup failed: Missing or placeholder API key in config.txt")
    winsound.Beep(300, 500)
    sys.exit(1)

logging.info(f"SnapCode started. Listening for '{HOTKEY}' using model '{MODEL_ID}'.")

client = genai.Client(api_key=API_KEY)
is_processing = False

def clean_code_output(text: str) -> str:
    text = text.strip()
    match = re.search(r"```(?:\w+)?\n(.*?)```", text, re.DOTALL)
    return match.group(1).strip() if match else text

def process_screenshot():
    global is_processing
    if is_processing:
        logging.info("Hotkey ignored: already processing a screenshot.")
        return
    is_processing = True
    try:
        logging.info("Hotkey triggered! Capturing screenshot...")
        winsound.Beep(600, 100)
        screenshot = ImageGrab.grab(all_screens=True)
        logging.info(f"Screenshot captured ({screenshot.width}x{screenshot.height}). Sending to Gemini...")

        prompt = (
            "Analyze this screenshot. If there is a coding problem, error, or prompt, "
            "write the complete, working code solution. If there is code shown on screen, "
            "transcribe or fix it accurately. Return ONLY raw, runnable code. "
            "Do NOT include markdown formatting, backticks, or explanations."
        )

        response = client.models.generate_content(
            model=MODEL_ID,
            contents=[prompt, screenshot],
            config=types.GenerateContentConfig(temperature=0.1),
        )

        if response.text:
            clean_text = clean_code_output(response.text)
            pyperclip.copy(clean_text)
            logging.info(f"Success! Copied {len(clean_text)} characters to clipboard.")
            winsound.Beep(1000, 100)
            winsound.Beep(1300, 120)
        else:
            logging.warning("Gemini returned an empty response (possibly blocked or no text output).")
            winsound.Beep(300, 300)
    except Exception as e:
        logging.error(f"Error during screenshot/API call: {e}\n{traceback.format_exc()}")
        winsound.Beep(300, 300)
    finally:
        is_processing = False

def on_activate():
    threading.Thread(target=process_screenshot, daemon=True).start()

if __name__ == "__main__":
    try:
        with keyboard.GlobalHotKeys({HOTKEY: on_activate}) as listener:
            listener.join()
    except Exception as e:
        logging.critical(f"Hotkey listener crashed: {e}\n{traceback.format_exc()}")