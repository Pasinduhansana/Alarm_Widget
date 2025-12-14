# Alarm Widget (Windows, Python + Tkinter)

Lightweight always-on-top alarm reminder that shows a popup 30 seconds before the target time.

Requirements

- Python 3.x on Windows
- Uses only built-in libraries (`tkinter`, `datetime`, `winsound`)

Usage

1. Open a PowerShell prompt in this folder.
2. Run:

```powershell
python "alarm_widget.py"
```

3. Enter time in `HH:MM:SS` (e.g., `08:39:20`).
   - If the time is earlier than now, the alarm is scheduled for the next day.
   - The reminder popup appears automatically 30 seconds before the alarm time.

Controls

- `Start` — set the alarm from the text box
- `Stop` — cancel any scheduled alarm
- `Test parse` — quietly shows the parsed alarm and reminder datetimes

Notes

- The main window and the popup are set to always-on-top.
- The popup will play the system exclamation sound repeatedly until dismissed.
