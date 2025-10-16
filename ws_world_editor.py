import struct
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from dataclasses import dataclass

# === CONFIGURABLE OPTIONS ===
# You can freely edit or add new options here
ACTIVITIES = [
    "None",
    "Trading",
    "PvP",
    "High Risk",
    "Development",
]

LOCATIONS = {
    0: "Unknown",
    1: "United States",
    2: "United Kingdom",
    3: "Germany",
    4: "Netherlands",
    5: "Australia",
    6: "Canada",
}

PROPERTY_FLAGS = [
    (0x1, "Members"),
    (0x2, "Quick Chat"),
    (0x4, "PvP World"),
    (0x8, "Lootshare"),
    (0x10, "Dedicated Activity"),
    (0x20, "Bounty World"),
    (0x40, "PvP Arena"),
    (0x80, "High Level 1500"),
    (0x100, "Speedrun"),
    (0x200, "Existing Players"),
    (0x400, "Extra Hard Wilderness"),
    (0x800, "Dungeoneering"),
    (0x1000, "Instance Shard"),
    (0x2000, "Rentable"),
    (0x4000, "Last Man Standing"),
    (0x8000, "New Players"),
    (0x10000, "Beta World"),
    (0x20000, "Staff IP Only"),
    (0x40000, "High Level 2000"),
    (0x80000, "High Level 2400"),
    (0x100000, "VIP Only"),
    (0x200000, "Hidden"),
    (0x400000, "Legacy Only"),
    (0x800000, "EOC Only"),
    (0x1000000, "Behind Proxy"),
    (0x2000000, "No Save Mode"),
    (0x4000000, "Tournament"),
    (0x8000000, "Fresh Start"),
    (0x10000000, "High Level 1750"),
    (0x20000000, "Deadman"),
    (0x40000000, "Seasonal"),
    (0x80000000, "External Partner"),
]
KNOWN_PROPERTY_MASK = 0
for bit, _ in PROPERTY_FLAGS:
    KNOWN_PROPERTY_MASK |= bit


# === DATA CLASS ===
@dataclass
class World:
    id: int
    properties: int
    host: str
    activity: str
    location: int
    population: int


# === HELPERS ===
def describe_properties(mask: int) -> str:
    names = [label for bit, label in PROPERTY_FLAGS if mask & bit]
    unknown = mask & ~KNOWN_PROPERTY_MASK
    if unknown:
        names.append(f"Unknown 0x{unknown:X}")
    return ", ".join(names) if names else "Normal"


# === FILE HANDLING ===
def read_cstring(f):
    """Read a null-terminated UTF-8 string."""
    chars = []
    while True:
        c = f.read(1)
        if not c or c == b'\x00':
            break
        chars.append(c)
    return b''.join(chars).decode('utf-8')


def write_cstring(f, s):
    f.write(s.encode('utf-8') + b'\x00')


def read_world_list(filename):
    with open(filename, 'rb') as f:
        payload_size = struct.unpack('>I', f.read(4))[0]
        count = struct.unpack('>H', f.read(2))[0]
        worlds = []
        for _ in range(count):
            wid = struct.unpack('>H', f.read(2))[0]
            props = struct.unpack('>I', f.read(4))[0]
            host = read_cstring(f)
            activity = read_cstring(f)
            location = struct.unpack('>B', f.read(1))[0]
            population = struct.unpack('>h', f.read(2))[0]
            worlds.append(World(wid, props, host, activity, location, population))
        return worlds


def write_world_list(filename, worlds):
    buf = bytearray()
    buf.extend(struct.pack('>H', len(worlds)))
    for w in worlds:
        buf.extend(struct.pack('>H', w.id))
        buf.extend(struct.pack('>I', w.properties))
        buf.extend(w.host.encode('utf-8') + b'\x00')
        buf.extend(w.activity.encode('utf-8') + b'\x00')
        buf.extend(struct.pack('>B', w.location))
        buf.extend(struct.pack('>h', w.population))
    payload_size = len(buf)
    with open(filename, 'wb') as f:
        f.write(struct.pack('>I', payload_size))
        f.write(buf)


