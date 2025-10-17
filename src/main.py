import json
import logging
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Any
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent
import fnmatch


# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class WatcherEventHandler(FileSystemEventHandler):
    """Handler for file system events that executes configured commands."""

    def __init__(self, watcher_config: Dict[str, Any]):
        super().__init__()
        self.name = watcher_config.get("name", "Unnamed Watcher")
        self.patterns = watcher_config.get("patterns", ["*"])
        self.event_commands = self._build_event_commands(
            watcher_config.get("commands", [])
        )
        self.debounce_seconds = watcher_config.get("debounce_seconds", 0)
        self.last_execution = {}

    def _build_event_commands(self, commands: List[Dict]) -> Dict[str, List[str]]:
        """Build a mapping of events to commands."""
        event_map = {}
        for cmd_config in commands:
            event = cmd_config.get("event")
            command = cmd_config.get("command")
            if event and command:
                if event not in event_map:
                    event_map[event] = []
                event_map[event].append(command)
        return event_map

    def _matches_pattern(self, file_path: str) -> bool:
        """Check if file matches any of the configured patterns."""
        for pattern in self.patterns:
            if fnmatch.fnmatch(file_path, pattern):
                return True
        return False

    def _should_execute(self, file_path: str) -> bool:
        """Check if enough time has passed since last execution (debouncing)."""
        if self.debounce_seconds <= 0:
            return True

        current_time = time.time()
        last_time = self.last_execution.get(file_path, 0)

        if current_time - last_time >= self.debounce_seconds:
            self.last_execution[file_path] = current_time
            return True
        return False

    def _execute_commands(self, event_type: str, file_path: str):
        """Execute commands for a given event type."""
        if event_type not in self.event_commands:
            return

        if not self._matches_pattern(file_path):
            logger.debug(f"File {file_path} doesn't match patterns {self.patterns}")
            return

        if not self._should_execute(file_path):
            logger.debug(f"Debouncing execution for {file_path}")
            return

        # For non-delete events, check if file exists before executing
        if event_type != "deleted":
            if not Path(file_path).exists():
                logger.debug(f"File {file_path} no longer exists, skipping command")
                return

        for command_template in self.event_commands[event_type]:
            # Replace placeholders in command
            command = command_template.replace("{file_path}", file_path)
            command = command.replace("{file_name}", Path(file_path).name)
            command = command.replace("{dir_path}", str(Path(file_path).parent))

            logger.info(f"[{self.name}] Executing: {command}")

            try:
                result = subprocess.run(
                    command, shell=True, capture_output=True, text=True, timeout=30
                )

                if result.stdout:
                    logger.info(f"Output: {result.stdout.strip()}")
                if result.stderr and result.returncode != 0:
                    logger.error(f"Error: {result.stderr.strip()}")

                if result.returncode != 0:
                    logger.warning(f"Command exited with code {result.returncode}")

            except subprocess.TimeoutExpired:
                logger.error(f"Command timed out: {command}")
            except Exception as e:
                logger.error(f"Failed to execute command: {e}")

    def on_created(self, event: FileSystemEvent):
        if not event.is_directory:
            logger.debug(f"File created: {event.src_path}")
            # Small delay to ensure file is fully written
            time.sleep(0.1)
            self._execute_commands("created", event.src_path)

    def on_modified(self, event: FileSystemEvent):
        if not event.is_directory:
            logger.debug(f"File modified: {event.src_path}")
            self._execute_commands("modified", event.src_path)

    def on_deleted(self, event: FileSystemEvent):
        if not event.is_directory:
            logger.debug(f"File deleted: {event.src_path}")
            self._execute_commands("deleted", event.src_path)

    def on_moved(self, event: FileSystemEvent):
        if not event.is_directory:
            logger.debug(f"File moved: {event.src_path} -> {event.dest_path}")
            self._execute_commands("moved", event.dest_path)


class FileWatcher:
    """Main file watcher class that manages multiple path watchers."""

    def __init__(self, config_path: str):
        self.config_path = config_path
        self.observers = []
        self.load_config()

    def load_config(self):
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, "r") as f:
                self.config = json.load(f)
            logger.info(f"Loaded configuration from {self.config_path}")
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            sys.exit(1)

    def start(self):
        """Start watching all configured paths."""
        watchers = self.config.get("watchers", [])

        if not watchers:
            logger.warning("No watchers configured")
            return

        for watcher_config in watchers:
            path = watcher_config.get("path")
            recursive = watcher_config.get("recursive", True)
            name = watcher_config.get("name", "Unnamed")

            if not path:
                logger.warning(f"Watcher '{name}' has no path configured, skipping")
                continue

            path_obj = Path(path)
            if not path_obj.exists():
                logger.warning(
                    f"Path does not exist: {path}, skipping watcher '{name}'"
                )
                continue

            # Create observer and event handler
            observer = Observer()
            event_handler = WatcherEventHandler(watcher_config)

            observer.schedule(event_handler, str(path_obj), recursive=recursive)
            observer.start()

            self.observers.append(observer)
            logger.info(
                f"Started watcher '{name}' on path: {path} (recursive={recursive})"
            )

        if not self.observers:
            logger.error("No valid watchers started")
            sys.exit(1)

        logger.info(f"Watching {len(self.observers)} path(s). Press Ctrl+C to stop.")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Stopping watchers...")
            self.stop()

    def stop(self):
        """Stop all observers."""
        for observer in self.observers:
            observer.stop()
            observer.join()
        logger.info("All watchers stopped")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python main.py <config.json>")
        print("\nExample:")
        print("  python main.py config.example.json")
        sys.exit(1)

    config_path = sys.argv[1]
    watcher = FileWatcher(config_path)
    watcher.start()


if __name__ == "__main__":
    main()
