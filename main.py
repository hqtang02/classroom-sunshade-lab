"""Urban Rescue Lab desktop application."""
import json
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from engine import HOMES, LOCATIONS, ORIGINS, SIZE, make_city, to_cell

STAGES = ("Paper Modelling", "Digital Modelling", "Shortest Path")
STARTERS = {
    2: """def is_valid_move(city_map, row, col):
    # Check bounds before indexing. 0 is blocked.
    pass
""",
    3: """def find_shortest_path(city_map, start, target):
    # deque is available. Use is_valid_move for neighbours.
    # Record parents and return the route, including both endpoints.
    # Return None if no route exists.
    pass
""",
}
LANDMARKS = {
    "Hospital": ("#be355d", "+"),
    "Fire Station": ("#bd4a25", "fire"),
    "Building A": ("#475569", "A"),
    "Building B": ("#475569", "B"),
    "Road Closure": ("#b42318", "closure"),
}
LANDMARKS.update({name: ("#166d59", "home") for name in HOMES})
INSTRUCTIONS = {
    1: "Plot the locations on the worksheet first. At 1:10,000, 1 cm represents 100 m. "
       "The origin is southwest, x points east and y points north. Then check your coordinates.",
    2: "Convert paper coordinates to Python indices: row = 10 - y and col = x. "
       "A cell stores 0 if blocked or 1 if passable. Write the movement check.",
    3: "Use BFS to minimise steps. Move north, south, east or west. "
       "After all tests pass, click a response station and then a residential estate.",
}



