
# Godot 3 Save Editor

A Python command-line tool to convert Godot 3 binary save files (`.dat`) to JSON for easy editing, and back again.

## Features
- **Binary to JSON**: Converts unreadable binary save files into human-readable JSON.
- **JSON to Binary**: Converts edited JSON files back into Godot's binary format.
- **Auto-Integer Keys**: Automatically handles Godot's Dictionary integers keys (which JSON converts to strings), ensuring the save file loads correctly in-game.

## Installation
Ensure you have Python 3 installed. No external dependencies are required.

## Usage

### 1. Decode Save File
Convert your `.dat` save file to `.json`:
```bash
python3 godot_save_editor.py data.dat --to-json data.json
```

### 2. Edit Data
Open `data.json` in any text editor (Notepad, VS Code, etc.). 
Modify values like currency, stats, or flags.
```json
{
    "currency": 999999,
    "game_level": 5
}
```

### 3. Encode Save File
Convert the edited JSON back to `.dat`:
```bash
python3 godot_save_editor.py data.json --to-dat data.dat
```

Overwrite your original save file with the new `.dat` file to apply changes.

## Troubleshooting
- **File size differences**: The re-encoded file might have a slightly different size due to dictionary key ordering or floating-point precision, but it should be functionally identical for Godot.
- **Strings vs Integers**: JSON keys are always strings. This tool automatically attempts to convert string keys that look like integers (e.g., `"1200": {...}`) back to integers, which is required for Godot to recognize them as resource IDs.
