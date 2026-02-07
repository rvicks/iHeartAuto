import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QPushButton, QLabel, QLineEdit, 
                            QStatusBar, QMessageBox, QTextEdit, QFrame,
                            QSystemTrayIcon, QMenu, QGraphicsOpacityEffect, QComboBox,
                            QTabWidget, QFormLayout, QDoubleSpinBox, QSlider, QGroupBox,
                            QSpinBox, QFileDialog, QCheckBox, QProgressBar)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation, QEasingCurve, QSize
from PyQt6.QtGui import QFont, QIcon, QPalette, QColor, QAction, QPainter, QLinearGradient, QPen
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from cryptography.fernet import Fernet
from dotenv import load_dotenv
import json
from datetime import datetime, time, timedelta
import main as recorder
import pythoncom
import logging
from audio_processing import AudioProcessor, AudioProcessingConfig

class IHeartGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle('iHeart Radio Recorder')
        self.setGeometry(100, 100, 800, 600)
        
        # Create main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        # Add controls
        self.add_controls(layout)
        
        # Initialize status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Show the window
        self.show()
        
    def add_controls(self, layout):
        # Add stream control buttons
        stream_controls = QHBoxLayout()
        self.stream_button = QPushButton('Start Stream')
        self.stream_button.clicked.connect(self.toggle_stream)
        stream_controls.addWidget(self.stream_button)
        
        self.record_button = QPushButton('Start Recording')
        self.record_button.clicked.connect(self.toggle_recording)
        stream_controls.addWidget(self.record_button)
        
        layout.addLayout(stream_controls)
        
        # Add status labels
        self.stream_status = QLabel('Stream: Inactive')
        self.record_status = QLabel('Recording: Inactive')
        layout.addWidget(self.stream_status)
        layout.addWidget(self.record_status)
        
    def toggle_stream(self):
        if not hasattr(self, 'stream_active'):
            self.stream_active = False
            
        self.stream_active = not self.stream_active
        self.stream_button.setText('Stop Stream' if self.stream_active else 'Start Stream')
        self.stream_status.setText(f'Stream: {"Active" if self.stream_active else "Inactive"}')
        
    def toggle_recording(self):
        if not hasattr(self, 'recording_active'):
            self.recording_active = False
            
        self.recording_active = not self.recording_active
        self.record_button.setText('Stop Recording' if self.recording_active else 'Start Recording')
        self.record_status.setText(f'Recording: {"Active" if self.recording_active else "Inactive"}')

def main():
    app = QApplication(sys.argv)
    ex = IHeartGUI()
    sys.exit(app.exec())

if __name__ == '__main__':
    main() 