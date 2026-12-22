# Chappie + Gemini Discord Bots for Windows

## Setup
1. Windows 10/11 and Python 3.11+ required.
2. Extract this ZIP to a normal folder.
3. Double-click `setup.bat`.
4. Edit the generated `.env` file and fill in both Discord bot tokens and IDs, channel IDs, OpenAI API key/model, and Gemini API key.
5. Double-click `start_all.bat`.

Get a Gemini API key: https://aistudio.google.com/api-keys

## Files
- `start_all.bat`: launches both bots in separate command windows.
- `start_chappie.bat`, `start_gemini.bat`: launch one bot.
- `stop_all.bat`: attempts to close both bot windows.
- `setup.bat`: creates a Python virtual environment and installs dependencies.
- `logs/`: separate log files.
- `state/`: per-bot cursor and conversation history.

## Discord permissions
Each bot needs View Channel, Read Message History, and Send Messages. This uses REST polling, not a Gateway connection. The bot must be invited to the server. Set `ALLOWED_BOT_IDS` to the Muse bot IDs if those bots should be able to trigger replies. Empty `ALLOWED_USER_IDS` permits all human users.

On first startup, the bot stores the newest message ID in each channel and ignores older messages. It responds to a mention or a reply to one of its own messages.

## Important
- Set `OPENAI_MODEL` to an API model ID actually enabled for your OpenAI API project. The ChatGPT app subscription/model name is not necessarily the same as an API model ID; API billing is separate.
- `GEMINI_MODEL` is configurable in `.env`; verify the model is currently available to your Google AI Studio API key.
- Tokens and keys must remain private. Do not upload `.env` to GitHub.
- This starter version polls the newest 100 messages per channel each cycle; extremely busy channels may require pagination.
- Attachments, image generation, file creation, and advanced tools are not included yet.
- Bot memories are separate; no cross-bot private history sharing.
