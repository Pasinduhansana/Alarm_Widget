import tkinter as tk
from tkinter import messagebox
from datetime import datetime, date, timedelta, time as dt_time
import winsound
import threading
import time
import tkinter.font as tkfont


def parse_time_input(time_str: str):
    """Parse input and return (alarm_datetime, reminder_datetime).

    Behavior changed per user request:
    - Ignore/remove the seconds component of the input (treat HH:MM:SS as HH:MM:00).
    - Reminder time = alarm_time - 60 seconds (1 minute before).

    Accepts `HH:MM` or `HH:MM:SS` formats. If parsed time is earlier than now,
    schedules for the next day.
    """
    s = time_str.strip()
    if not s:
        raise ValueError("Empty time string")

    parts = s.split(":")
    try:
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
    except Exception:
        raise ValueError("Time must be in HH:MM or HH:MM:SS format")

    # remove seconds (set to 0)
    t = dt_time(hour=hour, minute=minute, second=0)

    now = datetime.now()
    alarm_dt = datetime.combine(now.date(), t)
    if alarm_dt <= now:
        alarm_dt = alarm_dt + timedelta(days=1)

    reminder_dt = alarm_dt - timedelta(seconds=60)
    return alarm_dt, reminder_dt


class AlarmApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        # Modern translucent borderless look
        root.title("Alarm Widget")
        root.geometry("360x160")
        root.resizable(False, False)
        root.attributes("-topmost", True)
        root.overrideredirect(True)  # remove window chrome
        root.attributes("-alpha", 0.98)
        root.config(bg="#0f1112")

        # Fonts and colors
        self.font_main = tkfont.Font(family="Segoe UI", size=10)
        self.font_title = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        BG = "#1f2326"
        FG = "#e9eef2"
        ACCENT = "#2ecc71"  # green
        DANGER = "#e74c3c"

        self.alarm_time = None
        self.reminder_time = None
        self.alarm_set = False
        self.popup_shown = False
        self.beep_job = None

        # Faux drop shadow (outer) and main card (inner)
        shadow = tk.Frame(root, bg="#060607")
        shadow.pack(padx=6, pady=6, fill=tk.BOTH, expand=True)

        card = tk.Frame(shadow, bg=BG, bd=0, relief="flat")
        card.pack(fill=tk.BOTH, expand=True)

        # Title bar for drag, minimize & close
        titlebar = tk.Frame(card, bg=BG, relief="flat")
        titlebar.pack(fill=tk.X, ipadx=6, ipady=6)
        title_label = tk.Label(titlebar, text="Alarm Widget", bg=BG, fg=FG, font=self.font_title)
        title_label.pack(side=tk.LEFT, padx=(8,0))
        btn_frame = tk.Frame(titlebar, bg=BG)
        btn_frame.pack(side=tk.RIGHT, padx=6)
        minimize_btn = tk.Button(btn_frame, text="—", bg=BG, fg=FG, bd=0, width=3, command=root.iconify)
        minimize_btn.pack(side=tk.LEFT, padx=2)
        close_btn = tk.Button(btn_frame, text="✕", bg=BG, fg=FG, bd=0, width=3, command=self.root.destroy)
        close_btn.pack(side=tk.LEFT, padx=2)

        # Enable dragging the window by the titlebar
        def start_move(event):
            self._drag_start_x = event.x
            self._drag_start_y = event.y

        def on_move(event):
            x = event.x_root - self._drag_start_x
            y = event.y_root - self._drag_start_y
            root.geometry(f"+{x}+{y}")

        titlebar.bind("<ButtonPress-1>", start_move)
        titlebar.bind("<B1-Motion>", on_move)

        frame = tk.Frame(card, bg=BG, padx=12, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="Enter time (HH:MM or HH:MM:SS):", bg=BG, fg=FG, font=self.font_main).grid(row=0, column=0, sticky="w")
        self.entry = tk.Entry(frame, width=16, bg="#2b2f31", fg=FG, insertbackground=FG, bd=0, font=self.font_main)
        self.entry.grid(row=0, column=1, sticky="w")
        self.entry.insert(0, datetime.now().strftime("%H:%M:%S"))

        # Placeholder behavior
        self._placeholder = "HH:MM or HH:MM:SS"
        def on_focus_in(e):
            if self.entry.get() == self._placeholder:
                self.entry.delete(0, tk.END)
                self.entry.config(fg=FG)

        def on_focus_out(e):
            if not self.entry.get().strip():
                self.entry.insert(0, self._placeholder)
                self.entry.config(fg="#9aa6ae")

        self.entry.bind("<FocusIn>", on_focus_in)
        self.entry.bind("<FocusOut>", on_focus_out)
        # initialize placeholder style
        self.entry.delete(0, tk.END)
        self.entry.insert(0, self._placeholder)
        self.entry.config(fg="#9aa6ae")

        self.start_btn = tk.Button(frame, text="Start", width=10, bg=ACCENT, fg="#081012", bd=0, command=self.start_alarm, font=self.font_main)
        self.start_btn.grid(row=1, column=0, pady=(10, 0), padx=(0,6))
        self.stop_btn = tk.Button(frame, text="Stop", width=10, bg=DANGER, fg="#ffffff", bd=0, command=self.stop_alarm, font=self.font_main)
        self.stop_btn.grid(row=1, column=1, pady=(10, 0))

        # hover effects
        for btn, bg, hover in [(self.start_btn, ACCENT, "#28d07a"), (self.stop_btn, DANGER, "#ff6b61"), (minimize_btn, BG, "#2a2f31"), (close_btn, BG, "#2a2f31")]:
            def _on_enter(e, b=btn, h=hover):
                try:
                    b.config(bg=h)
                except Exception:
                    pass

            def _on_leave(e, b=btn, orig=bg):
                try:
                    b.config(bg=orig)
                except Exception:
                    pass

            try:
                btn.bind("<Enter>", _on_enter)
                btn.bind("<Leave>", _on_leave)
            except Exception:
                pass

        self.status = tk.Label(frame, text="No alarm set", fg="#9db3c8", bg=BG, font=self.font_main)
        self.status.grid(row=2, column=0, columnspan=2, pady=(8, 0), sticky="w")

        tk.Button(frame, text="Test parse", command=self._test_parse).grid(row=3, column=0, columnspan=2, pady=(6,0))

    def _test_parse(self):
        s = self.entry.get().strip()
        try:
            alarm_dt, reminder_dt = parse_time_input(s)
            messagebox.showinfo("Parsed", f"Alarm: {alarm_dt}\nReminder: {reminder_dt}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def start_alarm(self):
        s = self.entry.get().strip()
        try:
            alarm_dt, reminder_dt = parse_time_input(s)
        except Exception as e:
            messagebox.showerror("Invalid time", str(e))
            return

        self.alarm_time = alarm_dt
        self.reminder_time = reminder_dt
        self.alarm_set = True
        self.popup_shown = False
        self.status.config(text=f"Reminder at {self.reminder_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self._schedule_check()

    def stop_alarm(self):
        self.alarm_set = False
        self.popup_shown = False
        self.status.config(text="No alarm set")
        if self.beep_job:
            self.root.after_cancel(self.beep_job)
            self.beep_job = None
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
        # stop threaded beep if running
        try:
            if hasattr(self, "stop_beep_event") and self.stop_beep_event is not None:
                self.stop_beep_event.set()
        except Exception:
            pass

    def _schedule_check(self):
        # Check every 500ms
        self.root.after(500, self._check_timer)

    def _check_timer(self):
        if not self.alarm_set:
            return

        now = datetime.now()
        if (not self.popup_shown) and (now >= self.reminder_time):
            self.show_popup()
            self.popup_shown = True
            # keep alarm_set True — the actual alarm time could still be later.
        else:
            # continue checking until alarm passes
            if now < self.alarm_time + timedelta(seconds=1):
                self._schedule_check()
            else:
                # alarm time passed — clear
                self.alarm_set = False
                self.status.config(text="No alarm set")

    def show_popup(self):
        popup = tk.Toplevel(self.root)
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        popup.attributes("-alpha", 0.95)
        popup.config(bg="#282c2f")
        popup.geometry("320x110")

        lbl = tk.Label(popup, text=f"Reminder: alarm at {self.alarm_time.strftime('%H:%M')}", font=(None, 13), bg="#282c2f", fg="#ffffff")
        lbl.pack(pady=(18,6))

        btn = tk.Button(popup, text="Dismiss", width=12, command=lambda: self._dismiss_popup(popup))
        btn.pack()

        # Start threaded melody
        self._start_threaded_beep()

    def _start_threaded_beep(self):
        # Stop any existing beep
        if hasattr(self, "stop_beep_event") and self.stop_beep_event is not None:
            self.stop_beep_event.set()

        self.stop_beep_event = threading.Event()

        def worker(stop_event: threading.Event):
            # simple melody: pairs of (freq, ms)
            melody = [(880, 180), (0, 80), (660, 180), (0, 80), (740, 180)]
            try:
                while not stop_event.is_set():
                    for freq, dur in melody:
                        if stop_event.is_set():
                            break
                        if freq > 0:
                            try:
                                winsound.Beep(freq, dur)
                            except RuntimeError:
                                # Beep can raise if not allowed; fall back to PlaySound
                                try:
                                    winsound.PlaySound("SystemHand", winsound.SND_ALIAS | winsound.SND_ASYNC)
                                    time.sleep(dur / 1000.0)
                                except Exception:
                                    time.sleep(dur / 1000.0)
                        else:
                            time.sleep(dur / 1000.0)
                    # short pause between repeats
                    time.sleep(0.5)
            except Exception:
                pass

        th = threading.Thread(target=worker, args=(self.stop_beep_event,), daemon=True)
        th.start()
        self.beep_thread = th

    def _dismiss_popup(self, popup_window):
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
        try:
            if hasattr(self, "stop_beep_event") and self.stop_beep_event is not None:
                self.stop_beep_event.set()
        except Exception:
            pass
        popup_window.destroy()


def main():
    root = tk.Tk()
    app = AlarmApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
