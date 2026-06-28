# Apple Mail AI Classifier & Organizer

An intelligent, local email parser and organizer that integrates Apple Mail (macOS) with a local Ollama LLM (Qwen 3.5 4B) to auto-classify and clean up your inbox based on semantic understanding.

## Features
- **Local AI Processing**: Uses a local Ollama model (Qwen 3.5 4B) to read and classify email contents without sending your emails to third-party cloud providers.
- **macOS Integration**: Connects natively to Apple Mail using AppleScript to retrieve emails and perform actions.
- **Smart Actions**: Automatically archive, junk, flag, mark as read, or move emails into custom folders depending on categories.
- **Dry-run Mode**: Test classifications safely without making actual changes to Apple Mail.

## Project Structure
- `mail_client.py`: AppleScript wrapper to fetch and manipulate Apple Mail messages.
- `classifier.py`: Interfacewriter for Ollama API, containing robust JSON and thinking-tag parsing.
- `main.py`: Main CLI tool.
- `config.example.json`: Configuration template.

## Getting Started

### 1. Prerequisites
- **macOS** with **Apple Mail** configured.
- **Ollama** installed on your Mac. Download from [ollama.com](https://ollama.com).

### 2. Pull the Model
Start Ollama and pull Qwen 3.5 4B:
```bash
ollama run qwen3.5:4b
```

### 3. Setup Configuration
Copy the template configuration file:
```bash
cp config.example.json config.json
```
Edit `config.json` to change the `"account"` name to match your Apple Mail account (e.g. `"iCloud"` or `"Gmail"`).

### 4. Usage
Verify connection and test permissions (grant Mail access when prompted):
```bash
python3 test_mail.py
```

Run a dry run to see what the AI would clean up:
```bash
python3 main.py --dry-run --limit 10
```

Execute the organization and clean up your inbox:
```bash
python3 main.py --active --limit 10
```

## Custom Rules
You can configure custom classifications and target actions in `config.json`. The AI dynamically adapts to any new categories you define.
Supported actions:
- `"keep"`: Keep in inbox.
- `"archive"`: Move to the standard Archive folder.
- `"junk"`: Move to Junk folder.
- `"YourCustomFolderName"`: Move to a custom mailbox folder (created automatically if missing).
