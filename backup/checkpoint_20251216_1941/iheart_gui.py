import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                            QHBoxLayout, QPushButton, QLabel, QLineEdit,
                            QStatusBar, QMessageBox, QTextEdit, QFrame,
                            QSystemTrayIcon, QMenu, QGraphicsOpacityEffect, QComboBox,
                            QTabWidget, QFormLayout, QDoubleSpinBox, QSlider, QGroupBox,
                            QSpinBox, QFileDialog, QCheckBox, QProgressBar, QGraphicsDropShadowEffect)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation, QEasingCurve, QSize
from PyQt6.QtGui import QFont, QIcon, QPalette, QColor, QAction, QPainter, QLinearGradient, QPen
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
from cryptography.fernet import Fernet
try:
    from dotenv import load_dotenv
    HAS_DOTENV = True
except ImportError:
    HAS_DOTENV = False

import json
from datetime import datetime, time, timedelta
import time 
import main 
import pythoncom  
import logging
import sounddevice as sd 
try:
    from audio_processing import AudioProcessor, AudioProcessingConfig
    HAS_AUDIO_PROCESSING = True
except ImportError:
    HAS_AUDIO_PROCESSING = False
    class AudioProcessor: pass
    class AudioProcessingConfig: pass
    logging.warning("audio_processing module not found. Processing features disabled.")
import subprocess
from screeninfo import get_monitors

from config import GUI_LOG_FILE_PATH, IHEART_USERNAME, IHEART_PASSWORD, ENABLE_COMPRESSION, MP3_BITRATE, DELETE_ORIGINAL_WAV

logging.info("--- GUI MODULE LOADED ---")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(threadName)s - [GUI] %(message)s', 
    handlers=[
        logging.FileHandler(GUI_LOG_FILE_PATH, encoding='utf-8'), 
        logging.StreamHandler(sys.stdout)
    ],
    force=True
)
logging.info("--- GUI Log file initialized ---")

try:
    import numpy as np
except ImportError:
    class NumpyFallback:
        def sqrt(self, x):
            if isinstance(x, (int, float)): return x ** 0.5
            elif isinstance(x, list): return [val**0.5 for val in x if isinstance(val, (int, float))]
            return 0
        def mean(self, x):
            if not isinstance(x, list) or not x: return 0
            numeric_x = [val for val in x if isinstance(val, (int, float))]
            if not numeric_x: return 0
            return sum(numeric_x) / len(numeric_x)
        def square(self, x):
            if not isinstance(x, list): return []
            return [val * val for val in x if isinstance(val, (int, float))]
    np = NumpyFallback()
    logging.warning("NumPy not found, using fallback implementation for audio level calculation")

STYLE_SHEET = """
QMainWindow {
    background-color: #111112;
}
QLabel {
    color: #e0e0e0;
    font-size: 14px;
}
QTextEdit {
    background-color: #18181a;
    border: 1px solid #2a2a2d;
    border-radius: 5px;
    padding: 5px;
    font-family: 'Consolas', monospace;
    color: #e0e0e0;
}
QPushButton {
    background-color: #232325;
    color: #e0e0e0;
    border: 1px solid #8a1818;
    border-radius: 5px;
    padding: 10px;
    font-size: 14px;
    min-width: 150px;
    transition: background 0.2s, border 0.2s, box-shadow 0.2s, transform 0.15s;
}
QPushButton:hover {
    background-color: #2d1515;
    border: 1.5px solid #e74c3c;
    color: #fff;
    box-shadow: 0 0 16px 2px #e74c3c80;
    transform: scale(1.05);
}
QPushButton:pressed {
    background-color: #8a1818;
    border: 1.5px solid #c0392b;
    color: #fff;
    box-shadow: 0 0 6px 1px #c0392b80 inset;
    transform: scale(0.98);
}
QPushButton:disabled {
    background-color: #18181a;
    color: #666666;
    border: 1px solid #2a2a2d;
    box-shadow: none;
}
QFrame#statusFrame {
    background-color: #18181a;
    border: 1px solid #2a2a2d;
    border-radius: 5px;
}
QLabel#statusLabel {
    font-size: 16px;
    font-weight: bold;
    color: #e0e0e0;
    padding: 5px;
}
QPushButton#recordButton {
    background-color: #b32626;
    border: 2px solid #ff3b3b;
    color: #fff;
    font-weight: bold;
    letter-spacing: 1px;
    box-shadow: 0 0 8px 0 #ff3b3b40;
    transition: background 0.2s, border 0.2s, box-shadow 0.2s, transform 0.15s;
}
QPushButton#recordButton:hover {
    background-color: #ff3b3b;
    border: 2px solid #e74c3c;
    color: #fff;
    box-shadow: 0 0 24px 4px #e74c3ccc;
    transform: scale(1.07);
}
QPushButton#recordButton:pressed {
    background-color: #8a1818;
    border: 2px solid #c0392b;
    color: #fff;
    box-shadow: 0 0 8px 1px #c0392b80 inset;
    transform: scale(0.98);
}
QPushButton#recordButton:disabled {
    background-color: #18181a;
    color: #666666;
    border: 2px solid #2a2a2d;
    box-shadow: none;
}
QPushButton#scheduleButton {
    background-color: #232325;
    border: 1.5px solid #8a1818;
    color: #e0e0e0;
}
QPushButton#scheduleButton:hover {
    background-color: #2d1515;
    border: 1.5px solid #e74c3c;
    color: #fff;
    box-shadow: 0 0 16px 2px #e74c3c80;
    transform: scale(1.05);
}
QPushButton#scheduleButton:pressed {
    background-color: #8a1818;
    border: 1.5px solid #c0392b;
    color: #fff;
    box-shadow: 0 0 6px 1px #c0392b80 inset;
    transform: scale(0.98);
}
QPushButton#scheduleButton:disabled {
    background-color: #18181a;
    color: #666666;
    border: 1.5px solid #2a2a2d;
    box-shadow: none;
}
QTabWidget::pane {
    border: 1px solid #2a2a2d;
    background-color: #111112;
}
QTabBar::tab {
    background-color: #18181a;
    color: #e0e0e0;
    border: 1px solid #2a2a2d;
    border-bottom-color: #2a2a2d;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    min-width: 8ex;
    padding: 8px;
}
QTabBar::tab:selected {
    background-color: #232325;
    border-bottom-color: #232325;
}
QTabBar::tab:!selected {
    margin-top: 2px;
}
QLineEdit {
    background-color: #18181a;
    border: 1px solid #2a2a2d;
    border-radius: 5px;
    padding: 5px;
    color: #e0e0e0;
}
QComboBox {
    background-color: #18181a;
    border: 1px solid #2a2a2d;
    border-radius: 5px;
    padding: 5px;
    color: #e0e0e0;
    min-width: 6em;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 15px;
    border-left-width: 1px;
    border-left-color: #2a2a2d;
    border-left-style: solid;
    border-top-right-radius: 3px;
    border-bottom-right-radius: 3px;
}
QComboBox QAbstractItemView {
    background-color: #18181a;
    border: 1px solid #2a2a2d;
    selection-background-color: #2d1515;
    selection-color: #e0e0e0;
}
QProgressBar {
    border: 1px solid #2a2a2d;
    border-radius: 5px;
    text-align: center;
    background-color: #18181a;
}
QProgressBar::chunk {
    background-color: #2d1515;
}
QCheckBox {
    color: #e0e0e0;
}
QCheckBox::indicator {
    width: 13px;
    height: 13px;
}
QCheckBox::indicator:unchecked {
    border: 1px solid #2a2a2d;
    background-color: #18181a;
}
QCheckBox::indicator:checked {
    border: 1px solid #2a2a2d;
    background-color: #2d862d; /* Use a standard green for checked state */
}
QGroupBox {
    border: 1px solid #2a2a2d;
    border-radius: 5px;
    margin-top: 1ex;
    padding-top: 10px;
    color: #e0e0e0;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top center;
    padding: 0 3px;
}
QSlider::groove:horizontal {
    border: 1px solid #2a2a2d;
    height: 8px;
    background: #18181a;
    margin: 2px 0;
    border-radius: 4px;
}
QSlider::handle:horizontal {
    background: #2d1515;
    border: 1px solid #5d5d5d;
    width: 18px;
    margin: -2px 0;
    border-radius: 9px;
}

"""

