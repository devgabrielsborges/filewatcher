# filewatcher
Watcher for trigger functions or routines 

## Overview

FileWatcher is a Python-based file system monitoring tool that watches specified paths and executes bash commands when file system events occur. It's configurable via JSON and supports multiple watchers with pattern matching, event filtering, and command debouncing.

**New:** Includes a specialized **Media File Watcher** that automatically processes video files through the Globo Conversor API!

## Features

- 📁 **Multiple Path Watching**: Monitor multiple directories simultaneously
- 🎯 **Pattern Matching**: Filter files by glob patterns (e.g., `*.py`, `*.log`)
- ⚡ **Event Filtering**: Respond to specific events (created, modified, deleted, moved)
- 🔄 **Recursive Monitoring**: Watch subdirectories recursively
- ⏱️ **Debouncing**: Prevent command spam with configurable debounce timers
- 🔧 **Flexible Commands**: Execute any bash command with path placeholders

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd filewatcher
```

2. Install dependencies:
```bash
pip install -e .
# or
uv pip install -e .
```

## Configuration

Create a `config.json` file with your watcher configurations. See `config.example.json` for a template.

### Configuration Structure

```json
{
  "watchers": [
    {
      "name": "Watcher Name",
      "path": "/path/to/watch",
      "recursive": true,
      "patterns": ["*.py", "*.txt"],
      "events": ["created", "modified", "deleted", "moved"],
      "commands": [
        {
          "event": "modified",
          "command": "echo 'File changed: {file_path}'"
        }
      ],
      "debounce_seconds": 2
    }
  ]
}
```

### Configuration Options

- **name**: Descriptive name for the watcher (for logging)
- **path**: Absolute or relative path to watch
- **recursive**: Whether to watch subdirectories (default: true)
- **patterns**: List of glob patterns to match files (default: `["*"]`)
- **events**: List of events to watch: `created`, `modified`, `deleted`, `moved`
- **commands**: List of command configurations
  - **event**: Event type that triggers this command
  - **command**: Bash command to execute
- **debounce_seconds**: Minimum seconds between executions for the same file (default: 0)

### Command Placeholders

Use these placeholders in your commands:
- `{file_path}`: Full path to the file
- `{file_name}`: Just the filename
- `{dir_path}`: Directory containing the file

## Usage

Run the watcher with your configuration file:

```bash
python src/main.py config.json
```

Or if installed:

```bash
python -m filewatcher config.json
```

Press `Ctrl+C` to stop watching.

## Examples

### Example 1: Python Code Quality Checker

```json
{
  "watchers": [
    {
      "name": "Python Linter",
      "path": "./src",
      "recursive": true,
      "patterns": ["*.py"],
      "events": ["modified"],
      "commands": [
        {
          "event": "modified",
          "command": "ruff check {file_path}"
        }
      ],
      "debounce_seconds": 1
    }
  ]
}
```

### Example 2: Auto-compile on Save

```json
{
  "watchers": [
    {
      "name": "TypeScript Compiler",
      "path": "./src",
      "recursive": true,
      "patterns": ["*.ts"],
      "events": ["modified"],
      "commands": [
        {
          "event": "modified",
          "command": "tsc {file_path}"
        }
      ],
      "debounce_seconds": 2
    }
  ]
}
```

### Example 3: Log File Monitor

```json
{
  "watchers": [
    {
      "name": "Log Monitor",
      "path": "/var/log/myapp",
      "recursive": false,
      "patterns": ["*.log"],
      "events": ["modified"],
      "commands": [
        {
          "event": "modified",
          "command": "tail -n 10 {file_path} | grep ERROR"
        }
      ]
    }
  ]
}
```

### Example 4: Multi-Event Handler

```json
{
  "watchers": [
    {
      "name": "Project Watcher",
      "path": "./project",
      "recursive": true,
      "patterns": ["*.py", "*.js", "*.json"],
      "events": ["created", "modified", "deleted"],
      "commands": [
        {
          "event": "created",
          "command": "echo '✨ New file: {file_name}' && git add {file_path}"
        },
        {
          "event": "modified",
          "command": "echo '📝 Modified: {file_name}'"
        },
        {
          "event": "deleted",
          "command": "echo '🗑️  Deleted: {file_name}'"
        }
      ],
      "debounce_seconds": 1
    }
  ]
}
```

## Media File Watcher (New!)

A specialized watcher for processing video files through the Globo Conversor API. When a media file is added to the watched folder, it automatically:

1. Detects new media files (.mxf, .mp4, .mov, .avi)
2. Waits for the file to be fully written
3. Uploads it to the Globo Conversor API
4. Waits for processing to complete
5. Downloads the processed video
6. Saves it to an `output` subfolder in the watched directory

### Media Watcher Setup

1. Ensure the Globo Conversor API is running:
```bash
cd globo-conversor-backend
uv run fastapi dev src/app/main.py
```

2. Configure the media watcher by editing `media_config.json`:
```json
{
  "watch_path": "/path/to/your/media/folder",
  "api_url": "http://localhost:8000",
  "recursive": false,
  "debounce_seconds": 2
}
```

3. Run the media watcher:
```bash
python src/media_watcher.py media_config.json
```

4. Drop media files into the watched folder and they'll be automatically processed!

### Media Watcher Features

- **Automatic Detection**: Monitors for new video files in real-time
- **Smart Debouncing**: Prevents duplicate processing of the same file
- **File Readiness Check**: Waits for files to be fully written before processing
- **Output Management**: Creates and manages an `output` subfolder automatically
- **Progress Logging**: Detailed logs of upload, processing, and download stages
- **Error Handling**: Graceful handling of network issues and API errors

### Example Workflow

```bash
# Terminal 1: Start the API
cd globo-conversor-backend
uv run fastapi dev src/app/main.py

# Terminal 2: Start the media watcher
cd filewatcher
python src/media_watcher.py media_config.json

# Terminal 3: Add a video file to the watched folder
cp /path/to/video.mp4 watchedfolder/
# The file will be automatically processed!
# Find the result in watchedfolder/output/
```

## Logging

The watcher uses Python's logging module. All events and command executions are logged with timestamps.

- **INFO**: Watcher start/stop, command executions
- **DEBUG**: File system events, pattern matches
- **WARNING**: Configuration issues, missing paths
- **ERROR**: Command failures, timeouts

## Requirements

- Python 3.13+
- watchdog >= 4.0.0
- requests >= 2.31.0 (for media_watcher.py)

## License

MIT