class Lab:
    def __init__(self, root):
        self.root = root
        root.title("Urban Rescue Lab | A Stage-Based Coding Lab")
        root.geometry("1200x740")
        root.minsize(1000, 650)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background="#eef3f8", foreground="#142b42",
                        font=("Segoe UI", 10))
        style.configure("TButton", padding=(9, 6))
        style.configure("Action.TButton", background="#12665d", foreground="white")
        style.map("Action.TButton", background=[("active", "#0b514a")])
        style.configure("Horizontal.TProgressbar", background="#168776", troughcolor="#dce7ee")
        style.configure("Header.TFrame", background="#132b43")
        style.configure("Header.TLabel", background="#132b43", foreground="white")
        style.configure("PaperHeader.TLabel", background="#17394e", foreground="white",
                        font=("Segoe UI", 9, "bold"), padding=(7, 5))
        for name, color in (("Light", "#ffffff"), ("Tint", "#eaf3f4")):
            style.configure(f"{name}.Paper.TLabel", background=color,
                            foreground="#17394e", padding=(7, 2))
        style.configure("Paper.TEntry", fieldbackground="#ffffff", padding=(3, 1))
        style.map("Paper.TEntry", bordercolor=[("focus", "#087e86")])
        self.reset()

    def reset(self):
        for child in self.root.winfo_children():
            child.destroy()
        self.stage = 1
        self.completed = set()
        self.coordinates = {}
        self.drafts = STARTERS.copy()
        self.accepted_move = ""
        self.path = None
        self.routes = {}
        self.bfs_code = None
        self.selected_origin = None
        self.marker_positions = {}
        self.feedback = {}
        self.entries = {name: ("", "") for name in LOCATIONS}
        self.running = False

        header = ttk.Frame(self.root, padding=(20, 13), style="Header.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="Urban Rescue Lab",
                  font=("Segoe UI", 21, "bold"), style="Header.TLabel").pack(side="left")
        self.reset_button = ttk.Button(header, text="Reset session", command=self.confirm_reset)
        self.reset_button.pack(side="right")

        body = ttk.Frame(self.root, padding=(12, 0, 12, 12))
        body.pack(fill="both", expand=True)
        self.nav = ttk.Frame(body, padding=(0, 8, 10, 0))
        self.nav.pack(side="left", fill="y")
        self.panel = ttk.Frame(body, padding=(12, 4, 0, 0), width=410)
        self.panel.pack(side="right", fill="y")
        self.panel.pack_propagate(False)
        map_panel = ttk.Frame(body, padding=(0, 8, 3, 0))
        map_panel.pack(side="left", fill="both", expand=True)
        dashboard = ttk.Frame(map_panel, padding=(12, 5), style="Header.TFrame")
        dashboard.pack(fill="x")
        self.route_title = tk.StringVar(value="Route dashboard")
        self.route_distance = tk.StringVar(value="— m")
        ttk.Label(dashboard, textvariable=self.route_title, style="Header.TLabel",
                  font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Label(dashboard, textvariable=self.route_distance, style="Header.TLabel",
                  font=("Segoe UI", 17, "bold")).pack(side="right")
        self.canvas = tk.Canvas(map_panel, background="#ffffff", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.canvas.bind("<Button-1>", self.select_endpoint)
        self.render()

    def confirm_reset(self):
        if messagebox.askyesno("Reset session", "Clear coordinates, code and progress?"):
            self.reset()

    def save(self):
        if self.stage == 1:
            self.entries = {name: (x.get(), y.get()) for name, (x, y) in self.inputs.items()}
        else:
            self.drafts[self.stage] = self.editor.get("1.0", "end-1c")

    def go(self, stage):
        self.save()
        self.stage = stage
        self.render()

    def navigation(self):
        for child in self.nav.winfo_children():
            child.destroy()
        maximum = min(3, len(self.completed) + 1)
        digital_completed = len(self.completed)
        percent = round(100 * digital_completed / 3)
        ttk.Label(self.nav, text=f"Course progress  {percent}%").pack(anchor="w")
        ttk.Progressbar(self.nav, maximum=3, value=digital_completed).pack(fill="x", pady=(3, 15))
        for number, name in enumerate(STAGES, 1):
            status = " · Done" if number in self.completed else ""
            label = f"{number}. {name}"
            button = ttk.Button(self.nav, text=label + status,
                                command=lambda step=number: self.go(step))
            button.pack(fill="x", pady=3)
            if number > maximum or number == self.stage or self.running:
                button.state(["disabled"])

    def render(self):
        self.navigation()
        for child in self.panel.winfo_children():
            child.destroy()
        ttk.Label(self.panel, text=STAGES[self.stage - 1],
                  font=("Segoe UI", 15, "bold")).pack(anchor="w")
        ttk.Label(self.panel, text=INSTRUCTIONS[self.stage], wraplength=385,
                  justify="left").pack(anchor="w", pady=(5, 8))
        if self.stage == 1:
            self.coordinate_form()
        else:
            self.code_form()
        ttk.Label(self.panel, text="Feedback").pack(anchor="w", pady=(5, 2))
        self.log = tk.Text(self.panel, height=7, wrap="word", font=("Segoe UI", 10))
        self.log.pack(fill="both", expand=True)
        self.show_feedback(self.feedback.get(self.stage, []))
        self.draw()

    def coordinate_form(self):
        form = ttk.Frame(self.panel)
        form.pack(fill="x", pady=(3, 0))
        form.columnconfigure(0, weight=1)
        for col, title in enumerate(("Location", "East (m)", "North (m)", "x", "y")):
            ttk.Label(form, text=title, style="PaperHeader.TLabel").grid(
                row=0, column=col, sticky="nsew")
        self.inputs = {}
        for row, (name, (east, north)) in enumerate(LOCATIONS.items(), 1):
            row_style = "Light.Paper.TLabel" if row % 2 else "Tint.Paper.TLabel"
            for col, value in enumerate((name, east, north)):
                ttk.Label(form, text=value, style=row_style).grid(
                    row=row, column=col, sticky="nsew")
            pair = tuple(ttk.Entry(form, width=4, style="Paper.TEntry", justify="center")
                         for _ in range(2))
            for col, (entry, value) in enumerate(zip(pair, self.entries[name]), 3):
                entry.grid(row=row, column=col, padx=3, pady=2)
                entry.insert(0, value)
                entry.bind("<Return>", self.check_coordinates)
            self.inputs[name] = pair
        ttk.Button(self.panel, text="Check coordinates", command=self.check_coordinates,
                   style="Action.TButton").pack(fill="x", pady=(8, 3))

    def check_coordinates(self, event=None):
        self.save()
        coordinates = {}
        errors = []
        for name, values in self.entries.items():
            try:
                point = tuple(map(int, values))
            except ValueError:
                errors.append(f"{name}: enter two whole numbers.")
                continue
            expected = tuple(value // 100 for value in LOCATIONS[name])
            if point != expected:
                errors.append(f"{name}: check the scale and axis directions.")
            else:
                coordinates[name] = point
        if not errors:
            self.coordinates = coordinates
            self.complete(1)
        self.show_feedback(errors or ["All coordinates are correct. Digital Modelling is unlocked."])
        self.draw()

    def code_form(self):
        frame = ttk.Frame(self.panel)
        frame.pack(fill="x", pady=(3, 4))
        self.editor = tk.Text(frame, height=13,
                              wrap="none", font=("Consolas", 10), undo=True)
        bar = ttk.Scrollbar(frame, orient="vertical", command=self.editor.yview)
        self.editor.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.editor.pack(fill="x")
        self.editor.insert("1.0", self.drafts[self.stage])
        self.editor.bind("<Tab>", self.indent)
        self.editor.edit_modified(False)
        self.editor.bind("<<Modified>>", self.code_edited)
        self.run_button = ttk.Button(self.panel, text="Run tests", command=self.run_tests, style="Action.TButton")
        self.run_button.pack(anchor="w")

    def clear_bfs_route(self):
        self.routes = {}
        self.bfs_code = None
        self.selected_origin = None
        self.path = None
        self.completed.discard(3)
        self.route_title.set("Route dashboard")
        self.route_distance.set("— m")
        self.navigation()

    def code_edited(self, event):
        if not event.widget.edit_modified():
            return
        event.widget.edit_modified(False)
        if self.stage == 3 and self.bfs_code is not None:
            if self.editor.get("1.0", "end-1c") != self.bfs_code:
                self.clear_bfs_route()
                self.show_feedback(["Code changed. Run the tests again to enable route selection."])
                self.draw()

    def select_endpoint(self, event):
        if self.stage != 3 or self.running:
            return
        endpoint = next((name for name, (x, y) in self.marker_positions.items()
                         if (event.x - x) ** 2 + (event.y - y) ** 2 <= 15 ** 2), None)
        if endpoint is None:
            return
        if not self.routes or self.editor.get("1.0", "end-1c") != self.bfs_code:
            self.show_feedback(["Pass all algorithm tests before selecting a route."])
            return
        if endpoint in ORIGINS:
            self.path = None
            self.selected_origin = endpoint
            self.route_title.set(f"{endpoint} → Select an estate")
            self.route_distance.set("— m")
        elif self.selected_origin:
            origin = self.selected_origin
            self.path = self.routes[origin][endpoint]
            self.selected_origin = None
            steps = len(self.path) - 1
            self.route_title.set(f"{origin} → {endpoint} · {steps} steps")
            self.route_distance.set(f"{steps * 100:,} m")
        else:
            self.show_feedback(["Choose Hospital or Fire Station first."])
        self.draw()

    def indent(self, event):
        self.editor.insert("insert", "    ")
        return "break"

    def complete(self, stage):
        self.completed.add(stage)
        self.navigation()

    def show_feedback(self, messages):
        self.feedback[self.stage] = messages
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("1.0", "\n\n".join(messages))
        self.log.configure(state="disabled")

    def run_tests(self):
        self.save()
        self.running = True
        self.navigation()
        self.run_button.state(["disabled"])
        self.reset_button.state(["disabled"])
        self.show_feedback(["Running tests…"])
        stage = self.stage
        tested_draft = self.drafts[stage]
        if stage == 3:
            self.clear_bfs_route()
            self.draw()
        request = {
            "stage": stage, "city": make_city(self.coordinates),
            "journeys": {
                origin: {estate: (to_cell(*self.coordinates[origin]),
                                  to_cell(*self.coordinates[estate])) for estate in HOMES}
                for origin in ORIGINS
            },
            "code": (self.accepted_move + "\n\n" if stage > 2 else "") + self.drafts[stage],
        }
        import threading
        from queue import Queue, Empty
        results = Queue()

        def run():
            try:
                result = subprocess.run(
                    [sys.executable, str(Path(__file__).with_name("worker.py"))],
                    input=json.dumps(request), capture_output=True, encoding="utf-8",
                    timeout=4, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                response = json.loads(result.stdout) if result.returncode == 0 else None
                if response is None:
                    raise RuntimeError(result.stderr.strip()[:350] or "Runner exited unexpectedly.")
            except subprocess.TimeoutExpired:
                response = {"messages": ["Time limit exceeded. Check loops and whether visited cells are tracked."]}
            except (OSError, RuntimeError, ValueError) as error:
                response = {"messages": [f"Test runner: {error}"]}
            results.put(response)

        def poll():
            try:
                response = results.get_nowait()
            except Empty:
                self.root.after(80, poll)
                return
            self.running = False
            self.run_button.state(["!disabled"])
            self.reset_button.state(["!disabled"])
            self.navigation()
            if stage == 2 and response.get("passed"):
                if self.accepted_move != request["code"]:
                    self.clear_bfs_route()
                self.accepted_move = request["code"]
            if stage == 2 and response.get("passed"):
                self.complete(2)
            messages = response["messages"]
            if stage == 3:
                if response.get("passed") and self.editor.get("1.0", "end-1c") == tested_draft:
                    self.routes = response["routes"]
                    self.bfs_code = tested_draft
                    self.complete(3)
                    messages.insert(0, "Select Hospital or Fire Station, then an estate on the map.")
                elif response.get("passed"):
                    messages.insert(0, "Code changed during testing. Run the tests again.")
                else:
                    messages.insert(0, "Tests failed. Route selection is locked.")
            self.show_feedback(messages)
            self.draw()

        threading.Thread(target=run, daemon=True).start()
        poll()

    def draw(self):
        canvas = self.canvas
        canvas.delete("all")
        self.marker_positions.clear()
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 100 or height < 100:
            return
        spacing = (min(width - 78, height - 174)) / (SIZE - 1)
        left = (width - spacing * (SIZE - 1)) / 2
        top = (height - spacing * (SIZE - 1)) / 2 - 12

        def point(row, col):
            return left + col * spacing, top + row * spacing

        canvas.create_text(width / 2, 24, text=("Paper map · Scale 1:10,000" if not self.coordinates
                                 else "City grid · 100 m between nodes"),
                           fill="#17334c", font=("Segoe UI", 13, "bold"))
        if self.coordinates:
            canvas.create_rectangle(left, top, left + 10 * spacing, top + 10 * spacing,
                                    fill="#e5f2e7", outline="")
            for row, col in ((0, 2), (1, 3), (4, 0), (6, 5), (7, 7), (9, 0)):
                canvas.create_rectangle(*point(row, col), *point(row + 1, col + 2),
                                        fill="#d5e8f3", outline="")
        for i in range(SIZE):
            x, y = point(i, i)
            canvas.create_line(*point(i, 0), *point(i, SIZE - 1), fill="#c6d5e0")
            canvas.create_line(*point(0, i), *point(SIZE - 1, i), fill="#c6d5e0")
            canvas.create_text(x, top + 10 * spacing + 14, text=i)
            canvas.create_text(left - 16, y, text=10 - i)
        bottom = top + 10 * spacing
        canvas.create_text(width / 2, bottom + 33, text="x · East")
        canvas.create_text(left - 29, height / 2 - 12, text="y · North", angle=90)
        if not self.coordinates:
            canvas.create_rectangle(14, bottom + 44, width - 14, bottom + 87,
                                    fill="#e4f3ef", outline="")
            canvas.create_text(width / 2, bottom + 65, width=width - 40,
                               text="Plot the worksheet first. Then enter x and y to reveal the city.",
                               fill="#12584f", font=("Segoe UI", 9, "bold"))
            return

        path = self.path if self.stage == 3 else None
        if path and len(path) > 1:
            line = [coord for cell in path for coord in point(*cell)]
            canvas.create_line(*line, fill="white", width=8, joinstyle="round")
            canvas.create_line(*line, fill="#087e86", width=5, joinstyle="round")
        for name, coordinates in self.coordinates.items():
            x, y = point(*to_cell(*coordinates))
            if name in ORIGINS or name in HOMES:
                self.marker_positions[name] = (x, y)
                canvas.create_text(x, y + 18, text=name, fill="#17334c",
                                   font=("Segoe UI", 8, "bold"))
            if name == self.selected_origin:
                canvas.create_oval(x - 15, y - 15, x + 15, y + 15,
                                   outline="#087e86", width=3)
            self.draw_marker(x, y, name)
        canvas.create_text(width / 2, bottom + 57, width=width - 20,
                           text="Buildings and the road closure block travel.")
        canvas.create_text(width / 2, bottom + 77, width=width - 20,
                           text="Teal line: shortest route  ·  One step: 100 m")

    def draw_marker(self, x, y, name):
        canvas = self.canvas
        color, symbol = LANDMARKS[name]
        if symbol in ("!", "closure"):
            canvas.create_polygon(x, y - 11, x + 10, y + 8, x - 10, y + 8,
                                  fill=color, outline="white")
            mark = "!" if symbol == "!" else "-"
            canvas.create_text(x, y + 2, text=mark, fill="white",
                               font=("Segoe UI", 9, "bold"))
            return
        canvas.create_rectangle(x - 9, y - 9, x + 9, y + 9, fill=color, outline="white")
        if symbol == "home":
            canvas.create_polygon(x - 6, y - 1, x, y - 6, x + 6, y - 1, fill="white")
            canvas.create_rectangle(x - 4, y - 1, x + 4, y + 5, fill="white", outline="")
        elif symbol == "fire":
            canvas.create_polygon(x, y - 7, x + 5, y, x + 4, y + 5, x - 4, y + 5,
                                  x - 5, y + 1, x - 2, y - 2, fill="white")
        else:
            canvas.create_text(x, y, text=symbol, fill="white",
                               font=("Segoe UI", 10, "bold"))


if __name__ == "__main__":
    window = tk.Tk()
    Lab(window)
    window.mainloop()