# === GUI APPLICATION ===
class WorldEditorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RSPS World List Editor (.ws)")
        self.geometry("800x420")
        self.resizable(False, False)

        self.worlds = []
        self.filename = None

        self.create_widgets()

    def create_widgets(self):
        frame = tk.Frame(self)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        # === World List ===
        self.world_listbox = tk.Listbox(frame, width=40, height=18, exportselection=False)
        self.world_listbox.grid(row=0, column=0, rowspan=8, sticky="ns")
        self.world_listbox.bind("<<ListboxSelect>>", self.on_select)

        # === Buttons ===
        tk.Button(frame, text="Load .ws", command=self.load_file).grid(row=0, column=1, padx=10, sticky="ew")
        tk.Button(frame, text="Save .ws", command=self.save_file).grid(row=1, column=1, padx=10, sticky="ew")
        tk.Button(frame, text="Add World", command=self.add_world).grid(row=2, column=1, padx=10, sticky="ew")
        tk.Button(frame, text="Remove World", command=self.remove_world).grid(row=3, column=1, padx=10, sticky="ew")

        # === Detail Fields ===
        details = tk.LabelFrame(frame, text="World Details")
        details.grid(row=0, column=2, rowspan=8, padx=10, sticky="nsew")

        self.var_id = tk.StringVar()
        self.var_host = tk.StringVar()
        self.var_activity = tk.StringVar(value=ACTIVITIES[0])
        self.var_location = tk.IntVar(value=0)
        self.var_population = tk.IntVar(value=0)
        ttk.Label(details, text="ID:").grid(row=0, column=0, sticky="e")
        ttk.Entry(details, textvariable=self.var_id).grid(row=0, column=1)

        ttk.Label(details, text="Host:").grid(row=1, column=0, sticky="e")
        ttk.Entry(details, textvariable=self.var_host, width=25).grid(row=1, column=1)

        ttk.Label(details, text="Activity:").grid(row=2, column=0, sticky="e")
        ttk.Combobox(details, textvariable=self.var_activity,
                     values=ACTIVITIES, width=22).grid(row=2, column=1)

        ttk.Label(details, text="Location:").grid(row=3, column=0, sticky="e")
        ttk.Combobox(details, textvariable=self.var_location,
                     values=list(LOCATIONS.keys()), width=22).grid(row=3, column=1)

        ttk.Label(details, text="Population:").grid(row=4, column=0, sticky="e")
        ttk.Entry(details, textvariable=self.var_population).grid(row=4, column=1)

        self.properties_frame = ttk.LabelFrame(details, text="World Flags")
        self.properties_frame.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(6, 4))
        self.property_vars = {}
        for idx, (bit, label) in enumerate(PROPERTY_FLAGS):
            var = tk.BooleanVar(value=False)
            chk = ttk.Checkbutton(
                self.properties_frame,
                text=label,
                variable=var,
                command=self.update_properties_mask_display,
            )
            r, c = divmod(idx, 2)
            chk.grid(row=r, column=c, sticky="w", padx=2, pady=2)
            self.property_vars[bit] = var

        self.var_properties_mask = tk.StringVar(value="0 (0x0)")
        ttk.Label(details, text="Properties mask:").grid(row=6, column=0, sticky="e", pady=(6, 0))
        ttk.Entry(
            details,
            textvariable=self.var_properties_mask,
            state="readonly",
        ).grid(row=6, column=1, sticky="ew", pady=(6, 0))

        tk.Button(details, text="Apply Changes", command=self.update_selected_world).grid(
            row=7, column=0, columnspan=2, pady=8
        )
        details.columnconfigure(1, weight=1)

    # === Utility Functions ===
    def refresh_listbox(self):
        self.world_listbox.delete(0, tk.END)
        for w in self.worlds:
            loc_name = LOCATIONS.get(w.location, f"Loc {w.location}")
            properties_text = describe_properties(w.properties)
            self.world_listbox.insert(
                tk.END,
                f"ID {w.id}: {w.host} | {w.activity} | {loc_name} | {properties_text}",
            )

    def on_select(self, event):
        sel = self.world_listbox.curselection()
        if not sel:
            return
        w = self.worlds[sel[0]]
        self.var_id.set(str(w.id))
        self.var_host.set(w.host)
        self.var_activity.set(w.activity)
        self.var_location.set(w.location)
        self.var_population.set(w.population)
        self.set_properties_mask(w.properties)

    # === File Actions ===
    def load_file(self):
        path = filedialog.askopenfilename(filetypes=[("World List", "*.ws")])
        if not path:
            return
        self.filename = path
        self.worlds = read_world_list(path)
        self.refresh_listbox()
        messagebox.showinfo("Loaded", f"Loaded {len(self.worlds)} worlds from {path}")

    def save_file(self):
        if not self.filename:
            path = filedialog.asksaveasfilename(defaultextension=".ws")
            if not path:
                return
            self.filename = path
        write_world_list(self.filename, self.worlds)
        messagebox.showinfo("Saved", f"Saved {len(self.worlds)} worlds to {self.filename}")

    # === CRUD Actions ===
    def add_world(self):
        new_world = World(999, 0, "127.0.0.1", "Development", 0, 0)
        self.worlds.append(new_world)
        self.refresh_listbox()
        self.world_listbox.selection_clear(0, tk.END)
        self.world_listbox.selection_set(tk.END)
        self.on_select(None)

    def remove_world(self):
        sel = self.world_listbox.curselection()
        if not sel:
            messagebox.showwarning("Select", "Please select a world to remove.")
            return
        index = sel[0]
        del self.worlds[index]
        self.refresh_listbox()
        if self.worlds:
            new_index = min(index, len(self.worlds) - 1)
            self.world_listbox.selection_clear(0, tk.END)
            self.world_listbox.selection_set(new_index)
            self.world_listbox.activate(new_index)
            self.world_listbox.see(new_index)
            self.on_select(None)
        else:
            self.clear_details()

    def update_selected_world(self):
        sel = self.world_listbox.curselection()
        if not sel:
            messagebox.showwarning("Select", "Please select a world to update.")
            return
        i = sel[0]
        # Update world with new field values
        self.worlds[i] = World(
            id=int(self.var_id.get()),
            properties=self.compute_properties_mask(),
            host=self.var_host.get(),
            activity=self.var_activity.get(),
            location=int(self.var_location.get()),
            population=int(self.var_population.get()),
        )
        self.refresh_listbox()
        # Restore selection
        self.world_listbox.selection_set(i)
        self.world_listbox.activate(i)
        self.world_listbox.see(i)

    def compute_properties_mask(self) -> int:
        mask = 0
        for bit, var in self.property_vars.items():
            if var.get():
                mask |= bit
        return mask

    def set_properties_mask(self, mask: int):
        for bit, var in self.property_vars.items():
            var.set(bool(mask & bit))
        self.update_properties_mask_display()

    def update_properties_mask_display(self):
        mask = self.compute_properties_mask()
        self.var_properties_mask.set(f"{mask} (0x{mask:X})")

    def clear_details(self):
        self.var_id.set("")
        self.var_host.set("")
        self.var_activity.set(ACTIVITIES[0])
        self.var_location.set(0)
        self.var_population.set(0)
        self.set_properties_mask(0)


# === MAIN ENTRY POINT ===
if __name__ == "__main__":
    app = WorldEditorApp()
    app.mainloop()
