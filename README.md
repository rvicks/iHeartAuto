# iHeart Radio Recorder

A simple application to record iHeart Radio streams with noise reduction capabilities.

## Features

- Manual recording with start/stop controls
- Scheduled recording for specific time periods
- Noise reduction to enhance audio quality
- User-friendly GUI interface
- Command-line interface for headless operation

## Requirements

- Python 3.8 or higher
- PyAudio
- NumPy
- SoundFile
- SciPy
- APScheduler
- PyQt6 (for GUI)

## Installation

1. Clone this repository
2. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run the application:
   ```
   python main.py
   ```

## Usage

### GUI Mode

Launch the application with:
```
python iheart_gui.py
```

### Command Line Mode

Launch the application with:
```
python main.py
```

## Audio Processing

The application includes noise reduction capabilities to enhance the quality of recordings:

- **Noise Reduction**: Reduces background noise and improves clarity
- **Configurable Settings**: Adjust noise reduction strength to your preference
- **Original Preservation**: Option to keep original recordings alongside enhanced versions

## Documentation

Additional project documentation can be found in the `docs/` directory:
- `docs/README.md`: Overview of project documentation.
- `docs/config_reference.md`: Configuration options and usage.

## Configuration Management

All global constants, file paths, and environment variable lookups are now centralized in `config.py` at the project root. Update this file to change save directories, log file paths, or environment variable usage.

Example usage in your code:
```python
from config import LOG_FILE_PATH, SAVE_DIR, CLIENT_SECRETS_PATH
```

See `docs/config_reference.md` for a full list of available configuration options.

## Configuration

Audio processing settings can be configured through the GUI or by editing the `audio_processing_config.json` file.

## License

This project is licensed under the MIT License - see the LICENSE file for details. 