class IHeartAutomation(QThread):
    status_update = pyqtSignal(str)

    def __init__(self, username="rvicks@gmail.com", password="7474"):
        super().__init__()
        self.username = username
        self.password = password
        self.driver = None
        self.keep_running = True
        self.setObjectName("AutomationThread")

    def stop(self):
        logging.info("Stop requested for automation thread.")
        self.keep_running = False
        if self.driver:
            try:
                logging.info("Attempting to quit WebDriver.")
                self.driver.quit()
                logging.info("WebDriver quit successfully.")
            except Exception as e:
                logging.error(f"Error quitting WebDriver: {e}")
                pass # Continue even if quit fails

    def run(self):
        logging.info("--- IHeartAutomation Thread Started ---")
        self.status_update.emit("--- IHeartAutomation Thread Started ---")

        com_initialized = False
        try:
            logging.info("Initializing COM...")
            self.status_update.emit("Initializing COM...")
            pythoncom.CoInitialize()
            com_initialized = True
            logging.info("COM Initialized.")
            self.status_update.emit("COM Initialized.")
        except Exception as com_error:
            logging.critical(f"CRITICAL ERROR: Failed to initialize COM: {com_error}", exc_info=True)
            self.status_update.emit(f"CRITICAL ERROR: Failed to initialize COM: {com_error}")
            return # Cannot proceed without COM

        try:
            logging.info("Initializing browser...")
            self.status_update.emit("Initializing browser...")

            chrome_options = Options()
            # Ensure audio plays automatically
            chrome_options.add_argument("--autoplay-policy=no-user-gesture-required")
            chrome_options.add_argument("--disable-features=AudioServiceOutOfProcess")
            # Remove --start-maximized and set window size to 30% of screen
            # chrome_options.add_argument("--start-maximized")
            # Set window size after driver starts
            try:
                self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
                try:
                    import pyautogui
                    screen_w, screen_h = pyautogui.size()
                    win_w = int(screen_w * 0.3)
                    win_h = int(screen_h * 0.3)
                    self.driver.set_window_size(win_w, win_h)
                    self.driver.set_window_position(0, 0)
                    logging.info(f"WebDriver started successfully with size {win_w}x{win_h}.")
                    self.status_update.emit(f"WebDriver started successfully with size {win_w}x{win_h}.")
                except Exception as size_err:
                    logging.warning(f"Could not set browser window size: {size_err}")
                    self.status_update.emit(f"Warning: Could not set window size: {size_err}")
            except Exception as e:
                logging.error(f"Failed to initialize ChromeDriver with webdriver_manager: {e}", exc_info=True)
                self.status_update.emit(f"Failed to initialize ChromeDriver: {e}")
                self.driver = None
                return

            # Detect and log all monitors
            try:
                monitors = get_monitors()
                for idx, m in enumerate(monitors):
                    logging.info(f"Monitor {idx}: x={m.x}, y={m.y}, width={m.width}, height={m.height}")
                # Default to primary (first in list), but can be changed
                monitor_index = 1  # Change to 1 or 2 as needed
                monitor = monitors[monitor_index]
                x, y = monitor.x, monitor.y
                # Set browser window size and position
                try:
                    # Place on monitor 1 at (1920, 0), size 1200x900 for better visibility
                    self.driver.set_window_position(1920, 0)
                    self.driver.set_window_size(1200, 900)
                    logging.info("Browser placed at monitor 1 (1920,0) size 1200x900.")
                except Exception as e:
                    logging.warning(f"Could not set window size: {e}")
                logging.info(f"Browser placed at monitor {monitor_index} ({x},{y}) size 1200x900.")
                self.status_update.emit(f"Browser placed at monitor {monitor_index} ({x},{y}) size 1200x900.")
            except Exception as size_err:
                logging.warning(f"Could not set browser window position/size: {size_err}")
                self.status_update.emit(f"Warning: Could not set window position/size: {size_err}")

            target_url = "https://www.iheart.com/live/newsradio-830-khvh-4748/"
            logging.info(f"Navigating to {target_url}...")
            self.status_update.emit(f"Navigating to {target_url}...")
            try:
                self.driver.get(target_url)
                logging.info(f"Navigation complete. Current URL: {self.driver.current_url}")
                self.status_update.emit(f"Current URL: {self.driver.current_url}")
            except Exception as nav_error:
                logging.error(f"Error navigating to {target_url}: {nav_error}", exc_info=True)
                self.status_update.emit(f"Error navigating to {target_url}: {nav_error}")
                if self.driver:
                    try: self.driver.quit()
                    except: pass
                return

            # --- Page Interaction ---
            try:
                logging.info("Waiting for page body to load...")
                self.status_update.emit("Waiting for page body to load...")
                logging.info(f"DEBUG: WebDriverWait in globals: {'WebDriverWait' in globals()} | EC in globals: {'EC' in globals()} | By in globals: {'By' in globals()}")
                try:
                    from selenium.webdriver.support.ui import WebDriverWait
                    from selenium.webdriver.support import expected_conditions as EC
                    from selenium.webdriver.common.by import By
                except Exception as import_err:
                    logging.error(f"Could not import WebDriverWait, EC, or By locally: {import_err}")
                WebDriverWait(self.driver, 30).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                logging.info("Page body loaded.")
                self.status_update.emit("Page body loaded.")
                # --- Handle Login/Register Popup if Present ---
                try:
                    from selenium.webdriver.common.by import By
                    from selenium.webdriver.common.keys import Keys
                    import time
                    popup_handled = False
                    # Wait briefly for popup to appear
                    for _ in range(10):
                        modals = self.driver.find_elements(By.XPATH, "//div[contains(., 'Connect with your favorites')]")
                        if modals:
                            logging.info("[Automation] Login/register popup detected. Attempting to log in.")
                            break
                        time.sleep(0.5)
                    else:
                        logging.info("[Automation] No login/register popup detected after page load.")
                        modals = []
                    if modals:
                        # Click the 'Log In' button using correct selector
                        try:
                            from selenium.webdriver.support.ui import WebDriverWait
                            from selenium.webdriver.support import expected_conditions as EC
                            # Wait for the Log In button to be present and visible
                            login_btn = WebDriverWait(self.driver, 10).until(
                                EC.element_to_be_clickable((By.XPATH, "//*[@title='Log In' and @data-test='nav-link']"))
                            )
                            try:
                                login_btn.click()
                                logging.info("[Automation] Clicked 'Log In' button (by title/data-test).")
                            except Exception:
                                self.driver.execute_script("arguments[0].click();", login_btn)
                                logging.info("[Automation] Clicked 'Log In' button (JS click fallback).");
                            time.sleep(1)
                        except Exception as login_btn_err:
                            logging.warning(f"[Automation] Error clicking 'Log In' button: {login_btn_err}")
                        # Wait for login form and fill credentials
                        try:
                            email_input = WebDriverWait(self.driver, 10).until(
                                EC.visibility_of_element_located((By.XPATH, "//input[@type='email' or @name='email']"))
                            )
                            password_input = WebDriverWait(self.driver, 10).until(
                                EC.visibility_of_element_located((By.XPATH, "//input[@type='password' or @name='password']"))
                            )
                            email_input.clear(); email_input.send_keys("rvicks@gmail.com")
                            password_input.clear(); password_input.send_keys("7474")
                            logging.info("[Automation] Entered email and password.")
                            password_input.send_keys(Keys.RETURN)
                            logging.info("[Automation] Submitted login form (Enter key).")
                            time.sleep(2)
                            popup_handled = True
                        except Exception as cred_err:
                            logging.error(f"[Automation] Error filling login credentials: {cred_err}")
                    if popup_handled:
                        logging.info("[Automation] Login popup handled successfully.")
                except Exception as popup_main_err:
                    logging.error(f"[Automation] Error in login/register popup handler: {popup_main_err}")
                # Wait a bit to ensure all elements are loaded
                time.sleep(2)
                
                # --- Wait for ad popup to play, then close it ---
                import time
                logging.info("[Automation] Waiting 1 minute to allow ad popup to play...")
                time.sleep(60)
                try:
                    close_buttons = self.driver.find_elements(By.XPATH, "//button[@aria-label='Close' and contains(@class, 'jw-icon') and contains(@class, 'jw-nextup-close')]")
                    if close_buttons:
                        for btn in close_buttons:
                            try:
                                btn.click()
                                logging.info("[Automation] Closed ad popup using close button after 1 minute.")
                                time.sleep(0.5)
                            except Exception as close_err:
                                logging.warning(f"[Automation] Failed to click ad close button: {close_err}")
                    else:
                        logging.info("[Automation] No ad popup close button found after 1 minute.")
                except Exception as ad_popup_err:
                    logging.error(f"[Automation] Error while trying to close ad popup: {ad_popup_err}")
                
                # --- Handle Login/Register Popup if Present ---
                try:
                    from selenium.webdriver.common.by import By
                    from selenium.webdriver.common.keys import Keys
                    popup_handled = False
                    # Wait briefly for popup to appear
                    for _ in range(10):
                        modals = self.driver.find_elements(By.XPATH, "//div[contains(., 'Connect with your favorites')]")
                        if modals:
                            logging.info("[Automation] Login/register popup detected. Attempting to log in.")
                            break
                        time.sleep(0.5)
                    else:
                        logging.info("[Automation] No login/register popup detected after page load.")
                        modals = []
                    if modals:
                        # Click the 'Log In' button using correct selector
                        try:
                            from selenium.webdriver.support.ui import WebDriverWait
                            from selenium.webdriver.support import expected_conditions as EC
                            # Wait for the Log In button to be present and visible
                            login_btn = WebDriverWait(self.driver, 10).until(
                                EC.element_to_be_clickable((By.XPATH, "//*[@title='Log In' and @data-test='nav-link']"))
                            )
                            try:
                                login_btn.click()
                                logging.info("[Automation] Clicked 'Log In' button (by title/data-test).")
                            except Exception:
                                self.driver.execute_script("arguments[0].click();", login_btn)
                                logging.info("[Automation] Clicked 'Log In' button (JS click fallback).");
                            time.sleep(1)
                        except Exception as login_btn_err:
                            logging.warning(f"[Automation] Error clicking 'Log In' button: {login_btn_err}")
                        # Wait for login form and fill credentials
                        try:
                            email_input = WebDriverWait(self.driver, 10).until(
                                EC.visibility_of_element_located((By.XPATH, "//input[@type='email' or @name='email']"))
                            )
                            password_input = WebDriverWait(self.driver, 10).until(
                                EC.visibility_of_element_located((By.XPATH, "//input[@type='password' or @name='password']"))
                            )
                            email_input.clear(); email_input.send_keys("rvicks@gmail.com")
                            password_input.clear(); password_input.send_keys("7474")
                            logging.info("[Automation] Entered email and password.")
                            password_input.send_keys(Keys.RETURN)
                            logging.info("[Automation] Submitted login form (Enter key).")
                            time.sleep(2)
                            popup_handled = True
                        except Exception as cred_err:
                            logging.error(f"[Automation] Error filling login credentials: {cred_err}")
                    if popup_handled:
                        logging.info("[Automation] Login popup handled successfully.")
                except Exception as popup_main_err:
                    logging.error(f"[Automation] Error in login/register popup handler: {popup_main_err}")
                # Wait a bit to ensure all elements are loaded
                time.sleep(2)

                # Log all button elements and their attributes after page load
                import sys
                diag_log_path = "diagnostic_buttons.log"
                with open(diag_log_path, "a", encoding="utf-8") as diag_log:
                    diag_log.write("=== DIAGNOSTIC: Before button enumeration ===\n")
                    diag_log.write("=== BUTTON ENUMERATION BLOCK ENTERED ===\n")
                    diag_log.write("=== BUTTON ENUMERATION START ===\n")
                    buttons = self.driver.find_elements(By.TAG_NAME, "button")
                    if not buttons:
                        diag_log.write("No <button> elements found on the page!\n")
                    for idx, btn in enumerate(buttons):
                        try:
                            attrs = self.driver.execute_script(
                                'var items = {}; for (index = 0; index < arguments[0].attributes.length; ++index) {'
                                'items[arguments[0].attributes[index].name] = arguments[0].attributes[index].value }; return items;',
                                btn)
                            text = btn.text
                            msg = f"Button #{idx}: text='{text}', attributes={attrs}\n"
                            diag_log.write(msg)
                        except Exception as btn_err:
                            import traceback
                            diag_log.write(f"Could not read attributes for button #{idx}: {btn_err}\n{traceback.format_exc()}\n")
                    diag_log.write("=== BUTTON ENUMERATION END ===\n")
                    diag_log.write("=== DIAGNOSTIC: After button enumeration ===\n")
                logging.warning("=== STEP: Before enumeration ===")
                logging.warning("=== STEP: After enumeration, before play button click block ===")
                # Try clicking the play button with improved error handling, JS fallback, and visual highlight
                logging.warning("=== STEP: Entering play button click loop ===")
                play_clicked = False
                for attempt in range(5):
                    try:
                        logging.info(f"Attempt {attempt+1} to click play button...")
                        # Find all candidate play buttons and log their attributes
                        buttons = self.driver.find_elements(By.TAG_NAME, "button")
                        candidate_buttons = []
                        for idx, btn in enumerate(buttons):
                            attrs = {attr: btn.get_attribute(attr) for attr in ["data-test", "data-test-state", "aria-label", "class", "type", "role"]}
                            state = attrs.get("data-test-state", "")
                            aria = attrs.get("aria-label", "")
                            data_test = attrs.get("data-test", "")
                            # Log every play button candidate
                            if data_test == "play-button" and state and state.lower() in ["paused", "idle"] and aria == "Play Button":
                                logging.info(f"CANDIDATE PLAY BUTTON: idx={idx}, state={state}, aria-label={aria}, attrs={attrs}")
                                candidate_buttons.append((idx, btn, attrs))
                        if candidate_buttons:
                            # Pick the last candidate (most likely main player)
                            idx, btn, attrs = candidate_buttons[-1]
                            logging.info(f"SELECTED PLAY BUTTON: idx={idx}, attrs={attrs}")
                            # Scroll into view and highlight
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                            self.driver.execute_script("arguments[0].style.border='3px solid red'; arguments[0].style.backgroundColor='#ffcccc';", btn)
                            import time
                            time.sleep(1)
                            try:
                                btn.click()
                                logging.info(f"STEP: Clicked play button #{idx} using .click(), attrs={attrs}")
                                play_clicked = True
                                break
                            except Exception as click_err:
                                logging.warning(f"STEP: .click() failed for play button #{idx}: {click_err}. Trying JS click.")
                                try:
                                    self.driver.execute_script("arguments[0].click();", btn)
                                    logging.info(f"STEP: Clicked play button #{idx} using JS click, attrs={attrs}")
                                    play_clicked = True
                                    break
                                except Exception as js_err:
                                    logging.error(f"STEP: Both .click() and JS click failed for play button #{idx}: {js_err}")
                        else:
                            logging.warning("STEP: No candidate play button with state 'paused' or 'idle' and aria-label 'Play Button' found on this attempt.")
                        time.sleep(2)
                    except Exception as e:
                        logging.warning(f"STEP: Attempt {attempt+1} to click play button failed: {repr(e)}")
                        import traceback
                        logging.error(traceback.format_exc())
                        time.sleep(2)
                logging.warning("=== STEP: After play button click loop ===")
                if not play_clicked:
                    logging.error("STEP: Failed to click play button after 5 attempts. Keeping browser open for debugging.")
                    self.status_update.emit("Failed to click play button. Browser will remain open for debugging.")
                    import time
                    time.sleep(60)
                logging.warning("=== STEP: Before ad popup check ===")
                try:
                    if 'popup_selectors' in locals() or 'popup_selectors' in globals():
                        # your popup handling logic here
                        pass
                    else:
                        logging.warning("STEP: popup_selectors is not defined, skipping ad popup check.")
                except Exception as popup_err:
                    logging.error(f"STEP: Error during ad popup check: {popup_err}")
                logging.warning("=== STEP: After ad popup check ===")
                logging.warning("=== STEP: Before forced debug pause ===")
                logging.warning("=== STEP: After forced debug pause ===")
                logging.info("Stream automation potentially successful (play clicked, ads handled).")
                self.status_update.emit("Stream automation potentially successful.")

                # === KEEP-ALIVE LOOP ===
                logging.info("Entering keep-alive loop to prevent browser shutdown. Waiting for stop signal...")
                import time
                from selenium.webdriver.common.by import By
                from selenium.webdriver.common.keys import Keys
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                last_activity = time.time()
                last_log = time.time()
                keep_alive_interval = 60  # Check every 60 seconds
                simulate_activity_interval = 600  # Simulate user activity every 10 minutes
                log_interval = 300  # Log stream state every 5 minutes
                while self.keep_running:
                    now = time.time()
                    # 1. Periodically check play button state and re-click if needed
                    try:
                        # --- NEW: Check for login modal and handle login if present ---
                        try:
                            modals = self.driver.find_elements(By.XPATH, "//div[contains(., 'Connect with your favorites')]")
                            if modals:
                                logging.info("[Automation] Login/register popup detected in keep-alive loop. Attempting to log in.")
                                # Click the 'Log In' button using correct selector
                                try:
                                    login_btn = WebDriverWait(self.driver, 10).until(
                                        EC.element_to_be_clickable((By.XPATH, "//*[@title='Log In' and @data-test='nav-link']"))
                                    )
                                    try:
                                        login_btn.click()
                                        logging.info("[Automation] Clicked 'Log In' button (by title/data-test) in keep-alive loop.")
                                    except Exception:
                                        self.driver.execute_script("arguments[0].click();", login_btn)
                                        logging.info("[Automation] Clicked 'Log In' button (JS click fallback) in keep-alive loop.")
                                    time.sleep(1)
                                except Exception as login_btn_err:
                                    logging.warning(f"[Automation] Error clicking 'Log In' button in keep-alive loop: {login_btn_err}")
                                # Wait for login form and fill credentials
                                try:
                                    email_input = WebDriverWait(self.driver, 10).until(
                                        EC.visibility_of_element_located((By.XPATH, "//input[@type='email' or @name='email']"))
                                    )
                                    password_input = WebDriverWait(self.driver, 10).until(
                                        EC.visibility_of_element_located((By.XPATH, "//input[@type='password' or @name='password']"))
                                    )
                                    email_input.clear(); email_input.send_keys("rvicks@gmail.com")
                                    password_input.clear(); password_input.send_keys("7474")
                                    logging.info("[Automation] Entered email and password in keep-alive loop.")
                                    password_input.send_keys(Keys.RETURN)
                                    logging.info("[Automation] Submitted login form (Enter key) in keep-alive loop.")
                                    time.sleep(2)
                                except Exception as cred_err:
                                    logging.error(f"[Automation] Error filling login credentials in keep-alive loop: {cred_err}")
                        except Exception as modal_check_err:
                            logging.error(f"[Automation] Error checking for login modal in keep-alive loop: {modal_check_err}")
                        buttons = self.driver.find_elements(By.TAG_NAME, "button")
                        play_buttons = []
                        for idx, btn in enumerate(buttons):
                            attrs = {attr: btn.get_attribute(attr) for attr in ["data-test", "data-test-state", "aria-label", "class", "type", "role"]}
                            state = attrs.get("data-test-state", "")
                            aria = attrs.get("aria-label", "")
                            data_test = attrs.get("data-test", "")
                            if data_test == "play-button" and aria == "Play Button":
                                play_buttons.append((idx, btn, attrs))
                        if play_buttons:
                            idx, btn, attrs = play_buttons[-1]
                            state = attrs.get("data-test-state", "").lower()
                            if state in ["paused", "idle"]:
                                logging.info(f"[KeepAlive] Play button detected as paused/idle at idx={idx}, re-clicking to resume stream.")
                                try:
                                    btn.click()
                                    logging.info(f"[KeepAlive] Clicked play button #{idx} to resume stream.")
                                except Exception as click_err:
                                    logging.warning(f"[KeepAlive] .click() failed for play button #{idx}: {click_err}. Trying JS click.")
                                    try:
                                        self.driver.execute_script("arguments[0].click();", btn)
                                        logging.info(f"[KeepAlive] Clicked play button #{idx} using JS click.")
                                    except Exception as js_err:
                                        logging.error(f"[KeepAlive] Both .click() and JS click failed for play button #{idx}: {js_err}")
                        else:
                            logging.debug("[KeepAlive] No play button found during keep-alive check.")
                    except Exception as e:
                        logging.warning(f"[KeepAlive] Exception during play button check: {e}")
                    # 2. Simulate user activity every 10 minutes
                    if now - last_activity > simulate_activity_interval:
                        try:
                            logging.info("[KeepAlive] Simulating user activity (mouse move and click on body)...")
                            self.driver.execute_script("window.scrollBy(0,1); window.scrollBy(0,-1);")
                            body = self.driver.find_element(By.TAG_NAME, "body")
                            self.driver.execute_script("arguments[0].style.outline='2px solid #00ff00';", body)
                            time.sleep(0.2)
                            self.driver.execute_script("arguments[0].style.outline='';", body)
                            last_activity = now
                        except Exception as act_err:
                            logging.warning(f"[KeepAlive] Failed to simulate user activity: {act_err}")
                    # 3. Log stream state every 5 minutes
                    if now - last_log > log_interval:
                        try:
                            logging.info("[KeepAlive] Logging stream state and checking for popups...")
                            # Log play button state
                            if play_buttons:
                                idx, btn, attrs = play_buttons[-1]
                                state = attrs.get("data-test-state", "")
                                logging.info(f"[KeepAlive] Play button state: {state}, attrs: {attrs}")
                            else:
                                logging.info("[KeepAlive] No play button found for logging.")
                            # 4. Check for 'Are you still listening' or similar popups (stub)
                            # TODO: Implement specific popup selectors for iHeart
                            # Example: look for buttons or divs with text like 'Are you still listening' or 'Continue Listening'
                            # This is a stub for future implementation
                        except Exception as log_err:
                            logging.warning(f"[KeepAlive] Error during periodic logging: {log_err}")
                        last_log = now
                    time.sleep(keep_alive_interval)
            except Exception as e:
                logging.error(f"Error during automation page interaction block: {e}", exc_info=True)
                self.status_update.emit(f"Error during automation interaction: {e}")
                if self.driver:
                    try: self.driver.quit()
                    except: pass
                return

        except Exception as e:
            # Catch general errors during setup or navigation
            logging.critical(f"General Error in IHeartAutomation run method: {e}", exc_info=True)
            self.status_update.emit(f"General Error in IHeartAutomation run method: {e}")
            if self.driver:
                 try: self.driver.quit()
                 except: pass
        finally:
            # Browser is kept open due to detach=True if no critical error stopped execution
            if self.keep_running and self.driver and chrome_options.experimental_options.get("detach"):
                logging.info("Automation sequence complete. Browser left open due to detach=True.")
                self.status_update.emit("Automation sequence complete. Browser left open.")
            elif self.driver:
                logging.info("Automation sequence finished or stopped. Quitting WebDriver.")
                self.status_update.emit("Automation sequence finished/stopped. Quitting WebDriver.")
                try: self.driver.quit()
                except Exception as final_quit_err: logging.error(f"Error during final WebDriver quit: {final_quit_err}")

            if com_initialized:
                logging.info("Uninitializing COM for automation thread.")
                pythoncom.CoUninitialize()
            logging.info("--- IHeartAutomation Thread Finished ---")
            self.status_update.emit("--- IHeartAutomation Thread Finished ---")


