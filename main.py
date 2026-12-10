"""Classroom Sunshade Lab. Run with --teacher to prefill reference work."""
import json
import math
from pathlib import Path
import subprocess
import sys
import threading
import tkinter as tk
from queue import Empty, Queue
from tkinter import ttk

from model import (
    ANGLES, HEIGHT, LENGTHS, MODEL_ANSWER, MODEL_STARTER, SEARCH_ANSWER,
    SEARCH_STARTER, SUMMER_MIN, WINTER_MIN, DAY_HOURS, SUN_ANSWER, SUN_STARTER, shade_fraction,
)

NAVY = "#172339"
TEAL = "#087d68"
PAPER = "#edf1f8"
WHITE = "#ffffff"
MUTED = "#53647e"
SHADOW = "#527d9a"
SUN = "#f2cb62"
RAY = "#df8837"


class SunshadeLab:
    def __init__(self, root, teacher=False):
        self.root = root
        self.teacher = teacher
        self.stage = 0
        self.completed = set()
        self.drafts = [None, MODEL_ANSWER if teacher else MODEL_STARTER,
                       SEARCH_ANSWER if teacher else SEARCH_STARTER]
        self.paper = ["6.9", "2.3"] if teacher else ["", ""]
        self.verified_model = ""
        self.day_angles = None
        self.verified_day_draft = None
        self.day_draft = SUN_ANSWER if teacher else SUN_STARTER
        self.day_tick = 8
        self.day_arcs = []
        self.answer = None
        self.busy = False
        self.animation_id = 0
        self.reveal = 1.0
        self.length = tk.DoubleVar(value=40)
        self.geometry_length = 40
        self.view = tk.StringVar(value='3D classroom')
        root.title("Classroom Sunshade Lab" + (" | Teacher Test" if teacher else ""))
        root.geometry("1250x780")
        root.minsize(1020, 680)
        root.configure(bg=PAPER)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), background=PAPER, foreground=NAVY)
        style.configure("TButton", padding=(12, 8), background="#ffffff",
                        bordercolor="#d8e0ed", lightcolor="#ffffff", darkcolor="#ffffff",
                        font=("Segoe UI", 10, "bold"))
        style.map("TButton", background=[("active", "#e3eafa"), ("disabled", "#edf1f8")])
        style.configure("Horizontal.TScale", background="#4166df",
                        troughcolor="#dce5fa", bordercolor="#dce5fa")
        style.configure("View.Toolbutton", padding=(10, 5), background="#e0e7f5",
                        bordercolor="#e0e7f5")
        style.map("View.Toolbutton", background=[("selected", "#4166df"), ("active", "#d2def8")],
                  foreground=[("selected", "#ffffff")])
        style.configure("Primary.TButton", background="#3458cc", foreground=WHITE,
                        bordercolor="#3458cc", lightcolor="#3458cc", darkcolor="#3458cc")
        style.map("Primary.TButton", background=[("active", "#2848ad")])

        self.nav = ttk.Frame(root, padding=(14, 9))
        self.nav.pack(fill="x")
        body = ttk.Frame(root, padding=(14, 0, 14, 12))
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.panel = ttk.Frame(body, width=400)
        self.panel.pack(side="right", fill="y")
        self.panel.pack_propagate(False)
        self.view_bar = ttk.Frame(left, padding=(0, 0, 0, 5))
        ttk.Label(self.view_bar, text="Window view").pack(side="left", padx=(0, 8))
        self.view_buttons = []
        for view in ("3D classroom", "Side view"):
            button = ttk.Radiobutton(self.view_bar, text=view, value=view, variable=self.view,
                                     command=self.draw, style="View.Toolbutton")
            button.pack(side="left", padx=(0, 7))
            self.view_buttons.append(button)
        self.canvas = tk.Canvas(left, bg=PAPER, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.draw)
        self.canvas.bind("<Button-1>", self.turn_sun)
        self.canvas.bind("<B1-Motion>", self.turn_sun)
        controls = ttk.Frame(left, padding=(8, 8))
        controls.pack(fill="x")
        self.length_text = ttk.Label(controls, width=24, font=("Segoe UI", 11, "bold"), foreground="#3458cc")
        self.length_text.pack(side="left")
        self.slider = ttk.Scale(controls, from_=0, to=80, variable=self.length,
                                command=self.slide_length)
        self.replay_button = ttk.Button(controls, text="Replay", command=self.play)
        self.replay_button.pack(side="left", padx=(8, 0))
        self.render()

    def nav_update(self):
        unlocked = self.stage == 2 and 2 in self.completed and not self.busy
        adjustable = self.stage in (1, 2) and self.stage in self.completed and not self.busy
        if hasattr(self, "extension") and self.extension.winfo_exists():
            self.extension.state(["!disabled"] if unlocked else ["disabled"])
        self.slider.state(["!disabled"] if adjustable else ["disabled"])
        if unlocked:
            if not self.view_bar.winfo_manager():
                self.view_bar.pack(fill="x", before=self.canvas)
        else:
            self.view_bar.pack_forget()
        if adjustable:
            if not self.slider.winfo_manager():
                self.slider.pack(side="left", fill="x", expand=True, before=self.replay_button)
        else:
            self.slider.pack_forget()
        for button in self.view_buttons:
            button.state(["!disabled"] if unlocked else ["disabled"])
        self.replay_button.state(["!disabled"] if self.stage in self.completed and not self.busy
                                 else ["disabled"])
        if hasattr(self, "next_button") and self.next_button.winfo_exists():
            self.next_button.state(["!disabled"] if self.stage in self.completed and not self.busy
                                   else ["disabled"])
        for child in self.nav.winfo_children():
            child.destroy()
        titles = ("1. Paper modelling", "2. Digital modelling", "3. Find a design")
        for index, title in enumerate(titles):
            button = ttk.Button(self.nav, text=title + ("  ✓" if index in self.completed else ""),
                                style="Primary.TButton" if index == self.stage else "TButton",
                                command=lambda index=index: self.go(index))
            button.pack(side="left", padx=(0, 8))
            if self.busy or index > len(self.completed):
                button.state(["disabled"])

    def save(self):
        if self.stage == 0:
            self.paper = [field.get() for field in self.fields]
        else:
            self.drafts[self.stage] = self.editor.get("1.0", "end-1c")

    def go(self, stage):
        if stage != self.stage and not self.busy and stage <= len(self.completed):
            self.save()
            self.stop_animation()
            self.stage = stage
            if stage == 1:
                self.length.set(self.geometry_length)
            elif stage == 2 and self.answer is not None:
                self.length.set(self.answer)
            self.render()

    def render(self):
        self.nav_update()
        for child in self.panel.winfo_children():
            child.destroy()
        title, description = (
            ("Paper modelling", "1. Draw a 12 cm window and a 4 cm board on paper.\n"
             "2. Predict and measure the shadow at 60° and 30°.\n"
             "3. Enter both measurements and select Record measurements."),
            ("Digital modelling", "1. Convert degrees to radians.\n"
             "2. Calculate shadow height and cap it at the window height.\n"
             "3. Return the shaded fraction and select Run tests."),
            ("Find a design", "1. Test each candidate length against both seasonal targets.\n"
             "2. Return the shortest passing length, or None. Run tests.\n"
             "3. Drag the slider to compare your design with other lengths."),
        )[self.stage]
        ttk.Label(self.panel, text=title, font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(self.panel, text=description, wraplength=380).pack(anchor="w", pady=(6, 10))
        if self.stage == 2:
            self.extension = ttk.Button(self.panel, text="Optional · A day of sunlight",
                                        command=self.daylight_editor)
            self.extension.pack(anchor="w", pady=(0, 8))
        if self.stage == 0:
            self.fields = []
            for angle, value in zip(ANGLES, self.paper):
                ttk.Label(self.panel, text=f"Measured shadow at {angle}° (model cm)").pack(anchor="w")
                field = ttk.Entry(self.panel)
                field.insert(0, value)
                field.pack(fill="x", pady=(3, 8))
                self.fields.append(field)
            for field in self.fields:
                field.bind("<KeyRelease>", self.measurements_edited)
                field.bind("<<Paste>>", lambda event: self.root.after_idle(self.measurements_edited))
                field.bind("<<Cut>>", lambda event: self.root.after_idle(self.measurements_edited))
            action = ttk.Button(self.panel, text="Record measurements",
                                style="Primary.TButton", command=self.record)
        else:
            if self.stage == 2:
                ttk.Label(self.panel, text="Candidate lengths   0 · 20 · 40 · 60 · 80 cm").pack(anchor="w", pady=(0, 7))
            editor_frame = ttk.Frame(self.panel)
            editor_frame.pack(fill="x")
            self.editor = tk.Text(editor_frame, height=10, wrap="none", font=("Consolas", 10),
                                  bg="#18243b", fg="#e9f1ff", insertbackground=WHITE,
                                  selectbackground="#3458cc", padx=11, pady=9,
                                  undo=True, relief="flat", highlightthickness=0)
            horizontal = ttk.Scrollbar(editor_frame, orient="horizontal", command=self.editor.xview)
            vertical = ttk.Scrollbar(editor_frame, command=self.editor.yview)
            self.editor.configure(xscrollcommand=horizontal.set, yscrollcommand=vertical.set)
            horizontal.pack(side="bottom", fill="x")
            vertical.pack(side="right", fill="y")
            self.editor.insert("1.0", self.drafts[self.stage])
            self.editor.pack(side="left", fill="both", expand=True)
            self.editor.bind("<Tab>", self.indent)
            self.editor.edit_modified(False)
            self.editor.bind("<<Modified>>", self.edited)
            action = ttk.Button(self.panel, text="Run tests", style="Primary.TButton",
                                command=self.test_code)
        action.pack(anchor="w", pady=8)
        self.action = action
        if self.stage < 2:
            labels = ("Next: Digital modelling", "Next: Find a design")
            self.next_button = ttk.Button(self.panel, text=labels[self.stage],
                                          command=lambda: self.go(self.stage + 1))
            self.next_button.pack(anchor="w")
        self.nav_update()
        self.feedback = tk.Frame(self.panel, bg=WHITE, padx=13, pady=9)
        self.feedback.pack(fill="x", pady=(9, 0))
        self.feedback_title = tk.Label(self.feedback, anchor="w",
                                       font=("Segoe UI", 11, "bold"))
        self.feedback_title.pack(fill="x")
        self.feedback_detail = tk.Label(self.feedback, anchor="w", justify="left",
                                        wraplength=350, font=("Segoe UI", 10))
        self.feedback_detail.pack(fill="x", pady=(4, 0))
        message = ""
        if self.stage == 2 and self.answer is not None:
            message = f"Recommended length: {self.answer} cm"
        self.message(message)
        self.draw()

    def daylight_editor(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Extension · A day of sunlight")
        dialog.geometry("620x410")
        dialog.transient(self.root)
        dialog.grab_set()
        ttk.Label(dialog, wraplength=580, padding=12, text=
                  "Write sun_angles to model how sunlight changes during the day. "
                  "Altitude rises to a maximum at noon. Azimuth turns horizontally "
                  "from negative in the morning to positive in the afternoon. "
                  "This is a classroom model, with 08:00–16:00 available to explore.").pack(fill="x")
        editor = tk.Text(dialog, height=10, font=("Consolas", 11), padx=10, pady=8)
        editor.pack(fill="both", expand=True, padx=12)
        editor.insert("1.0", self.day_draft)
        feedback = ttk.Label(dialog, wraplength=570, padding=8)

        def check():
            self.day_draft = editor.get("1.0", "end-1c")
            if self.day_draft == self.verified_day_draft:
                dialog.destroy()
                return
            self.day_angles = None
            self.draw()
            action.state(["disabled"])
            editor.configure(state="disabled")
            feedback.configure(text="Checking the two seasons…")
            results = Queue()

            def run():
                try:
                    process = subprocess.run(
                        [sys.executable, str(Path(__file__).with_name("model.py"))],
                        input=json.dumps({"stage": 3, "code": self.day_draft}),
                        capture_output=True, encoding="utf-8", timeout=4, check=True,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                    results.put(json.loads(process.stdout))
                except (OSError, ValueError, subprocess.SubprocessError):
                    results.put({"passed": False, "messages": ["Check your code and try again."]})

            def poll():
                if not dialog.winfo_exists():
                    return
                try:
                    result = results.get_nowait()
                except Empty:
                    dialog.after(60, poll)
                    return
                if result["passed"]:
                    self.day_angles = result["angles"]
                    self.verified_day_draft = self.day_draft
                    self.day_tick = 8
                    self.view.set("3D classroom")
                    dialog.destroy()
                    self.draw()
                else:
                    feedback.configure(text=str(result["messages"][0])[:220])
                    editor.configure(state="normal")
                    action.state(["!disabled"])

            threading.Thread(target=run, daemon=True).start()
            poll()

        action = ttk.Button(dialog, text="Run sunlight tests", command=check,
                            style="Primary.TButton")
        action.pack(anchor="w", padx=12, pady=6)
        feedback.pack(anchor="w")

    def turn_sun(self, event):
        for cx, cy, width, depth in self.day_arcs:
            dx, dy = (event.x - cx) / width, (event.y - cy) / depth
            if dy >= -.35 and abs(math.hypot(dx, dy) - 1) <= .65:
                angle = math.atan2(max(0, dy), dx)
                self.day_tick = round(angle / math.pi * (len(DAY_HOURS) - 1))
                self.draw()
                return

    def draw_day_arc(self, x, width, y):
        canvas = self.canvas
        cx = x + width * .52
        span, depth = min(width * .30, 125), 25
        cy = y - depth - 6
        self.day_arcs.append((cx, cy, span, depth))
        points = []
        for degree in range(0, 181, 4):
            angle = math.radians(degree)
            points.extend((cx + span * math.cos(angle), cy + depth * math.sin(angle)))
        canvas.create_line(*points, smooth=True, width=20, fill="#748fe2",
                           stipple="gray50", capstyle="round")
        canvas.create_line(*points, smooth=True, width=2, fill="#5574b7",
                           capstyle="round")
        angle = math.pi * self.day_tick / (len(DAY_HOURS) - 1)
        px, py = cx + span * math.cos(angle), cy + depth * math.sin(angle)
        canvas.create_oval(px-8, py-8, px+8, py+8, fill="#f2a83d", outline=WHITE, width=2)
        canvas.create_text(cx+span+9, cy, anchor="w", text="08:00", fill=NAVY,
                           font=("Segoe UI", 8, "bold"))
        canvas.create_text(cx-span-9, cy, anchor="e", text="16:00", fill=NAVY,
                           font=("Segoe UI", 8, "bold"))
        hour = DAY_HOURS[self.day_tick]
        canvas.create_text(cx, cy-9, text=f"{int(hour):02d}:{int(hour % 1 * 60):02d}",
                           fill=NAVY, font=("Segoe UI", 9, "bold"))

    def indent(self, event):
        self.editor.insert("insert", "    ")
        return "break"

    def edited(self, event):
        if not event.widget.edit_modified():
            return
        event.widget.edit_modified(False)
        if self.stage in self.completed:
            self.stop_animation()
            self.completed = {part for part in self.completed if part < self.stage}
            self.answer = None
            self.nav_update()
            self.message("Code changed. Run the tests again.")
            self.draw()

    def message(self, text):
        lines = text.splitlines()
        failures = [line[6:] for line in lines if line.startswith("FAIL  ")]
        passed = sum(line.startswith("PASS  ") for line in lines)
        if failures:
            title, detail = "↻  Try again", f"Check this case: {failures[0]}"
            colour, background = "#9d3734", "#fff0ee"
        elif self.stage in self.completed:
            colour, background = "#09634f", "#e7f6ef"
            if self.stage == 2 and self.answer is not None:
                title = f"✓  {self.answer} cm recommended"
                detail = "Both seasonal targets met. Try another length with the slider."
            elif self.stage == 1:
                title = "✓  Shadow model passed"
                detail = "Drag the slider to compare the shadows, then select Next: Find a design."
            else:
                title = "✓  Measurements recorded"
                detail = "Compare the two bars, then select Next: Digital modelling."
        elif not lines or text.startswith("Running"):
            colour, background = "#425a89", "#edf2fd"
            title = "Running checks…" if lines else "Ready when you are"
            detail = "Enter both measurements to continue." if self.stage == 0 else "Select Run tests to check your code."
        else:
            title, detail = "↻  Check your work", lines[0][:200]
            colour, background = "#9d3734", "#fff0ee"
        if passed and failures:
            detail += f" ({passed}/{passed + len(failures)} checks passed.)"
        self.feedback.configure(bg=background)
        self.feedback_title.configure(text=title, fg=colour, bg=background,
                                      font=("Segoe UI", 17 if self.answer is not None else 11, "bold"))
        self.feedback_detail.configure(text=detail, fg=NAVY, bg=background)

    def measurements_edited(self, _event=None):
        if self.stage == 0 and 0 in self.completed:
            if [field.get() for field in self.fields] != self.paper:
                self.stop_animation()
                self.completed.clear()
                self.verified_model = ""
                self.answer = None
                self.nav_update()
                self.message("Measurements changed. Record both values again.")
                self.draw()

    def record(self):
        self.save()
        try:
            measurements = [float(value) for value in self.paper]
            if not all(0 <= value <= 12 for value in measurements):
                raise ValueError
        except ValueError:
            self.message("Enter two measured shadow heights between 0 and 12 cm.")
            return
        self.completed.add(0)
        self.nav_update()
        self.message("Measurements recorded. Compare your bars, then select Next: Digital modelling.")
        self.play()

    def test_code(self):
        self.stop_animation()
        self.save()
        stage = self.stage
        draft = self.drafts[stage]
        self.completed = {part for part in self.completed if part < stage}
        self.answer = None
        code = draft if stage == 1 else self.verified_model + "\n\n" + draft
        self.busy = True
        self.nav_update()
        self.action.state(["disabled"])
        self.editor.configure(state="disabled")
        self.message("Running tests…")
        self.draw()
        results = Queue()

        def run():
            try:
                result = subprocess.run(
                    [sys.executable, str(Path(__file__).with_name("model.py"))],
                    input=json.dumps({"stage": stage, "code": code}),
                    capture_output=True, encoding="utf-8", timeout=4, check=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                response = json.loads(result.stdout)
            except subprocess.TimeoutExpired:
                response = {"passed": False, "messages": ["Time limit exceeded. Check your loops."]}
            except (OSError, subprocess.CalledProcessError, ValueError) as error:
                response = {"passed": False, "messages": [f"Test runner error: {error}"]}
            results.put(response)

        def poll():
            try:
                response = results.get_nowait()
            except Empty:
                self.root.after(60, poll)
                return
            self.busy = False
            self.action.state(["!disabled"])
            self.editor.configure(state="normal")
            messages = response["messages"]
            if response["passed"]:
                self.completed.add(stage)
                if stage == 1:
                    self.verified_model = draft
                    messages = ["Digital model passed. Open Find a design."] + messages
                else:
                    self.answer = response["answer"]
                    self.length.set(self.answer)
                    messages = [f"Recommended length: {self.answer} cm"] + messages
            self.nav_update()
            self.message("\n".join(messages))
            if response["passed"]:
                self.play()
            else:
                self.draw()

        threading.Thread(target=run, daemon=True).start()
        poll()

    def slide_length(self, _value):
        if self.stage == 1:
            self.geometry_length = round(self.length.get())
        self.stop_animation()
        self.draw()

    def stop_animation(self):
        self.animation_id += 1
        self.reveal = 1.0

    def play(self):
        if self.stage not in self.completed or self.busy:
            return
        self.stop_animation()
        token = self.animation_id
        stage = self.stage
        def frame(index):
            if token != self.animation_id:
                return
            self.reveal = index / 20
            if stage == 2:
                self.length.set(round(self.answer * self.reveal))
            self.draw()
            if index < 20:
                self.root.after(22, frame, index + 1)
        frame(0)

    def draw_stage_preview(self, width, height):
        canvas = self.canvas
        title, hint = (
            ("Paper experiment", "Measure both shadows on the 12 cm model window."),
            ("Geometry check", "Run both seasonal calculations and the boundary tests."),
            ("Design simulator", "Pass the search tests to unlock the 3D classroom and slider."),
        )[self.stage]
        canvas.create_text(20, 22, anchor="w", text=title, fill=NAVY,
                           font=("Segoe UI", 14, "bold"))
        self.rounded_box(12, 47, width-12, height-13, 16, WHITE)
        if self.stage != 0 or 0 not in self.completed:
            canvas.create_text(width/2, height/2-15, text="Awaiting your work", fill=NAVY,
                               font=("Segoe UI", 20, "bold"))
            canvas.create_text(width/2, height/2+18, width=width-62, text=hint, fill=MUTED,
                               font=("Segoe UI", 11))
            return
        canvas.create_text(width/2, 77, text="Your measured shadow heights",
                           fill=NAVY, font=("Segoe UI", 14, "bold"))
        for index, (label, value, colour) in enumerate(zip(
                ("Summer · 60°", "Winter · 30°"), self.paper, ("#bd702c", "#4265cb"))):
            y = 124 + index * 87
            number = float(value)
            canvas.create_text(33, y, anchor="w", text=label, fill=NAVY,
                               font=("Segoe UI", 12, "bold"))
            canvas.create_text(width-33, y, anchor="e", text=f"{number:g} / 12 cm",
                               fill=colour, font=("Segoe UI", 11, "bold"))
            self.rounded_box(33, y+17, width-33, y+31, 7, "#e5ebf5")
            bar = (width-66) * number / 12 * self.reveal
            if bar >= 14:
                self.rounded_box(33, y+17, 33+bar, y+31, 7, colour)

    def draw(self, _event=None):
        canvas = self.canvas
        canvas.delete("all")
        self.day_arcs.clear()
        width, height = canvas.winfo_width(), canvas.winfo_height()
        length = round(self.length.get()) if self.stage in (1, 2) else 40
        captions = ("Fixed model board   4 cm", f"Board length   {length} cm" if 1 in self.completed else "Geometry controls locked", f"Current board   {length} cm" if 2 in self.completed else "Design controls locked")
        self.length_text.configure(text=captions[self.stage])
        if width < 300 or height < 200:
            return
        if self.stage == 0 or self.stage not in self.completed:
            self.draw_stage_preview(width, height)
            return
        daylight = self.stage == 2 and self.day_angles is not None
        title = "Shadow geometry" if self.stage == 1 else "Season comparison"
        canvas.create_text(15, 19, anchor="w", text=title,
                           fill=NAVY, font=("Segoe UI", 13, "bold"))
        col = width / 2
        scale = min(col / 236, (height - 178) / 225)
        for index, (season, angle) in enumerate(zip(("Summer", "Winter"), ANGLES)):
            x = index * col
            azimuth = 0
            if daylight:
                angle, azimuth = self.day_angles[self.day_tick][index]
            slope = math.tan(math.radians(angle)) / math.cos(math.radians(azimuth))
            warm = index == 0
            tint = "#fff9ee" if warm else "#f1f5ff"
            accent = "#b76519" if warm else "#4265cb"
            self.rounded_box(x + 12, 46, x + col - 7, height - 46, 15, "#dce4f0")
            self.rounded_box(x + 9, 43, x + col - 10, height - 49, 15, tint)
            self.rounded_box(x + 24, 55, x + 37, 68, 6, accent)
            canvas.create_text(x + 46, 62, anchor="w", text=season,
                               fill=NAVY, font=("Segoe UI", 15, "bold"))
            canvas.create_text(x + col - 23, 63, anchor="e", text=f"{angle:.0f}° / {azimuth:+.0f}°" if daylight else f"{angle}°",
                               fill=accent, font=("Segoe UI", 12, "bold"))
            fraction = min(1, length * slope / HEIGHT) if daylight else shade_fraction(HEIGHT, length, angle)
            if self.stage == 2 and self.view.get() == "3D classroom":
                self.draw_classroom(x, col, height, length, slope, fraction, azimuth)
            else:
                wall = x + col * .23
                top = 104 + 83 * scale
                bottom = top + HEIGHT * scale
                tip = wall + length * scale
                shadow_end = top + fraction * HEIGHT * scale * (self.reveal if self.stage == 1 else 1)
                canvas.create_rectangle(wall-8, top, wall+8, bottom, fill=SUN, outline="")
                if fraction:
                    canvas.create_rectangle(wall-8, top, wall+8, shadow_end, fill=SHADOW, outline="")
                canvas.create_line(wall, top, tip, top, fill=NAVY, width=5)
                ray_run = min(45 * scale, (top - 86) / slope)
                ray_drop = min(length * scale * slope, HEIGHT * scale)
                canvas.create_line(tip + ray_run, top - ray_run * slope,
                                   tip - ray_drop / slope, top + ray_drop,
                                   fill=RAY, width=3, arrow="last")
            ratio = fraction if index == 0 else 1 - fraction
            target = SUMMER_MIN if index == 0 else WINTER_MIN
            metric = "shaded" if index == 0 else "in direct light"
            colour = TEAL if ratio >= target else "#a63d3b"
            canvas.create_text(x + col / 2, height - 101, text=f"{ratio:.1%} {metric}",
                               fill=colour, font=("Segoe UI", 16, "bold"))
            bar_left, bar_right = x + 25, x + col - 25
            bar_y = height - 83
            self.rounded_box(bar_left, bar_y, bar_right, bar_y + 6, 3, "#d9e2ef")
            filled = (bar_right - bar_left) * ratio
            if filled >= 6:
                self.rounded_box(bar_left, bar_y, bar_left + filled, bar_y + 6, 3, colour)
            mark = bar_left + (bar_right - bar_left) * target
            if not daylight:
                canvas.create_line(mark, bar_y-3, mark, bar_y+9, fill=NAVY, width=2)
            status = "Met" if ratio >= target else "Below target"
            if daylight:
                if self.view.get() == "3D classroom":
                    self.draw_day_arc(x, col, height - 120)
                status = "Drag the sun along the arc" if self.view.get() == "3D classroom" else "Use 3D classroom to rotate the sun"
            canvas.create_text(x + col / 2, height - 63, text=status if daylight else f"{status}   /   Target ≥ {target:.0%}",
                               fill=MUTED, font=("Segoe UI", 9))
        for fraction, colour, label in ((.05, NAVY, "Board"), (.27, RAY, "Light ray"),
                                        (.51, SHADOW, "Shadow"), (.74, SUN, "Direct light")):
            x = width * fraction
            canvas.create_rectangle(x, height-29, x+12, height-17, fill=colour, outline="")
            canvas.create_text(x+17, height-23, anchor="w", text=label, fill=NAVY)


    def rounded_box(self, x1, y1, x2, y2, radius, fill):
        points = (x1+radius,y1, x2-radius,y1, x2,y1, x2,y1+radius,
                  x2,y2-radius, x2,y2, x2-radius,y2, x1+radius,y2,
                  x1,y2, x1,y2-radius, x1,y1+radius, x1,y1)
        self.canvas.create_polygon(*points, smooth=True, splinesteps=16, fill=fill)

    def draw_classroom(self, x, width, height, length, slope, fraction, azimuth):
        """Draw a cutaway classroom with a window-height shading model."""
        canvas = self.canvas
        scale = min((width - 44) / 355, (height - 199) / 320)
        base_x = x + width * .39
        base_y = 84 + 222 * scale

        def project(u, depth, z):
            return (base_x + (u + .38 * depth) * scale,
                    base_y + (-.13 * u + .30 * depth - z) * scale)

        def polygon(vertices, fill, outline=""):
            coords = [coordinate for vertex in vertices for coordinate in project(*vertex)]
            canvas.create_polygon(*coords, fill=fill, outline=outline, width=1)

        def segment(a, b, **options):
            canvas.create_line(*project(*a), *project(*b), **options)

        def box(u, depth, z, w, d, h, top, side, front):
            z_top = z + h
            polygon(((u+w, depth, z), (u+w, depth+d, z),
                     (u+w, depth+d, z_top), (u+w, depth, z_top)), side)
            polygon(((u, depth+d, z), (u+w, depth+d, z),
                     (u+w, depth+d, z_top), (u, depth+d, z_top)), front)
            polygon(((u, depth, z_top), (u+w, depth, z_top),
                     (u+w, depth+d, z_top), (u, depth+d, z_top)), top, "#647e87")

        left, right, room_depth = -116, 116, 250
        ceiling = 165
        window_left, window_right, sill = -85, 5, 18
        window_top = sill + HEIGHT
        # Two walls and an open front reveal the interior and floor.
        polygon(((left, 0, 0), (right, 0, 0), (right, room_depth, 0),
                 (left, room_depth, 0)), "#dce4dc", "#9baeb1")
        polygon(((left, 0, 0), (right, 0, 0), (right, 0, ceiling),
                 (left, 0, ceiling)), "#edf3f6", "#a9bdc4")
        polygon(((left, 0, 0), (left, room_depth, 0), (left, room_depth, ceiling),
                 (left, 0, ceiling)), "#d3e2e9", "#a9bdc4")
        for depth in range(25, room_depth, 25):
            segment((left, depth, 0), (right, depth, 0), fill="#c6d4cd")
        for u in range(-90, right, 30):
            segment((u, 0, 0), (u, room_depth, 0), fill="#c6d4cd")

        lateral = math.tan(math.radians(azimuth))
        lit_height = HEIGHT * (1 - fraction)
        if lit_height > 0:
            near = min(room_depth, sill / slope)
            far = min(room_depth, (sill + lit_height) / slope)
            footprint = [(window_left+lateral*near, near), (window_right+lateral*near, near),
                         (window_right+lateral*far, far), (window_left+lateral*far, far)]
            for boundary, side in ((left, 1), (right, -1)):
                clipped = []
                for start, end in zip(footprint[-1:] + footprint[:-1], footprint):
                    start_in = side * (start[0]-boundary) >= 0
                    end_in = side * (end[0]-boundary) >= 0
                    if start_in != end_in:
                        t = (boundary-start[0]) / (end[0]-start[0])
                        clipped.append((boundary, start[1]+t*(end[1]-start[1])))
                    if end_in:
                        clipped.append(end)
                footprint = clipped
            if near < far and len(footprint) >= 3:
                polygon(tuple((u, depth, 0) for u, depth in footprint),
                        "#f7e7a5", "#d0b868")

        polygon(((window_left, 0, sill), (window_right, 0, sill),
                 (window_right, 0, window_top), (window_left, 0, window_top)), SUN, NAVY)
        if fraction:
            edge = sill + lit_height
            polygon(((window_left, 0, edge), (window_right, 0, edge),
                     (window_right, 0, window_top), (window_left, 0, window_top)), SHADOW)
        midpoint = (window_left + window_right) / 2
        segment((midpoint, 0, sill), (midpoint, 0, window_top), fill=WHITE)
        segment((window_left, 0, sill+60), (window_right, 0, sill+60), fill=WHITE)

        polygon(((24, 0, 55), (104, 0, 55), (104, 0, 118), (24, 0, 118)),
                "#205a55", "#78908d")
        segment((27, 1, 55), (102, 1, 55), fill="#9f7352", width=3)
        for u in (39, 63):
            segment((u, 1, 88), (u+15, 1, 88), fill="#b0dfd5")

        # Draw desks in depth order so nearer furniture covers farther pieces.
        for depth in (52, 118, 184):
            for u in (-56, 42):
                for leg_u in (u+3, u+36):
                    for leg_d in (depth+3, depth+19):
                        box(leg_u, leg_d, 0, 3, 3, 22, "#85949a", "#63757d", "#718289")
                box(u, depth, 22, 43, 25, 4, "#d8a878", "#ad764e", "#ba875a")
                box(u+12, depth+30, 11, 18, 13, 3, "#719caa", "#45646e", "#567c87")
                box(u+12, depth+40, 13, 18, 3, 12, "#719caa", "#45646e", "#567c87")

        if length:
            polygon(((window_left, 0, window_top), (window_right, 0, window_top),
                     (window_right, -length, window_top),
                     (window_left, -length, window_top)), NAVY)
            segment((window_left, -length, window_top), (window_right, -length, window_top),
                    fill=TEAL, width=3)
        # Trace the limiting ray from the board edge to the window or sill.
        ray_start = min(20, 23 / slope)
        ray_drop = min(HEIGHT, length * slope)
        segment((midpoint - (ray_drop/slope+ray_start)*lateral,
                 -length-ray_start, window_top+ray_start*slope),
                (midpoint, -length+ray_drop/slope, window_top-ray_drop),
                fill=RAY, width=2, arrow="last")


if __name__ == "__main__":
    root = tk.Tk()
    SunshadeLab(root, teacher="--teacher" in sys.argv)
    root.mainloop()
