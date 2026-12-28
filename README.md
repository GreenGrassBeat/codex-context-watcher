<p align="center"><img src="assets/CodexContextWatcher.ico" alt="Иконка приложения" width="128" /></p>
<h3 align="center">Codex Context Watcher</h3>

**English** · [Русский](README.ru.md)

A small Windows widget that shows how much context the current Codex chat is using. Set a reminder threshold and get a Windows notification when it's time to start a new chat.

![Codex Context Watcher v1.2.0 showing 40% context usage, the threshold marker, GPT-6.3 Astra with Medium reasoning effort, and the chat notes field](assets/widget-en.png)

## Install

### Windows x64

[**Download CodexContextWatcher.exe**](https://github.com/GreenGrassBeat/codex-context-watcher/releases/latest/download/CodexContextWatcher.exe) and double-click it while the Codex desktop app is running. **You don’t need to install Python.**

### Python script

1. Install [Python for Windows](https://www.python.org/downloads/windows/) with Tkinter. The widget requires Python 3.10 or later and was tested on Windows 11.
2. Download [`codex_widget.pyw`](https://github.com/GreenGrassBeat/codex-context-watcher/releases/latest/download/codex_widget.pyw) from the latest release.
3. Double-click the file while using the Codex desktop app. If Windows asks which app to use, select Python. No additional Python packages are needed.

## Settings

Open the gear menu to set your threshold, choose whether the open chat or all recent chats can notify you, or enable launch at Windows startup. Choose English or Russian under **General → Interface language**.

The **−** button minimizes the widget to the taskbar. By default, **×** exits the widget. Enable **General → Minimize to tray on close** to keep it running in the notification area instead. Click the tray icon to restore the widget, or right-click it for **Show widget**, **Settings**, and **Exit**.

## What it does

- Follows the open local Codex chat automatically.
- Shows the project, chat title, context usage, and how far you are from your threshold. Set the default threshold in tokens or as a percentage of the model's context window.
- Click the bar or drag the marker to set a threshold for this chat. After clicking, use ← or → to adjust it by 1,000 tokens or one percentage point. A thicker marker indicates a custom threshold. The widget saves the value and units per chat and uses them for notifications. Right-click the bar and choose **Restore default threshold** to follow the general settings again.
- Sends Windows notifications at your threshold and at additional token intervals. Choose the open chat or all recent chats. Notification history survives restarts.
- Shows the context change for the last completed turn and the last compaction when recorded in the session log.
- Shows the model on the right and reasoning effort below it. Changes appear when Codex logs the next turn.
- Saves notes locally for each chat and opens its notes when you switch chats.
- Supports custom palettes, installed fonts, background images, and optional frosted glass that blurs the windows behind the widget. Export or import a JSON theme to move your settings and background image.
- Drag the widget to move it. Drag any edge or corner to resize it. The note field adapts to the available space. Adjust settings sliders with the mouse wheel or Left and Right when focused.

## Local data

The widget reads local Codex logs and desktop state from `%USERPROFILE%\.codex` by default, or from the directory set in `CODEX_HOME`. A token count appears once Codex records a measurement. ChatGPT chats without a local Codex log don't provide context counts to the widget.

The optional frosted-glass effect processes the area behind the widget in memory. The widget does not upload chats or screen pixels. Windows may omit the widget from screenshots while the effect is enabled.

Settings and notification history are saved in `widget_settings.json` and `widget_notifications.json` in the Codex directory. Notes are stored in the separate local database `widget_notes.sqlite`. Imported theme images are saved in `widget-backgrounds` there.

## License

[MIT License](LICENSE)