class RecordingIndicator(QLabel):
    """A pulsing red indicator that shows when recording is active."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(40, 40)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setText("REC")

        font = self.font()
        font.setBold(True)
        font.setPointSize(10)
        self.setFont(font)

        self.is_active = False
        self.setInactiveStyle()

        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_animation = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.opacity_animation.setDuration(700)
        self.opacity_animation.setStartValue(1.0)
        self.opacity_animation.setEndValue(0.3)
        self.opacity_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self.opacity_animation.setLoopCount(-1)

        self.show()

    def setInactiveStyle(self):
        """Set the inactive style (fixed red, slightly transparent)"""
        self.setStyleSheet(f"background-color: rgba(100, 0, 0, 150); color: rgba(255, 255, 255, 180); border-radius: 20px; border: 1px solid rgba(255, 0, 0, 100);")
        if self.graphicsEffect():
            self.graphicsEffect().setOpacity(0.5)

    def setActiveStyle(self):
        """Set the active style (bright red, ready for pulsing)"""
        self.setStyleSheet(f"background-color: rgb(255, 0, 0); color: white; border-radius: 20px; border: 2px solid #ffcccc; font-weight: bold;")
        if self.graphicsEffect():
            self.graphicsEffect().setOpacity(1.0)

    def start_animation(self):
        if not self.is_active:
            self.is_active = True
            self.setActiveStyle()
            self.opacity_animation.start()
            logging.debug("RecordingIndicator animation started.")

    def stop_animation(self):
        if self.is_active:
             self.is_active = False
             self.opacity_animation.stop()
             self.setInactiveStyle()
             logging.debug("RecordingIndicator animation stopped.")


class AudioLevelMeter(QWidget):
    """Custom audio level meter with dynamic EQ-style visualization and enhanced effects."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 120)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(16)  # ~60 FPS

        self.level = 0
        self.target_level = 0
        self.peak_level = 0
        self.peak_decay = 0.05

        self.bars = 18
        self.bar_spacing = 3
        self.bar_levels = [0] * self.bars
        self.bar_targets = [0] * self.bars
        self.peak_levels = [0] * self.bars
        self.peak_hold_times = [0] * self.bars
        self.peak_hold_duration = 30

        # Bass to treble frequency bands (approximate)
        self.frequency_bands = [
            "20-60", "60-120", "120-250", "250-500", "500-800", "800-1.2k",
            "1.2k-1.8k", "1.8k-2.5k", "2.5k-3.5k", "3.5k-4.5k", "4.5k-6k", "6k-8k",
            "8k-10k", "10k-12k", "12k-14k", "14k-16k", "16k-18k", "18k-20k"
        ]
        self.is_active = False

        # Visually appealing color gradient: bass (blue/green) to treble (yellow/orange)
        self.gradient_colors = self._create_eq_gradient()

        # Animated glow effect parameters
        self.glow_phase = 0.0
        self.glow_speed = 0.03
        # Drop shadow effect
        self._init_drop_shadow()

    def _init_drop_shadow(self):
        effect = QGraphicsDropShadowEffect(self)
        effect.setBlurRadius(24)
        effect.setColor(QColor(0, 255, 180, 80))
        effect.setOffset(0, 5)
        self.setGraphicsEffect(effect)

    def animate(self):
        """Update animation frame."""
        self.level = self.target_level
        if self.level > self.peak_level:
            self.peak_level = self.level
        else:
            self.peak_level = max(0, self.peak_level - self.peak_decay)

        for i in range(self.bars):
            diff = self.bar_targets[i] - self.bar_levels[i]
            self.bar_levels[i] += diff * 1.2  # Increased damping for faster response
            self.bar_levels[i] = max(0, min(100, self.bar_levels[i]))

            if self.bar_levels[i] > self.peak_levels[i]:
                self.peak_levels[i] = self.bar_levels[i]
                self.peak_hold_times[i] = self.peak_hold_duration
            else:
                if self.peak_hold_times[i] > 0:
                    self.peak_hold_times[i] -= 1
                else:
                    self.peak_levels[i] = max(0, self.peak_levels[i] - self.peak_decay * 1.5)

        # Animate glow
        self.glow_phase += self.glow_speed
        if self.glow_phase > 2 * 3.14159:
            self.glow_phase -= 2 * 3.14159
        self.update()

    def paintEvent(self, event):
        """Draw the audio level meter with glow and drop shadow."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = self.width(); height = self.height()
        bar_total_width = width - (self.bars - 1) * self.bar_spacing
        bar_width = max(1, int(bar_total_width / self.bars)) if self.bars > 0 else width
        painter.fillRect(0, 0, width, height, QColor("#111112"))
        main_display_height = height

        # Removed animated glow (half circles) in the background
        for i in range(self.bars):
            x = int(i * (bar_width + self.bar_spacing))
            bar_level_percent = self.bar_levels[i]
            bar_height = int((bar_level_percent / 100) * main_display_height)
            y = main_display_height - bar_height

            if bar_height > 0:
                color = self.gradient_colors[i]
                gradient = QLinearGradient(x, main_display_height, x, y)
                gradient.setColorAt(0, color.darker(180))
                gradient.setColorAt(0.7, color)
                gradient.setColorAt(1, color.lighter(130))
                painter.fillRect(x, y, bar_width, bar_height, gradient)
                highlight = color.lighter(180)
                shadow = color.darker(180)
                painter.setPen(highlight)
                painter.drawLine(x, y, x + bar_width - 1, y)
                painter.drawLine(x, y, x, main_display_height - 1)
                painter.setPen(shadow)
                painter.drawLine(x + bar_width - 1, y + 1, x + bar_width - 1, main_display_height - 1)

            peak_level_percent = self.peak_levels[i]
            if peak_level_percent > 0.1:
                peak_y = main_display_height - int((peak_level_percent / 100) * main_display_height)
                peak_y = max(0, min(main_display_height - 2, peak_y))
                # Use a white peak for clarity
                peak_color = QColor("#FFFFFF")
                painter.fillRect(x, peak_y, bar_width, 2, peak_color)

        painter.setPen(QPen(QColor("#2a2a2a"), 1))
        painter.drawRect(0, 0, width-1, height-1)
        painter.end()

    def setValue(self, value):
        """Set the target audio level (0-100) for the meter and trigger repaint."""
        try:
            # Clamp value between 0 and 100
            value = max(0, min(100, value))
            self.target_level = value
            # Distribute value across bars for a smooth equalizer effect
            import random
            if value == 0:
                # No audio: all bars inactive
                for i in range(self.bars):
                    self.bar_targets[i] = 0
                self.is_active = False
            else:
                # Simulate equalizer: randomize bar heights around the value, more for mid/bass
                for i in range(self.bars):
                    # Bass bars (left): higher variance
                    if i < self.bars // 3:
                        self.bar_targets[i] = max(0, min(100, int(value * (0.7 + 0.6 * random.random()))))
                    # Mid bars: moderate variance
                    elif i < 2 * self.bars // 3:
                        self.bar_targets[i] = max(0, min(100, int(value * (0.6 + 0.4 * random.random()))))
                    # Treble bars (right): lower variance
                    else:
                        self.bar_targets[i] = max(0, min(100, int(value * (0.4 + 0.3 * random.random()))))
            self.is_active = True
            self.update()
        except Exception as e:
            logging.error(f"AudioLevelMeter.setValue error: {e}")

    def _create_eq_gradient(self):
        """
        Creates a visually appealing gradient for 18 bars: bass (blue/green) to treble (yellow/orange).
        """
        colors = []
        for i in range(self.bars):
            # Interpolate from blue/green (bass) to yellow/orange (treble)
            if i < self.bars // 3:
                # Bass: blue to green
                ratio = i / (self.bars // 3)
                r = int(30 + 40 * ratio)
                g = int(120 + 100 * ratio)
                b = int(200 - 80 * ratio)
            elif i < 2 * self.bars // 3:
                # Mid: green to yellow
                ratio = (i - self.bars // 3) / (self.bars // 3)
                r = int(70 + 180 * ratio)
                g = int(220 - 40 * ratio)
                b = int(120 - 60 * ratio)
            else:
                # Treble: yellow to orange
                ratio = (i - 2 * self.bars // 3) / (self.bars // 3)
                r = int(250)
                g = int(180 - 100 * ratio)
                b = int(60 - 40 * ratio)
            colors.append(QColor(r, g, max(0, b)))
        return colors


class IHeartRecorderGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("iHeart Radio Recorder")
        self.setWindowIcon(QIcon("icon.png")) 

        self.setup_tray_icon()
        self.auto_schedule_on_startup = False
        self.setGeometry(100, 100, 900, 700)
        self.setStyleSheet(STYLE_SHEET)
        self.automation = None
        self.stream_active = False
        self.audio_processor = None
        self.audio_processing_enabled = False 

        if HAS_AUDIO_PROCESSING:
            try:
                self.audio_processor = AudioProcessor()
                self.audio_processing_enabled = self.audio_processor.config.enabled
                logging.info("Audio processor initialized successfully in GUI.")
            except Exception as e:
                logging.error(f"Failed to initialize audio processor in GUI: {e}", exc_info=True)
                self.audio_processing_enabled = False
                self._show_warning(f"Could not initialize audio processing module:\n{e}\n\nProcessing features disabled.")
        else:
             self.audio_processing_enabled = False 

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(15, 15, 15, 15)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        recording_tab = QWidget()
        self.tabs.addTab(recording_tab, "Record")
        self.setup_recording_tab(recording_tab)
        manual_stream_tab = QWidget()
        self.tabs.addTab(manual_stream_tab, "Manual Stream")
        self.setup_manual_stream_tab(manual_stream_tab)
        self.audio_processing_tab = QWidget()
        self.tabs.addTab(self.audio_processing_tab, "Processing")
        self.setup_processing_tab(self.audio_processing_tab)
        diagnostics_tab = QWidget()
        self.tabs.addTab(diagnostics_tab, "Diagnostics")
        self.setup_diagnostics_tab(diagnostics_tab)
        settings_tab = QWidget()
        self.tabs.addTab(settings_tab, "Settings")
        self.setup_settings_tab(settings_tab)

        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self.status_label = QLabel("Ready")
        self.stream_status_label = QLabel("Stream: Inactive")
        self.recording_status_label = QLabel("Recording: Inactive")
        self.statusbar.addWidget(self.status_label, 1)
        self.statusbar.addPermanentWidget(self.stream_status_label)
        self.statusbar.addPermanentWidget(self.recording_status_label)

        self.manual_recording = False
        self.scheduled_recording = False
        self.is_paused = False
        self.recording_duration = None
        self.recording_start_time = None

        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.update_status)
        self.status_timer.start(1000)
        self.duration_timer = QTimer(self)
        self.duration_timer.timeout.connect(self.update_duration_display)
        self.duration_timer.start(1000)

        self.log_message("Application started")
        self.populate_device_list()
        self._load_audio_settings() 

        if HAS_DOTENV:
            try:
                env_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), '.env')
                if os.path.exists(env_path):
                    load_dotenv(dotenv_path=env_path)
                    self.log_message("Loaded environment variables from .env file.")
                    if not self.username_input.text():
                        self.username_input.setText(os.getenv("IHEART_USERNAME", ""))
                    if not self.password_input.text():
                        self.password_input.setText(os.getenv("IHEART_PASSWORD", ""))
                else:
                    self.log_message(".env file not found, using default/empty credentials.")
            except Exception as env_err:
                logging.error(f"Error loading .env file: {env_err}", exc_info=True)
                self.log_message(f"Error loading .env file: {env_err}")

        QTimer.singleShot(1500, self.auto_start_stream)

        # Move the main window to the same monitor as the browser
        try:
            from screeninfo import get_monitors
            monitors = get_monitors()
            monitor_index = 1  # Keep in sync with browser monitor
            monitor = monitors[monitor_index]
            x, y = monitor.x, monitor.y
            self.move(x, y)
            logging.info(f"App window moved to monitor {monitor_index} at ({x},{y})")
        except Exception as e:
            logging.warning(f"Could not move app window: {e}")

        # TEST: Confirm log area is working
        self.log_message("[TEST] Log area initialized and ready.")

        # Auto-fill dummy iHeart credentials on startup
        self.username_input.setText("xxxx@gmail.com")
        self.password_input.setText("dsfklhjjfdklgh")


    def auto_start_stream(self):
        """Automatically start the stream when the application launches."""
        self.log_message("Attempting to auto-start stream...")
        if not self.username_input.text() or not self.password_input.text():
             logging.warning("Auto-start stream skipped: Missing username or password.")
             self.log_message("Auto-start stream skipped: Missing username/password.")
             return
        self.toggle_stream()

        if self.auto_schedule_on_startup:
            self.log_message("Auto-scheduling enabled - will activate scheduled recording shortly...")
            QTimer.singleShot(15000, self.activate_scheduled_recording)
        else:
             QTimer.singleShot(5000, self.check_scheduled_recording_status)


    def activate_scheduled_recording(self):
        """Activate scheduled recording if stream is active and scheduler isn't already running."""
        try:
            is_scheduler_running = main.scheduler_instance and main.scheduler_instance.running
            if not is_scheduler_running and self.stream_active:
                self.log_message("Auto-activating scheduled recording...")
                self.toggle_scheduled_recording()
            elif is_scheduler_running:
                self.log_message("Scheduler is already active, skipping auto-activation.")
            elif not self.stream_active:
                self.log_message("Cannot auto-activate scheduled recording - stream not active.")
        except Exception as e:
            self.log_message(f"Error during auto-activation of scheduled recording: {str(e)}")
            logging.error(f"Error in activate_scheduled_recording: {str(e)}", exc_info=True)


    def log_message(self, message):
        """Appends a timestamped message to the log window and logs to file."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        if hasattr(self, 'log_output'):
            self.log_output.append(log_entry)
            scrollbar = self.log_output.verticalScrollBar()
            if scrollbar: scrollbar.setValue(scrollbar.maximum())
        else:
             print(f"GUI Log Target Missing: {log_entry}")
        logging.info(message)


    def update_duration_display(self):
        """Update the recording duration display label."""
        display_text = "Duration: --:--:--"
        if self.recording_start_time and (self.manual_recording or self.scheduled_recording) and not self.is_paused:
            try:
                 elapsed = datetime.now() - self.recording_start_time
                 total_seconds = int(elapsed.total_seconds())
                 hours, remainder = divmod(total_seconds, 3600)
                 minutes, seconds = divmod(remainder, 60)
                 display_text = f"Duration: {hours:02d}:{minutes:02d}:{seconds:02d}"
            except TypeError: 
                 pass
        if hasattr(self, 'duration_label'): self.duration_label.setText(display_text)


    def update_status(self):
        """Update GUI elements based on the backend state from the main module."""
        try:
            self.manual_recording = main.manual_recording_thread
            self.scheduled_recording = main.scheduled_recording_thread
            is_scheduler_running = main.scheduler_instance and main.scheduler_instance.running
            # Ensure self.manual_recording is treated as a boolean for UI state
            is_manual_recording_active = bool(self.manual_recording) # Convert thread object or None to boolean
            # Access pause_event from the active manual recording thread instance
            self.is_paused = self.manual_recording.pause_event.is_set() if is_manual_recording_active and hasattr(self.manual_recording, 'pause_event') and self.manual_recording.pause_event else False

            current_audio_level = 0
            if (is_manual_recording_active and not self.is_paused) or self.scheduled_recording:
                current_audio_level = self.get_current_audio_level()
            if hasattr(self, 'level_meter'): self.level_meter.setValue(current_audio_level)

            if hasattr(self, 'stream_status_label'): self.stream_status_label.setText(f"Stream: {'Active' if self.stream_active else 'Inactive'}")
            general_status_text = "Ready"; recording_status_text = "Recording: Inactive"
            is_any_recording = is_manual_recording_active or self.scheduled_recording
            if is_manual_recording_active:
                recording_status_text = "Recording: Manual Active"; general_status_text = "Manual Recording"
                if self.is_paused: general_status_text += " (Paused)"; recording_status_text += " (Paused)"
            elif self.scheduled_recording:
                recording_status_text = "Recording: Scheduled Active"; general_status_text = "Scheduled Recording Active"
            if hasattr(self, 'status_label'): self.status_label.setText(general_status_text)
            if hasattr(self, 'recording_status_label'): self.recording_status_label.setText(recording_status_text)

            if hasattr(self, 'recording_indicator'):
                if is_any_recording and not self.is_paused: self.recording_indicator.start_animation()
                else: self.recording_indicator.stop_animation()

            if hasattr(self, 'record_btn'):
                # The text is now static "Start Recording"
                self.record_btn.setEnabled(self.stream_active and not is_manual_recording_active and self.device_combo.count() > 0 and self.device_combo.currentData() is not None and isinstance(self.device_combo.currentData(), int))
            
            if hasattr(self, 'stop_record_btn'):
                self.stop_record_btn.setEnabled(is_manual_recording_active)
                
            if hasattr(self, 'pause_btn'):
                 self.pause_btn.setText("Resume" if self.is_paused else "Pause")
                 self.pause_btn.setEnabled(is_manual_recording_active)
            if hasattr(self, 'scheduled_record_btn'):
                self.scheduled_record_btn.setText("Disable Scheduler" if is_scheduler_running else "Enable Scheduler")
                self.scheduled_record_btn.setEnabled(self.stream_active)

            if hasattr(self, 'next_recording_label'):
                 display_sched_time = "Scheduler Disabled"
                 if is_scheduler_running and main.scheduler_instance:
                      try:
                           jobs = main.scheduler_instance.get_jobs()
                           start_job = next((job for job in jobs if job.id == 'start_scheduled_recording'), None)
                           if start_job and hasattr(start_job, 'next_run_time') and start_job.next_run_time:
                                display_sched_time = f"Next: {start_job.next_run_time.strftime('%Y-%m-%d %I:%M %p %Z')}"
                           elif start_job: display_sched_time = "Next: Soon"
                           else: display_sched_time = "Start Job Not Found"
                      except Exception as sched_err:
                           logging.error(f"Error getting next run time: {sched_err}")
                           display_sched_time = "Next: Error Querying"
                 self.next_recording_label.setText(display_sched_time)

            if hasattr(self, 'queue_status') and self.audio_processor and self.audio_processing_enabled:
                try:
                     queue_length = 0; active_workers = 0 
                     if hasattr(self.audio_processor, 'get_queue_size'): queue_length = self.audio_processor.get_queue_size()
                     if hasattr(self.audio_processor, 'get_active_workers'): active_workers = self.audio_processor.get_active_workers()
                     self.queue_status.setText(f"Processing Queue: {queue_length} files ({active_workers} active)")
                except Exception as proc_q_err:
                     logging.warning(f"Could not get processor queue status: {proc_q_err}")
                     self.queue_status.setText("Processing Queue: Unknown")

        except Exception as status_update_err:
            logging.error(f"Error during GUI status update: {status_update_err}", exc_info=True)


    def get_current_audio_level(self):
        """Get the current audio level from the active recorder instance in main.py."""
        level = 0
        try:
            if hasattr(main, 'current_recorder_instance') and main.current_recorder_instance:
                recorder_instance = main.current_recorder_instance
                if hasattr(recorder_instance, 'frames') and recorder_instance.frames:
                    try:
                         if len(recorder_instance.frames) > 0:
                              recent_frame = recorder_instance.frames[-1]
                              if recent_frame is not None and hasattr(recent_frame, 'shape') and recent_frame.size > 0:
                                   rms = np.sqrt(np.mean(np.square(recent_frame.astype(np.float32))))
                                   scaling_factor = 500 
                                   level = max(0, min(100, int(rms * scaling_factor)))
                         else: logging.debug("Recorder frames list is empty.")
                    except IndexError: logging.warning("IndexError accessing recorder frames (likely race condition).")
                    except Exception as frame_calc_err: logging.error(f"Error calculating level from frame: {frame_calc_err}", exc_info=True)
                else: logging.debug("No frames available in current recorder instance.")
            else: logging.debug("No current_recorder_instance found in main module.")

            if level == 0 and ((self.manual_recording and not self.is_paused) or self.scheduled_recording):
                import random
                level = random.randint(5, 40)
                logging.debug(f"Simulating audio level: {level}")

        except AttributeError as attr_err: logging.warning(f"AttributeError getting audio level: {attr_err}")
        except Exception as e:
            logging.error(f"Unexpected error getting audio level: {e}", exc_info=True)
            if level == 0 and ((self.manual_recording and not self.is_paused) or self.scheduled_recording):
                import random; level = random.randint(5, 40); logging.debug(f"Simulating audio level after error: {level}")

        return int(level)


    def toggle_stream(self):
        """Starts or stops the browser automation stream."""
        if not self.stream_active:
            username = self.username_input.text().strip()
            password = self.password_input.text()
            # Auto-fill with dummy values if left blank
            if not username:
                username = "xxxx@gmail.com"
                self.username_input.setText(username)
            if not password:
                password = "dsfklhjjfdklgh"
                self.password_input.setText(password)
            if not username or not password:
                self._show_warning("Please enter both iHeart username and password.")
                return
            try:
                if self.automation and self.automation.isRunning():
                    logging.info("Stopping previous automation thread...")
                    self.automation.stop(); self.automation.wait(5000)
                    if self.automation.isRunning(): logging.warning("Previous automation thread did not stop gracefully.")
                    self.automation = None
                self.automation = IHeartAutomation(username, password)
                self.automation.status_update.connect(self.log_message)
                self.automation.start()
                self.stream_btn.setText("Stop Stream"); self.stream_active = True
                self.log_message("Starting stream automation...")
                self.update_status()
            except Exception as e:
                logging.error(f"Failed to start stream automation thread: {e}", exc_info=True)
                self.stream_active = False; self.stream_btn.setText("Start Stream")
                self.update_status(); self._show_error(f"Failed to start stream automation: {str(e)}")
        else: 
            try:
                if self.automation and self.automation.isRunning():
                    self.log_message("Stopping stream automation..."); self.automation.stop()
                else: self.log_message("Stream automation already stopped or not running.")
                self.automation = None; self.stream_active = False
                self.stream_btn.setText("Start Stream"); self.log_message("Stream stopped.")
                self.update_status()
            except Exception as e:
                logging.error(f"Error stopping stream automation: {e}", exc_info=True)
                self.stream_active = False; self.stream_btn.setText("Start Stream")
                self.update_status(); self._show_error(f"Failed to stop stream cleanly: {str(e)}")


    def toggle_pause(self):
        """Toggle pause/resume of the current manual recording via main module."""
        if not self.manual_recording:
            logging.warning("Pause toggle requested but no manual recording active.")
            return
        try:
            if not self.is_paused: 
                if main.pause_manual_recording(): self.log_message("Manual recording paused.")
                else: logging.warning("main.pause_manual_recording() returned False."); self._show_warning("Could not pause recording.")
            else: 
                 if main.resume_manual_recording(): self.log_message("Manual recording resumed.")
                 else: logging.warning("main.resume_manual_recording() returned False."); self._show_warning("Could not resume recording.")
        except Exception as e:
            logging.error(f"Error toggling pause state: {str(e)}", exc_info=True)
            self._show_error(f"Failed to toggle pause/resume: {str(e)}")
        finally: self.update_status()


    def toggle_manual_recording(self):
        """Starts a manual recording using functions from the main module."""
        if not self.stream_active:
            self._show_warning("Please start the stream before starting a manual recording.")
            logging.warning("Manual recording start attempted but stream is not active.")
            return

        if self.manual_recording:
            logging.warning("Start recording requested but manual recording is already active.")
            self._show_warning("Manual recording is already active.")
            return

        try:
            duration_text = self.duration_combo.currentText()
            selected_duration_sec = None
            if duration_text != "No limit":
                try:
                    hours = int(duration_text.split()[0])
                    selected_duration_sec = hours * 3600
                except (ValueError, IndexError) as parse_err:
                    logging.error(f"Error parsing duration '{duration_text}': {parse_err}")
                    self._show_warning(f"Could not parse duration '{duration_text}'. Recording indefinitely.")
                    selected_duration_sec = None
            else:
                selected_duration_sec = None

            if not hasattr(self, 'device_combo'):
                logging.error("GUI Error: device_combo object not found!")
                self._show_error("Device selection combo box is missing.")
                return
            selected_device_index = self.device_combo.currentData()
            if selected_device_index is None or not isinstance(selected_device_index, int):
                logging.error(f"GUI Error: No valid device selected (Data: {selected_device_index}).")
                self._show_warning("Please select a valid audio input device.")
                return

            self.log_message(f"Requesting manual recording start (Device Index: {selected_device_index}, Duration: {selected_duration_sec}s)...")
            logging.info(f"Calling main.start_manual_recording(device_index={selected_device_index}, duration={selected_duration_sec})")
            # Call the start_manual_recording function from main.py
            result = main.start_manual_recording(device_index=selected_device_index, duration=selected_duration_sec)
            if result:
                self.log_message(f"Manual recording started successfully (Device: {self.device_combo.currentText()}).")
                self.recording_start_time = datetime.now()
                logging.info("Manual recording started successfully from GUI.")
            else:
                self._show_warning("Could not start manual recording. Check logs for details.")
                logging.warning("GUI: main.start_manual_recording returned False or raised exception.")
        except Exception as e:
            logging.error(f"GUI: Failed to initiate manual recording process: {e}", exc_info=True)
            self._show_error(f"Failed to start recording: {str(e)}")
        finally:
            self.update_status()


    def toggle_scheduled_recording(self):
        """Enables or disables the recording scheduler via functions in main.py."""
        logging.info("GUI: toggle_scheduled_recording called.")
        if not self.stream_active:
            logging.warning("GUI: Cannot toggle scheduler, stream not active.")
            self._show_warning("Please start the stream before enabling the scheduler.")
            return

        is_scheduler_running = main.scheduler_instance and main.scheduler_instance.running

        if not is_scheduler_running: 
            try:
                if not hasattr(self, 'device_combo'):
                     logging.error("GUI Error: device_combo not found!")
                     self._show_error("Device combo box missing.")
                     return
                selected_device_index = self.device_combo.currentData()
                if selected_device_index is None or not isinstance(selected_device_index, int):
                     logging.error(f"GUI Error: No valid device selected for scheduler.")
                     self._show_warning("Please select valid audio device for scheduler.")
                     return

                self.log_message(f"Requesting scheduler start (Device Index: {selected_device_index})...")
                if main.start_scheduler(device_index=selected_device_index):
                    self.log_message(f"Scheduler enabled successfully (Device: {self.device_combo.currentText()}).")
                else:
                    self._show_error("Failed to enable scheduler. Check logs.")
                    logging.warning("GUI: main.start_scheduler returned False.")
            except Exception as e:
                logging.error(f"GUI: Failed to enable scheduler: {e}", exc_info=True)
                self._show_error(f"Failed to enable scheduler: {str(e)}")
            finally:
                 self.update_status() 

        else: 
            try:
                self.log_message("Requesting scheduler stop...")
                if main.stop_scheduler():
                    self.log_message("Scheduler disabled successfully.")
                else:
                    self._show_error("Failed to disable scheduler cleanly. Check logs.")
                    logging.warning("GUI: main.stop_scheduler returned False.")
            except Exception as e: logging.error(f"GUI: Failed to disable scheduler: {e}", exc_info=True); self._show_error(f"Failed to disable scheduler: {str(e)}")
            finally:
                 self.update_status() 


    def check_scheduled_recording_status(self):
        """Periodically check the backend status of scheduled recording."""
        log_interval = timedelta(minutes=5)
        current_time = datetime.now()
        do_log = not hasattr(self, 'last_sched_check_log_time') or (current_time - getattr(self, 'last_sched_check_log_time', datetime.min)) >= log_interval
        if do_log: logging.info("GUI: check_scheduled_recording_status running..."); self.last_sched_check_log_time = current_time
        try:
            is_backend_active = main.scheduled_recording_active
            is_gui_aware = self.scheduled_recording
            if is_backend_active != is_gui_aware:
                logging.warning(f"GUI state mismatch! Backend scheduled={is_backend_active}, GUI thought={is_gui_aware}. Triggering update.")
                self.update_status()
        except Exception as e:
            if do_log: logging.error(f"GUI: Error checking scheduled recording status: {e}", exc_info=True)


    def populate_device_list(self):
        """Populates the audio device selection combo box."""
        logging.info("Populating audio device list...")
        if not hasattr(self, 'device_combo'): logging.error("Cannot populate device list: device_combo not found."); return
        try:
            self.device_combo.clear()
            devices = main.AudioRecorder.get_audio_devices()
            if not devices:
                 self.log_message("No input audio devices found."); self.device_combo.addItem("No Devices Found", None); self.device_combo.setEnabled(False); return

            default_input_idx = -1
            try: default_input_idx, _ = sd.default.device
            except ValueError: logging.warning("Could not determine default sounddevice input device.")

            found_default = False
            stereo_mix_index = -1
            
            for device in devices:
                index = device.get('index'); name = device.get('name', f"Unknown {index}")
                display_name = f"{index}: {name}"
                
                # Check for Stereo Mix to prioritize it
                if "stereo mix" in name.lower() and "realtek" in name.lower():
                    stereo_mix_index = index
                    display_name += " (Recommended)"
                
                if index == default_input_idx: display_name += " (System Default)"; found_default = True
                self.device_combo.addItem(display_name, index)

            # Priority 1: Stereo Mix
            if stereo_mix_index != -1:
                 stereo_mix_combo_index = self.device_combo.findData(stereo_mix_index)
                 if stereo_mix_combo_index != -1: 
                     self.device_combo.setCurrentIndex(stereo_mix_combo_index)
                     logging.info(f"Auto-selected recommended device: Stereo Mix (Index {stereo_mix_index})")
            # Priority 2: System Default
            elif found_default:
                 default_combo_index = self.device_combo.findData(default_input_idx)
                 if default_combo_index != -1: self.device_combo.setCurrentIndex(default_combo_index)
                 else: logging.warning("Found default index but couldn't find it in ComboBox data.")
            # Priority 3: First available
            elif devices: self.device_combo.setCurrentIndex(0) 

            self.device_combo.setEnabled(True); self.log_message(f"Found {len(devices)} audio input devices.")
            logging.info(f"Populated device list with {len(devices)} devices.")
        except Exception as e:
            logging.error(f"Error populating device list: {e}", exc_info=True); self._show_error(f"Failed to list audio devices: {e}")
            self.device_combo.clear(); self.device_combo.addItem("Error Loading Devices", None); self.device_combo.setEnabled(False)


    def run_diagnostics(self):
        """Runs audio diagnostics using the function in main.py."""
        try:
            self.log_message("Running audio diagnostic tests...")
            if main.run_diagnostic_tests():
                self.log_message("Diagnostic tests completed successfully."); self._show_info("Audio diagnostic tests passed successfully!")
            else:
                self.log_message("Diagnostic tests failed. Check log file (recording.log) for details."); self._show_warning("Audio diagnostic tests failed. Check recording.log for details.")
        except Exception as e: logging.error(f"Error running diagnostic tests from GUI: {e}", exc_info=True); self._show_error(f"Diagnostic test error: {str(e)}")


    def setup_tray_icon(self):
        """Set up the system tray icon and menu."""
        try:
            self.tray_icon = QSystemTrayIcon(self)
            icon_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), "icon.png") 
            icon = QIcon.fromTheme("audio-input-microphone", QIcon(icon_path)) 
            if icon.isNull(): logging.warning("Could not find system theme icon or local icon.png for tray.")
            self.tray_icon.setIcon(icon)

            tray_menu = QMenu()
            show_action = QAction("Show Recorder", self); show_action.triggered.connect(self.showNormal); tray_menu.addAction(show_action)
            tray_menu.addSeparator()
            exit_action = QAction("Exit", self); exit_action.triggered.connect(self.close_application); tray_menu.addAction(exit_action)
            self.tray_icon.setContextMenu(tray_menu)

            if not self.tray_icon.icon().isNull(): self.tray_icon.show(); self.tray_icon.setToolTip("iHeart Radio Recorder")
            else: logging.error("System tray icon could not be created/shown.")
        except Exception as e: logging.error(f"Failed to set up system tray icon: {e}", exc_info=True)


    def close_application(self):
         logging.info("Close application requested.")
         self.perform_cleanup_and_exit()


    def closeEvent(self, event):
        logging.info("Close event triggered (e.g., window X button). Attempting cleanup...") 
        self.perform_cleanup_and_exit()
        event.accept() 


    def perform_cleanup_and_exit(self):
        logging.info("Cleanup Step 0: Starting perform_cleanup_and_exit")
        if self.automation and self.automation.isRunning():
            logging.info("Cleanup Step 1: Automation thread running. Requesting stop...")
            self.automation.stop()
            logging.info("Cleanup Step 1b: Waiting for automation thread (max 5s)...")
            wait_success = self.automation.wait(5000)
            logging.info(f"Cleanup Step 1c: Automation thread wait completed (Successful: {wait_success}).")
            if self.automation.isRunning(): logging.warning("Cleanup Step 1d: Automation thread did not stop gracefully.")
        else: logging.info("Cleanup Step 1e: Automation thread not active or already stopped.")

        if main.manual_recording_thread:
            logging.info("Cleanup Step 2: Manual recording thread is active. Attempting to stop.")
            try:
                logging.info("Cleanup Step 2a: Stopping active manual recording...")
                main.stop_manual_recording()
                logging.info("Cleanup Step 2b: Returned from main.stop_manual_recording().")
            except Exception as e:
                logging.error(f"Error stopping manual recording: {e}", exc_info=True)
                self._show_error(f"Failed to stop manual recording: {str(e)}")
        else:
            logging.info("Cleanup Step 2c: Manual recording not active.")

        scheduler_was_running = main.scheduler_instance and main.scheduler_instance.running
        # Use thread and scheduler_instance to determine if scheduled recording is active
        is_scheduled_active = bool(getattr(main, 'scheduled_recording_thread', None))
        logging.info(f"Cleanup Step 2d: Checking scheduler... Active: {is_scheduled_active}, Instance Running: {scheduler_was_running}")
        if is_scheduled_active or scheduler_was_running:
            logging.info("Cleanup Step 2e: Stopping scheduler..."); main.stop_scheduler()
            logging.info("Cleanup Step 2f: Returned from main.stop_scheduler().")
        else: logging.info("Cleanup Step 2g: Scheduled recording/scheduler not active.")

        if self.audio_processor and HAS_AUDIO_PROCESSING: 
             logging.info("Cleanup Step 3: Stopping audio processor worker...")
             self.audio_processor.shutdown_worker(wait=True, timeout=5)
             logging.info("Cleanup Step 3b: Returned from audio_processor.shutdown_worker().")
        else: logging.info("Cleanup Step 3c: Audio processor not available or disabled.")

        if hasattr(self, 'tray_icon') and self.tray_icon.isVisible():
             logging.info("Cleanup Step 4: Hiding tray icon..."); self.tray_icon.hide()
             logging.info("Cleanup Step 4b: Tray icon hidden.")
        else: logging.info("Cleanup Step 4c: Tray icon not found or not visible.")

        logging.info("Cleanup Step 5: Requesting QApplication quit...")
        app_instance = QApplication.instance()
        if app_instance: app_instance.quit()
        logging.info("Cleanup Step 6: QApplication.quit() called. Exiting function.")


    def setup_recording_tab(self, tab):
        tab_layout = QVBoxLayout(tab); tab_layout.setSpacing(10)
        top_controls_layout = QHBoxLayout()
        self.stream_btn = QPushButton("Start Stream"); self.stream_btn.setToolTip("Start/Stop iHeart website automation."); self.stream_btn.clicked.connect(self.toggle_stream)
        top_controls_layout.addWidget(self.stream_btn)
        top_controls_layout.addStretch(1)
        login_group = QGroupBox("iHeart Credentials"); login_layout = QFormLayout(login_group)
        self.username_input = QLineEdit(); self.username_input.setPlaceholderText("iHeart Email")
        self.password_input = QLineEdit(); self.password_input.setPlaceholderText("Password"); self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_btn = QPushButton("Login")
        login_layout.addRow("Username:", self.username_input)
        login_layout.addRow("Password:", self.password_input)
        login_layout.addRow(self.login_btn)
        top_controls_layout.addWidget(login_group)
        tab_layout.addLayout(top_controls_layout)

        # Recording controls layout
        recording_controls_main_layout = QHBoxLayout() # Main horizontal layout for recording section
        recording_controls_main_layout.setSpacing(10)

        # Vertical layout for the recording buttons
        recording_buttons_layout = QVBoxLayout()
        recording_buttons_layout.setSpacing(5)

        self.recording_indicator = RecordingIndicator(); recording_controls_main_layout.addWidget(self.recording_indicator)

        device_layout = QHBoxLayout()
        device_layout.addWidget(QLabel("Input Device:"))
        self.device_combo = QComboBox()
        self.device_combo.setToolTip("Select audio input device.")
        device_layout.addWidget(self.device_combo, 1)
        recording_controls_main_layout.addLayout(device_layout) # Add device layout to main recording layout

        # Buttons
        self.record_btn = QPushButton("Start Recording"); self.record_btn.setObjectName("recordButton"); self.record_btn.setToolTip("Start manual recording."); self.record_btn.clicked.connect(self.toggle_manual_recording); self.record_btn.setEnabled(False)
        recording_buttons_layout.addWidget(self.record_btn)

        # Connect stop button directly to main.stop_manual_recording
        self.stop_record_btn = QPushButton("Stop Recording"); self.stop_record_btn.setObjectName("stopRecordButton"); self.stop_record_btn.setToolTip("Stop manual recording."); self.stop_record_btn.clicked.connect(main.stop_manual_recording); self.stop_record_btn.setEnabled(False)
        recording_buttons_layout.addWidget(self.stop_record_btn)

        self.pause_btn = QPushButton("Pause"); self.pause_btn.setObjectName("pauseButton"); self.pause_btn.setToolTip("Pause/resume manual recording."); self.pause_btn.clicked.connect(self.toggle_pause); self.pause_btn.setEnabled(False)
        recording_buttons_layout.addWidget(self.pause_btn)

        # Add Exit button
        self.exit_btn = QPushButton("Exit"); self.exit_btn.setObjectName("exitButton"); self.exit_btn.setToolTip("Exit the application."); self.exit_btn.clicked.connect(self.close_application)
        recording_buttons_layout.addWidget(self.exit_btn)

        recording_controls_main_layout.addLayout(recording_buttons_layout) # Add the vertical button layout

        recording_controls_main_layout.addWidget(QLabel("Duration:"))
        self.duration_combo = QComboBox(); self.duration_combo.addItems(["No limit", "1 hour", "2 hours", "3 hours", "4 hours"]); self.duration_combo.setToolTip("Set time limit for manual recordings.")
        recording_controls_main_layout.addWidget(self.duration_combo)

        self.scheduled_record_btn = QPushButton("Enable Scheduler"); self.scheduled_record_btn.setObjectName("scheduleButton"); self.scheduled_record_btn.setToolTip("Enable/disable automatic daily recording (11:06 PM - 3:00 AM AZ Time).")
        self.scheduled_record_btn.clicked.connect(self.toggle_scheduled_recording); self.scheduled_record_btn.setEnabled(False)
        recording_controls_main_layout.addWidget(self.scheduled_record_btn)

        tab_layout.addLayout(recording_controls_main_layout) # Add the main horizontal recording layout to the tab

        status_labels_layout = QHBoxLayout()
        self.duration_label = QLabel("Duration: --:--:--"); self.duration_label.setAlignment(Qt.AlignmentFlag.AlignCenter); status_labels_layout.addWidget(self.duration_label, 1)
        self.next_recording_label = QLabel("Scheduler Disabled"); self.next_recording_label.setAlignment(Qt.AlignmentFlag.AlignCenter); status_labels_layout.addWidget(self.next_recording_label, 1)
        tab_layout.addLayout(status_labels_layout)

        level_meter_group = QGroupBox("Audio Level"); level_layout = QHBoxLayout(level_meter_group)
        self.level_meter = AudioLevelMeter(); level_layout.addWidget(self.level_meter)
        tab_layout.addWidget(level_meter_group)

        log_group = QGroupBox("Application Log"); log_layout = QVBoxLayout(log_group)
        self.log_output = QTextEdit(); self.log_output.setReadOnly(True); self.log_output.setMaximumHeight(150); self.log_output.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn); self.log_output.document().setMaximumBlockCount(500)
        log_layout.addWidget(self.log_output)
        tab_layout.addWidget(log_group)
        tab_layout.addStretch(1)


    def setup_manual_stream_tab(self, tab):
        layout = QVBoxLayout(tab)
        self.stream_url_input = QLineEdit()
        self.stream_url_input.setPlaceholderText("Enter YouTube, X, or direct stream URL...")
        layout.addWidget(self.stream_url_input)
        self.stream_type_combo = QComboBox()
        self.stream_type_combo.addItems(["Auto Detect", "YouTube", "X (Twitter)", "Direct Audio"])
        layout.addWidget(self.stream_type_combo)
        self.start_stream_btn = QPushButton("Start Recording Stream")
        layout.addWidget(self.start_stream_btn)
        self.manual_stream_status = QLabel("")
        layout.addWidget(self.manual_stream_status)
        self.start_stream_btn.clicked.connect(self.handle_manual_stream_record)

    def handle_manual_stream_record(self):
        url = self.stream_url_input.text().strip()
        stream_type = self.stream_type_combo.currentText()
        if not url:
            self.manual_stream_status.setText("Please enter a stream URL.")
            return
        self.manual_stream_status.setText(f"Preparing to record: {url} as {stream_type}")
        self.start_stream_btn.setEnabled(False)
        self.manual_stream_status.repaint()
        QApplication.processEvents()
        # Use yt-dlp to download audio only
        try:
            output_path = os.path.join(os.getcwd(), "manual_stream_recording.%(ext)s")
            cmd = [
                "yt-dlp",
                "--extract-audio",
                "--audio-format", "mp3",
                "-o", output_path,
                url
            ]
            self.manual_stream_status.setText("Recording... (this may take some time)")
            QApplication.processEvents()
            completed = subprocess.run(cmd, capture_output=True, text=True)
            if completed.returncode == 0:
                self.manual_stream_status.setText(f"Recording complete! Saved to: {output_path.replace('%(ext)s','mp3')}")
            else:
                self.manual_stream_status.setText(f"Recording failed: {completed.stderr}")
        except Exception as e:
            self.manual_stream_status.setText(f"Error: {e}")
        finally:
            self.start_stream_btn.setEnabled(True)


    def setup_processing_tab(self, tab):
        tab_layout = QVBoxLayout(tab); tab_layout.setSpacing(15); tab_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        enable_group = QGroupBox("Processing Status"); enable_layout = QHBoxLayout(enable_group)
        self.processing_enabled_checkbox = QCheckBox("Enable Post-Recording Audio Processing"); self.processing_enabled_checkbox.setToolTip("Process recordings after saving (requires extra CPU).")
        self.processing_enabled_checkbox.setChecked(self.audio_processing_enabled)
        self.processing_enabled_checkbox.stateChanged.connect(self._on_processing_enable_toggled)
        enable_layout.addWidget(self.processing_enabled_checkbox); enable_layout.addStretch(1); tab_layout.addWidget(enable_group)

        self.processing_settings_widget = QWidget(); settings_layout = QVBoxLayout(self.processing_settings_widget); settings_layout.setContentsMargins(0,0,0,0); settings_layout.setSpacing(10)
        noise_group = QGroupBox("Noise Reduction"); noise_layout = QVBoxLayout(noise_group)
        self.nr_enabled_checkbox = QCheckBox("Enable Noise Reduction"); self.nr_enabled_checkbox.setToolTip("Attempt to remove background noise.")
        noise_layout.addWidget(self.nr_enabled_checkbox)
        nr_strength_layout = QHBoxLayout(); nr_strength_layout.addWidget(QLabel("Strength:"))
        self.nr_strength_slider = QSlider(Qt.Orientation.Horizontal); self.nr_strength_slider.setRange(0, 100); self.nr_strength_slider.setToolTip("Aggressiveness of noise reduction."); self.nr_strength_slider.valueChanged.connect(self._update_nr_strength_display)
        nr_strength_layout.addWidget(self.nr_strength_slider, 1)
        self.nr_strength_value_label = QLabel("0.00"); self.nr_strength_value_label.setMinimumWidth(35)
        nr_strength_layout.addWidget(self.nr_strength_value_label); noise_layout.addLayout(nr_strength_layout)
        settings_layout.addWidget(noise_group)

        output_group = QGroupBox("Output Options"); output_layout = QFormLayout(output_group)
        self.preserve_original_checkbox = QCheckBox("Preserve Original Recordings"); self.preserve_original_checkbox.setToolTip("Keep original WAV alongside processed version.")
        self.output_suffix_edit = QLineEdit(); self.output_suffix_edit.setPlaceholderText("e.g., _processed"); self.output_suffix_edit.setToolTip("Text added to processed filenames.")
        output_layout.addRow(self.preserve_original_checkbox); output_layout.addRow("Processed File Suffix:", self.output_suffix_edit)
        settings_layout.addWidget(output_group)
        tab_layout.addWidget(self.processing_settings_widget)

        buttons_layout = QHBoxLayout(); self.save_audio_settings_btn = QPushButton("Save Processing Settings"); self.save_audio_settings_btn.setToolTip("Save audio processing settings."); self.save_audio_settings_btn.clicked.connect(self._save_audio_settings)
        buttons_layout.addWidget(self.save_audio_settings_btn); buttons_layout.addStretch(1); tab_layout.addLayout(buttons_layout)
        self.queue_status = QLabel("Processing Queue: Unknown"); self.queue_status.setAlignment(Qt.AlignmentFlag.AlignCenter); tab_layout.addWidget(self.queue_status)
        self.processing_settings_widget.setEnabled(self.audio_processing_enabled)
        if not HAS_AUDIO_PROCESSING:
             self.audio_processing_tab.setEnabled(False)
             self.processing_enabled_checkbox.setEnabled(False)
             self.processing_enabled_checkbox.setChecked(False)
             self.processing_settings_widget.setEnabled(False)
             self.log_message("Audio processing module not found. Processing tab disabled.")


    def setup_diagnostics_tab(self, tab):
        tab_layout = QVBoxLayout(tab); tab_layout.setSpacing(15); tab_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        devices_group = QGroupBox("Audio Input Devices"); devices_layout = QVBoxLayout(devices_group)
        refresh_button = QPushButton("Refresh Device List"); refresh_button.setToolTip("Rescan for available audio input devices."); refresh_button.clicked.connect(self.populate_device_list)
        devices_layout.addWidget(refresh_button, 0, Qt.AlignmentFlag.AlignRight)
        tab_layout.addWidget(devices_group)

        diag_group = QGroupBox("Diagnostic Tests"); diag_layout = QVBoxLayout(diag_group)
        self.run_diag_button = QPushButton("Run Audio Diagnostics"); self.run_diag_button.setObjectName("diagnosticButton"); self.run_diag_button.setToolTip("Perform basic tests on audio system."); self.run_diag_button.clicked.connect(self.run_diagnostics)
        diag_layout.addWidget(self.run_diag_button)
        tab_layout.addWidget(diag_group)
        tab_layout.addStretch(1)


    def setup_settings_tab(self, tab):
        layout = QVBoxLayout(tab)
        
        # Browser settings group
        browser_group = QGroupBox("Browser Settings")
        browser_layout = QVBoxLayout(browser_group)
        self.headless_checkbox = QCheckBox("Run browser in headless/minimized mode (no window)")
        self.headless_checkbox.setChecked(True)
        browser_layout.addWidget(self.headless_checkbox)
        self.mute_checkbox = QCheckBox("Mute browser audio during recording")
        self.mute_checkbox.setChecked(True)
        browser_layout.addWidget(self.mute_checkbox)
        self.show_credentials_checkbox = QCheckBox("Show credentials section on main tab")
        self.show_credentials_checkbox.setChecked(True)
        browser_layout.addWidget(self.show_credentials_checkbox)
        layout.addWidget(browser_group)
        self.headless_checkbox.stateChanged.connect(lambda _: self.set_headless(self.headless_checkbox.isChecked()))
        self.mute_checkbox.stateChanged.connect(lambda _: self.set_mute(self.mute_checkbox.isChecked()))
        self.show_credentials_checkbox.stateChanged.connect(lambda _: self.set_show_credentials(self.show_credentials_checkbox.isChecked()))
        
        # Compression settings group
        compression_group = QGroupBox("File Compression")
        compression_layout = QVBoxLayout(compression_group)
        
        self.compression_enabled_checkbox = QCheckBox("Enable MP3 compression after recording")
        self.compression_enabled_checkbox.setChecked(ENABLE_COMPRESSION)
        self.compression_enabled_checkbox.setToolTip("Automatically compress WAV files to MP3 to save disk space (~90% reduction)")
        self.compression_enabled_checkbox.stateChanged.connect(self._on_compression_enabled_changed)
        compression_layout.addWidget(self.compression_enabled_checkbox)
        
        bitrate_layout = QHBoxLayout()
        bitrate_layout.addWidget(QLabel("MP3 Bitrate:"))
        self.mp3_bitrate_combo = QComboBox()
        self.mp3_bitrate_combo.addItems(["128k", "192k", "256k", "320k"])
        # Set current bitrate
        current_bitrate = MP3_BITRATE if MP3_BITRATE in ["128k", "192k", "256k", "320k"] else "192k"
        index = self.mp3_bitrate_combo.findText(current_bitrate)
        if index >= 0:
            self.mp3_bitrate_combo.setCurrentIndex(index)
        self.mp3_bitrate_combo.setToolTip("Higher bitrate = better quality but larger files. 192k is recommended for radio.")
        self.mp3_bitrate_combo.currentTextChanged.connect(self._on_bitrate_changed)
        bitrate_layout.addWidget(self.mp3_bitrate_combo)
        bitrate_layout.addStretch()
        compression_layout.addLayout(bitrate_layout)
        
        self.delete_wav_checkbox = QCheckBox("Delete original WAV file after compression")
        self.delete_wav_checkbox.setChecked(DELETE_ORIGINAL_WAV)
        self.delete_wav_checkbox.setToolTip("Warning: Original WAV files will be permanently deleted after successful MP3 compression")
        self.delete_wav_checkbox.stateChanged.connect(self._on_delete_wav_changed)
        compression_layout.addWidget(self.delete_wav_checkbox)
        
        layout.addWidget(compression_group)
        
        layout.addStretch()

    def set_headless(self, value):
        self.use_headless = value
    def set_mute(self, value):
        self.mute_browser_audio = value
    def set_show_credentials(self, value):
        self.show_credentials = value
        self.credentials_group.setVisible(value)

    def _on_compression_enabled_changed(self, state):
        """Handle compression enable/disable checkbox change."""
        enabled = (state == Qt.CheckState.Checked.value)
        try:
            import config
            config.ENABLE_COMPRESSION = enabled
            self.log_message(f"MP3 compression {'enabled' if enabled else 'disabled'}")
            logging.info(f"Compression setting changed: {enabled}")
        except Exception as e:
            logging.error(f"Error updating compression setting: {e}", exc_info=True)
            self._show_error(f"Failed to update compression setting: {e}")

    def _on_bitrate_changed(self, bitrate):
        """Handle MP3 bitrate selection change."""
        try:
            import config
            config.MP3_BITRATE = bitrate
            self.log_message(f"MP3 bitrate set to {bitrate}")
            logging.info(f"MP3 bitrate changed to: {bitrate}")
        except Exception as e:
            logging.error(f"Error updating MP3 bitrate: {e}", exc_info=True)
            self._show_error(f"Failed to update MP3 bitrate: {e}")

    def _on_delete_wav_changed(self, state):
        """Handle delete WAV checkbox change."""
        enabled = (state == Qt.CheckState.Checked.value)
        try:
            import config
            config.DELETE_ORIGINAL_WAV = enabled
            self.log_message(f"Delete original WAV after compression: {'enabled' if enabled else 'disabled'}")
            logging.info(f"Delete WAV setting changed: {enabled}")
        except Exception as e:
            logging.error(f"Error updating delete WAV setting: {e}", exc_info=True)
            self._show_error(f"Failed to update delete WAV setting: {e}")

    def _on_processing_enable_toggled(self, state):
        enabled = (state == Qt.CheckState.Checked.value)
        logging.info(f"Audio processing enable toggled. New state: {enabled}")

        if enabled and not HAS_AUDIO_PROCESSING:
            self._show_error("Audio processing module not found. Cannot enable.")
            self.processing_enabled_checkbox.setChecked(False) 
            return

        if enabled != self.audio_processing_enabled: 
            try:
                if enabled: 
                    if self.audio_processor is None: self.audio_processor = AudioProcessor()
                    if hasattr(self.audio_processor, 'enable'): self.audio_processor.enable()
                    else: logging.error("AudioProcessor missing 'enable' method!"); raise AttributeError("AudioProcessor missing 'enable' method!")
                    self.audio_processing_enabled = True; self.log_message("Audio processing enabled.")
                    self._load_audio_settings() 
                    self.processing_settings_widget.setEnabled(True)
                else: 
                    if self.audio_processor and hasattr(self.audio_processor, 'disable'): self.audio_processor.disable()
                    self.audio_processing_enabled = False; self.log_message("Audio processing disabled.")
                    self.processing_settings_widget.setEnabled(False)
            except Exception as e:
                self.log_message(f"Error {'enabling' if enabled else 'disabling'} audio processing: {e}")
                logging.error(f"Error {'enabling' if enabled else 'disabling'} audio processing: {e}", exc_info=True)
                self.processing_enabled_checkbox.setChecked(not enabled) 
                self.audio_processing_enabled = not enabled
                self.processing_settings_widget.setEnabled(not enabled)
                self._show_error(f"Failed to {'enable' if enabled else 'disable'} audio processing:\n{e}")


    def _load_audio_settings(self):
        if not HAS_AUDIO_PROCESSING or not self.audio_processor:
             logging.warning("Cannot load audio settings: AudioProcessor not available.")
             if hasattr(self, 'processing_settings_widget'): self.processing_settings_widget.setEnabled(False)
             if hasattr(self, 'processing_enabled_checkbox'): self.processing_enabled_checkbox.setChecked(False); self.processing_enabled_checkbox.setEnabled(False)
             return

        logging.info("Loading audio settings into GUI...")
        try:
            config = self.audio_processor.config 

            if hasattr(self, 'nr_enabled_checkbox'):
                 self.nr_enabled_checkbox.blockSignals(True); self.nr_enabled_checkbox.setChecked(config.enable_noise_reduction); self.nr_enabled_checkbox.blockSignals(False)
            if hasattr(self, 'nr_strength_slider'):
                 self.nr_strength_slider.blockSignals(True); self.nr_strength_slider.setValue(int(config.noise_reduction_strength * 100)); self.nr_strength_slider.blockSignals(False)
                 self._update_nr_strength_display() 
            if hasattr(self, 'preserve_original_checkbox'):
                 self.preserve_original_checkbox.blockSignals(True); self.preserve_original_checkbox.setChecked(config.preserve_original); self.preserve_original_checkbox.blockSignals(False)
            if hasattr(self, 'output_suffix_edit'):
                 self.output_suffix_edit.blockSignals(True); self.output_suffix_edit.setText(config.output_suffix); self.output_suffix_edit.blockSignals(False)
            if hasattr(self, 'processing_enabled_checkbox'):
                 self.processing_enabled_checkbox.blockSignals(True); self.processing_enabled_checkbox.setChecked(config.enabled); self.processing_enabled_checkbox.blockSignals(False)
                 self.processing_settings_widget.setEnabled(config.enabled)

            logging.info("Audio settings loaded into GUI successfully.")
        except AttributeError as attr_err: logging.error(f"Error loading settings: Config structure mismatch? {attr_err}", exc_info=True); self._show_error(f"Error loading settings: Config structure mismatch?\n{attr_err}")
        except Exception as e: logging.error(f"Error loading audio settings into GUI: {e}", exc_info=True); self._show_error(f"Error loading audio settings: {e}")


    def _save_audio_settings(self):
        if not HAS_AUDIO_PROCESSING or not self.audio_processor:
             logging.error("Cannot save audio settings: AudioProcessor not available."); self._show_error("Audio processor not available."); return

        logging.info("Saving audio settings from GUI...")
        try:
            config = self.audio_processor.config 

            if hasattr(self, 'nr_enabled_checkbox'): config.enable_noise_reduction = self.nr_enabled_checkbox.isChecked()
            if hasattr(self, 'nr_strength_slider'): config.noise_reduction_strength = self.nr_strength_slider.value() / 100.0
            if hasattr(self, 'preserve_original_checkbox'): config.preserve_original = self.preserve_original_checkbox.isChecked()
            if hasattr(self, 'output_suffix_edit'): config.output_suffix = self.output_suffix_edit.text().strip()
            if hasattr(self, 'processing_enabled_checkbox'): config.enabled = self.processing_enabled_checkbox.isChecked()

            if hasattr(self.audio_processor, 'update_config'): self.audio_processor.update_config(config)
            else: logging.warning("AudioProcessor missing 'update_config' method.")

            if hasattr(self.audio_processor, 'save_config') and self.audio_processor.save_config():
                self._show_info("Audio processing settings saved successfully."); logging.info("Audio processing settings saved.")
            else: self._show_error("Failed to save audio processing settings to file."); logging.error("Failed to save audio processing settings to file.")
        except Exception as e: logging.error(f"Error saving audio settings from GUI: {e}", exc_info=True); self._show_error(f"Error saving audio settings: {e}")


    def _update_nr_strength_display(self):
        if hasattr(self, 'nr_strength_slider') and hasattr(self, 'nr_strength_value_label'):
            value = self.nr_strength_slider.value() / 100.0
            self.nr_strength_value_label.setText(f"{value:.2f}")


    def _show_error(self, message):
        try: QMessageBox.critical(self, "Error", str(message))
        except Exception as e: print(f"Failed to show error dialog: {e}")
        logging.error(f"GUI ERROR: {message}")
    def _show_warning(self, message):
        try: QMessageBox.warning(self, "Warning", str(message))
        except Exception as e: print(f"Failed to show warning dialog: {e}")
        logging.warning(f"GUI WARNING: {message}")
    def _show_info(self, message):
        try: QMessageBox.information(self, "Information", str(message))
        except Exception as e: print(f"Failed to show info dialog: {e}")
        logging.info(f"GUI INFO: {message}")


def main_gui():
    logging.info("--- iHeart Recorder GUI Application Starting ---")
    com_initialized_main = False
    try:
        logging.info("Initializing COM for main GUI thread..."); pythoncom.CoInitialize(); com_initialized_main = True; logging.info("Main GUI thread COM initialized.")
    except Exception as main_com_error:
        print(f"CRITICAL ERROR: Failed to initialize COM for main GUI thread: {main_com_error}")
        logging.critical(f"CRITICAL ERROR: Failed to initialize COM for main GUI thread: {main_com_error}", exc_info=True)
        try: app = QApplication.instance() or QApplication(sys.argv); QMessageBox.critical(None, "Fatal Error", f"Failed to initialize system component (COM):\n{main_com_error}\n\nApplication cannot continue.")
        except Exception as mb_error: print(f"Failed to show critical COM error message box: {mb_error}")
        sys.exit(1)

    exit_code = 1; app = QApplication(sys.argv)
    try:
        window = IHeartRecorderGUI()
        if "--auto-schedule" in sys.argv: logging.info("Auto-scheduling enabled via cmd line."); window.auto_schedule_on_startup = True
        window.show()
        logging.info("Application window shown. Entering main event loop.")
        exit_code = app.exec()
        logging.info(f"Application main event loop finished. Exit code: {exit_code}")
    except Exception as main_gui_error:
        logging.critical(f"Unhandled exception during main GUI execution: {main_gui_error}", exc_info=True)
        try: QMessageBox.critical(None, "Fatal Error", f"A critical error occurred:\n\n{main_gui_error}\n\nSee log for details.")
        except Exception as mb_error: print(f"Failed to show critical error message box: {mb_error}")
    finally:
        logging.info("Main GUI function finally block reached - performing cleanup...")
        if com_initialized_main: logging.info("Uninitializing COM for main GUI thread."); pythoncom.CoUninitialize()
        logging.info(f"--- iHeart Recorder GUI Application Finishing (Exit Code: {exit_code}) ---")
        sys.exit(exit_code)

if __name__ == "__main__":
    main_gui()
