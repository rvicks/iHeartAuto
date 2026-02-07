import logging
import time
import os
from PyQt6.QtCore import QThread, pyqtSignal # Switched to PyQt6
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pythoncom

# Setup module logger
logger = logging.getLogger(__name__)

class BrowserController(QThread):
    """
    Handles browser automation for iHeartRadio.
    Now supports dynamic URLs.
    """
    status_update = pyqtSignal(str)

    def __init__(self, url="https://www.iheart.com/live/newsradio-830-khvh-4748/"):
        super().__init__()
        self.url = url
        self.driver = None
        self.keep_running = True
        self.setObjectName("BrowserThread")

    def stop(self):
        logging.info("Stop requested for browser thread.")
        self.keep_running = False
        if self.driver:
            try:
                self.driver.quit()
                logging.info("WebDriver quit successfully.")
            except Exception as e:
                logging.error(f"Error quitting WebDriver: {e}")
        self.wait()

    def run(self):
        logging.info("--- Browser Automation Thread Started ---")
        self.status_update.emit("Initializing Browser...")

        try:
            pythoncom.CoInitialize()
        except Exception as e:
            logging.error(f"Failed to init COM: {e}")
            return

        try:
            chrome_options = Options()
            chrome_options.add_argument("--autoplay-policy=no-user-gesture-required")
            chrome_options.add_argument("--disable-features=AudioServiceOutOfProcess")
            # chrome_options.add_argument("--headless") # Optional: make headless if requested
            
            self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
            
            # Position window (optional)
            try:
                self.driver.set_window_position(0, 0)
                self.driver.set_window_size(1200, 800)
            except:
                pass

            logging.info(f"Navigating to {self.url}...")
            self.status_update.emit(f"Navigating to Target: {self.url}")
            self.driver.get(self.url)
            
            # --- Page Interaction ---
            
            # 1. Wait for page load
            logging.info("Waiting for page load...")
            time.sleep(5) 
            
            # 2. Main Keep-Alive Loop (Continuously ensure playback)
            logging.info("Entering Keep-Alive Playback Loop...")
            no_play_btn_count = 0
            
            while self.keep_running:
                try:
                    # A. Setup/Popup Handling
                    self._handle_popups()
                    
                    # B. Ensure Playback
                    self._ensure_playing()
                except Exception as e:
                    logging.warning(f"Error in playback loop: {e}")
                
                # Check every 5 seconds (more frequent to catch ads ending)
                for _ in range(5):
                    if not self.keep_running: break
                    time.sleep(1)
                
        except Exception as e:
            logging.error(f"Browser Automation Error: {e}", exc_info=True)
            self.status_update.emit(f"Error: {str(e)[:50]}")
        finally:
            if self.driver:
                self.driver.quit()
            pythoncom.CoUninitialize()
            
    def _handle_popups(self):
        """Dismisses common overlays/ads."""
        try:
            # Common selectors for "Close", "Dismiss", "No Thanks"
            # 1. Generic Modal Close buttons (often SVG or 'X')
            close_btns = self.driver.find_elements(By.CSS_SELECTOR, 'button[aria-label="Close"], button[aria-label="Dismiss"], [data-test="modal-close"]')
            
            # 2. Specific "Skip Ad" or "No Thanks" text
            if not close_btns:
                # Search by XPath for text content (slower but effective)
                close_btns = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'No Thanks') or contains(text(), 'Skip') or contains(text(), 'Dismiss')]")
            
            for btn in close_btns:
                try:
                    if btn.is_displayed():
                        logging.info("Popup/Ad detected. Closing...")
                        self.status_update.emit("Closing Popup...")
                        btn.click()
                        time.sleep(1) # Wait for animation
                except:
                    pass
        except Exception as e:
             pass # Popups are transient, ignore errors

    def _ensure_playing(self):
        """Checks if playing, clicks play if not."""
        try:
            # 1. Try to find the generic Play button (SVG or Button)
            # iHeart often changes this. We define multiple strategies.
            
            # Strategy A: The big play button (data-test)
            play_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button[data-test='play-button']")
            
            # Strategy B: Aria label
            if not play_buttons:
                play_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button[aria-label='Play']")
            
            if play_buttons:
                btn = play_buttons[0]
                # Check state if possible
                label = btn.get_attribute("aria-label") or ""
                data_state = btn.get_attribute("data-test-state") or ""
                
                # If it explicitly says "Play" (meaning it is currently stopped)
                if label == "Play" or data_state == "idle" or data_state == "paused":
                    logging.info(f"Play button found (State: {label}/{data_state}). Clicking...")
                    self.status_update.emit("Clicking Play...")
                    try:
                        self.driver.execute_script("arguments[0].click();", btn) # Force click
                    except:
                        # If normal click fails, it might be intercepted by an ad overlay
                        # The _handle_popups should catch this next loop, or we can try JS click
                        btn.click() 
                    self.status_update.emit("Playback Started")
                else:
                    # Likely already playing (aria-label might be "Stop" or "Pause")
                    pass 
            else:
                logging.debug("No 'Play' button found. (May already be playing or page changed)")

        except Exception as e:
            logging.warning(f"Error checking playback status: {e}")
