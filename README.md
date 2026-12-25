# Codex Context Watcher

**English** · [Русский](README.ru.md)

A small Windows widget that shows how much context the current Codex chat is using. Set a reminder threshold and get a Windows notification when it's time to prepare a handoff to a new chat.

## Install

1. Install [Python for Windows](https://www.python.org/downloads/windows/) with Tkinter. The widget requires Python 3.10 or later and was tested on Windows 11.
2. Download [`codex_widget.pyw`](https://github.com/GreenGrassBeat/codex-context-watcher/releases/latest/download/codex_widget.pyw) from the latest release.
3. Double-click the file while using the Codex desktop app. If Windows asks which app to use, select Python. No additional Python packages are needed.

Open the gear menu to set your threshold, choose which chats can notify you, or enable launch at Windows startup.

## What it does

- Follows the open local Codex chat in Auto mode. Use the chat menu to pin a different chat or resume following Codex.
- Shows the project, chat title, context usage, and how far you are from your threshold. Set the threshold in tokens or as a percentage of the model's context window.
- Sends Windows notifications at your threshold and at additional token intervals. Choose the selected chat or all recent chats. Notification history survives restarts.
- Shows the context change for the last completed turn and the last compaction when recorded in the session log.
- Copies a handoff **prompt** with the project, chat, and working directory. Paste it into the current chat to ask Codex to prepare a summary for the new one.
- Supports custom palettes, installed fonts, background images, and optional frosted glass that blurs the windows behind the widget. Export or import a JSON theme to move your settings and background image.
- Drag the widget to move it. Drag the bottom-right corner to resize it. Adjust settings sliders with the mouse wheel or Left and Right when focused.

## Local data

The widget reads local Codex logs and desktop state from `%USERPROFILE%\.codex` by default, or from the directory set in `CODEX_HOME`. A token count appears once Codex records a measurement. ChatGPT chats without a local Codex log don't provide context counts to the widget.

The optional frosted-glass effect processes the area behind the widget in memory. The widget does not upload chats or screen pixels. Windows may omit the widget from screenshots while the effect is enabled.

Settings and notification history are saved in `widget_settings.json` and `widget_notifications.json` in the Codex directory. Imported theme images are saved in `widget-backgrounds` there.

## License

[MIT License](LICENSE)
