import subprocess
import sys

subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "deep-translator"])

import requests
import threading
import random
import tkinter as tk
from tkinter import scrolledtext
from deep_translator import GoogleTranslator

# ─── Configuracion ────────────────────────────────────────────────────────────
FDA_BASE_URL = "https://api.fda.gov/drug/label.json"
MAX_CHARS    = 4999

C = {
    "bg":      "#0d0f1a",
    "bg2":     "#13162b",
    "bg3":     "#1a1f38",
    "card":    "#161929",
    "accent":  "#00d4ff",
    "accent2": "#7b61ff",
    "accent3": "#ff6b9d",
    "success": "#00ffaa",
    "warning": "#ffcc00",
    "danger":  "#ff4d6d",
    "text":    "#e8eaf6",
    "text2":   "#8892b0",
    "border":  "#2a2f52",
}

TABS = [
    ("indicaciones",  "INDICACIONES",  "#00d4ff", "#002a33"),
    ("sobredosis",    "SOBREDOSIS",    "#ffcc00", "#2a2200"),
    ("alertas",       "ALERTAS",       "#ff4d6d", "#2a0011"),
    ("interacciones", "INTERACCIONES", "#7b61ff", "#16103a"),
]

# ─── Logica FDA ───────────────────────────────────────────────────────────────
def traducir(texto, source="en", target="es"):
    try:
        return GoogleTranslator(source=source, target=target).translate(texto[:MAX_CHARS])
    except Exception:
        return texto

def extraer_campo(resultado, campo, etiqueta):
    valor = resultado.get(campo)
    if not valor or not isinstance(valor, list) or not valor[0].strip():
        return f"No hay informacion de {etiqueta} en esta etiqueta."
    return valor[0]

def consultar_fda(nombre_en):
    estrategias = [
        f'openfda.generic_name:"{nombre_en}"+openfda.brand_name:"{nombre_en}"',
        f'openfda.generic_name:"{nombre_en}"',
        f'openfda.brand_name:"{nombre_en}"',
    ]
    for query in estrategias:
        url = f"{FDA_BASE_URL}?search={query}&limit=1"
        try:
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            datos = r.json()
            if "results" in datos:
                return datos["results"][0]
        except requests.exceptions.HTTPError:
            try:
                if r.status_code == 404:
                    continue
            except Exception:
                pass
            return None
        except Exception:
            return None
    return None

# ─── Canvas de particulas ─────────────────────────────────────────────────────
class ParticleCanvas(tk.Canvas):
    def __init__(self, parent, pw, ph, **kw):
        super().__init__(parent, width=pw, height=ph,
                         highlightthickness=0, bd=0, **kw)
        self._pw    = pw
        self._ph    = ph
        self._alive = True
        self._pts   = [
            {
                "x":   random.uniform(0, pw),
                "y":   random.uniform(0, ph),
                "vx":  random.uniform(-0.4, 0.4),
                "vy":  random.uniform(-0.2, 0.2),
                "r":   random.uniform(1.0, 3.0),
                "col": random.choice([C["accent"], C["accent2"], C["accent3"]]),
            }
            for _ in range(36)
        ]
        self._loop()

    def _loop(self):
        if not self._alive:
            return
        self.delete("p")
        for p in self._pts:
            p["x"] = (p["x"] + p["vx"]) % self._pw
            p["y"] = (p["y"] + p["vy"]) % self._ph
            r = p["r"]
            self.create_oval(
                p["x"] - r, p["y"] - r,
                p["x"] + r, p["y"] + r,
                fill=p["col"], outline="", tags="p"
            )
        self.after(42, self._loop)

    def kill(self):
        self._alive = False

# ─── Barra de escaneo ─────────────────────────────────────────────────────────
class ScanBar(tk.Canvas):
    def __init__(self, parent, **kw):
        super().__init__(parent, height=3, highlightthickness=0,
                         bd=0, bg=C["bg"], **kw)
        self._pos   = 0.0
        self._alive = False
        self._job   = None

    def start(self):
        if self._alive:
            return
        self._alive = True
        self._pos   = 0.0
        self._tick()

    def stop(self):
        self._alive = False
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        self.delete("all")

    def _tick(self):
        if not self._alive:
            return
        self.delete("all")
        w = self.winfo_width() or 820
        x = int(self._pos * (w + 160)) - 80
        self.create_rectangle(x,      0, x + 100, 3, fill=C["accent"], outline="")
        self.create_rectangle(x + 25, 0, x + 75,  3, fill="white",     outline="")
        self._pos = (self._pos + 0.014) % 1.0
        self._job = self.after(16, self._tick)

# ─── Boton de pestana ─────────────────────────────────────────────────────────
class TabBtn(tk.Frame):
    def __init__(self, parent, label, color, bg_active, on_click):
        super().__init__(parent, bg=C["bg2"], cursor="hand2",
                         highlightthickness=0)
        self._color     = color
        self._bg_active = bg_active
        self._on_click  = on_click
        self._active    = False

        self._lbl = tk.Label(
            self, text=label,
            font=("Courier", 8, "bold"),
            bg=C["bg2"], fg=C["text2"],
            padx=16, pady=11
        )
        self._lbl.pack(fill="both", expand=True)

        self.bind("<Button-1>",      lambda e: self._on_click())
        self._lbl.bind("<Button-1>", lambda e: self._on_click())
        self.bind("<Enter>",         lambda e: self._hover(True))
        self._lbl.bind("<Enter>",    lambda e: self._hover(True))
        self.bind("<Leave>",         lambda e: self._hover(False))
        self._lbl.bind("<Leave>",    lambda e: self._hover(False))

    def _hover(self, on):
        if self._active:
            return
        bg = C["bg3"] if on else C["bg2"]
        self.config(bg=bg)
        self._lbl.config(bg=bg)

    def set_active(self, val):
        self._active = val
        bg = self._bg_active if val else C["bg2"]
        fg = self._color     if val else C["text2"]
        self.config(bg=bg,
                    highlightbackground=self._color if val else C["bg2"],
                    highlightthickness=1 if val else 0)
        self._lbl.config(bg=bg, fg=fg)

# ─── Aplicacion principal ─────────────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("XDD  //  XDDD")
        self.geometry("820x700")
        self.minsize(720, 580)
        self.configure(bg=C["bg"])
        self._tab_btns   = {}
        self._tab_frames = {}
        self._active_tab = "indicaciones"
        self._build()

    # ── construccion ──────────────────────────────────────────────────────────

    def _build(self):
        self._mk_header()
        self._mk_search()
        self._mk_scanbar()
        self._mk_status()
        self._mk_tabs()
        self._mk_content()
        self._mk_footer()
        self._switch("indicaciones")

    def _mk_header(self):
        outer = tk.Frame(self, bg=C["bg"], height=115)
        outer.pack(fill="x")
        outer.pack_propagate(False)

        # Canvas de particulas como fondo
        pc = ParticleCanvas(outer, pw=820, ph=115, bg=C["bg"])
        pc.place(x=0, y=0, relwidth=1, relheight=1)
        self._pcanvas = pc

        # Barra de acento izquierda
        tk.Frame(outer, bg=C["accent"], width=4).place(x=18, y=18, height=78)

        # Textos
        tk.Label(outer, text="buscador de medicamentos",
                 font=("Courier", 26, "bold"),
                 bg=C["bg"], fg=C["accent"]
                 ).place(x=32, y=14)

        tk.Label(outer, text="XDDD",
                 font=("Courier", 9),
                 bg=C["bg"], fg=C["text2"]
                 ).place(x=34, y=58)

        tk.Label(outer, text="v2.0  open data  real-time translation",
                 font=("Courier", 7),
                 bg=C["bg"], fg=C["border"]
                 ).place(x=34, y=80)

        # Badge derecho
        badge = tk.Frame(outer, bg=C["bg3"],
                         highlightbackground=C["accent2"],
                         highlightthickness=1)
        badge.place(relx=1.0, x=-138, y=24, width=118, height=52)
        tk.Label(badge, text="[ FDA ]",
                 font=("Courier", 10, "bold"),
                 bg=C["bg3"], fg=C["accent2"]
                 ).pack(pady=(6, 0))
        tk.Label(badge, text="open data",
                 font=("Courier", 7),
                 bg=C["bg3"], fg=C["text2"]
                 ).pack()

        # Lineas divisoras
        tk.Frame(self, bg=C["accent"], height=1).pack(fill="x")
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x")

    def _mk_search(self):
        wrap = tk.Frame(self, bg=C["bg2"], pady=16)
        wrap.pack(fill="x")

        inner = tk.Frame(wrap, bg=C["bg2"])
        inner.pack(fill="x", padx=22)

        tk.Label(inner, text="INGRESA EL MEDICAMENTO",
                 font=("Courier", 7, "bold"),
                 bg=C["bg2"], fg=C["text2"]
                 ).pack(anchor="w", pady=(0, 6))

        row = tk.Frame(inner, bg=C["bg2"])
        row.pack(fill="x")

        entry_border = tk.Frame(row, bg=C["accent"], padx=1, pady=1)
        entry_border.pack(side="left", fill="x", expand=True, padx=(0, 12))

        entry_bg = tk.Frame(entry_border, bg=C["bg3"])
        entry_bg.pack(fill="both")

        tk.Label(entry_bg, text=">",
                 font=("Courier", 12, "bold"),
                 bg=C["bg3"], fg=C["accent"]
                 ).pack(side="left", padx=(10, 4))

        self._entry = tk.Entry(
            entry_bg,
            font=("Courier", 12),
            bg=C["bg3"], fg=C["text"],
            insertbackground=C["accent"],
            relief="flat", bd=0,
        )
        self._entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self._entry.bind("<Return>", lambda e: self._buscar_click())
        self._entry.focus()

        self._btn = tk.Button(
            row, text="ESCANEAR",
            font=("Courier", 10, "bold"),
            bg=C["accent"], fg=C["bg"],
            relief="flat", bd=0,
            padx=18, pady=9,
            cursor="hand2",
            activebackground=C["accent2"],
            activeforeground=C["text"],
            command=self._buscar_click,
        )
        self._btn.pack(side="left")

    def _mk_scanbar(self):
        self._scanbar = ScanBar(self)
        self._scanbar.pack(fill="x")

    def _mk_status(self):
        sf = tk.Frame(self, bg=C["bg"], pady=5)
        sf.pack(fill="x", padx=22)

        self._lbl_status = tk.Label(
            sf,
            text="Sistema listo  -  escribe un medicamento y presiona ESCANEAR",
            font=("Courier", 8),
            bg=C["bg"], fg=C["text2"], anchor="w"
        )
        self._lbl_status.pack(side="left")

        self._lbl_drug = tk.Label(
            sf, text="",
            font=("Courier", 8, "bold"),
            bg=C["bg"], fg=C["accent"], anchor="e"
        )
        self._lbl_drug.pack(side="right")

    def _mk_tabs(self):
        bar = tk.Frame(self, bg=C["bg2"], height=44)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Frame(bar, bg=C["border"], width=1).pack(side="left", fill="y")

        for key, label, color, bg_active in TABS:
            btn = TabBtn(bar, label, color, bg_active,
                         on_click=lambda k=key: self._switch(k))
            btn.pack(side="left", fill="y")
            self._tab_btns[key] = btn
            tk.Frame(bar, bg=C["border"], width=1).pack(side="left", fill="y")

        tk.Frame(self, bg=C["border"], height=1).pack(fill="x")

    def _mk_content(self):
        self._content = tk.Frame(self, bg=C["bg"])
        self._content.pack(fill="both", expand=True)

        for key, label, color, bg_active in TABS:
            frame = tk.Frame(self._content, bg=C["bg"])

            sec_hdr = tk.Frame(frame, bg=bg_active, pady=7)
            sec_hdr.pack(fill="x", padx=18, pady=(12, 0))
            tk.Label(sec_hdr, text=f"  {label}",
                     font=("Courier", 9, "bold"),
                     bg=bg_active, fg=color
                     ).pack(side="left", padx=8)

            border = tk.Frame(frame, bg=color, padx=1, pady=1)
            border.pack(fill="both", expand=True, padx=18, pady=(6, 14))

            inner = tk.Frame(border, bg=C["card"])
            inner.pack(fill="both", expand=True)

            txt = scrolledtext.ScrolledText(
                inner,
                wrap="word",
                font=("Courier", 10),
                relief="flat", bd=0,
                bg=C["card"], fg=C["text"],
                insertbackground=color,
                selectbackground=color,
                selectforeground=C["bg"],
                padx=14, pady=12,
                state="disabled",
            )
            txt.pack(fill="both", expand=True)

            self._tab_frames[key] = (frame, txt)

    def _mk_footer(self):
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x")
        foot = tk.Frame(self, bg=C["bg"], pady=5)
        foot.pack(fill="x", padx=22)
        tk.Label(foot,
                 text="FDA Open Data  fda.gov  |  Solo fines informativos. No reemplaza diagnostico medico.",
                 font=("Courier", 7),
                 bg=C["bg"], fg=C["border"]
                 ).pack(side="left")
        tk.Label(foot, text="MedScan v2.0",
                 font=("Courier", 7, "bold"),
                 bg=C["bg"], fg=C["text2"]
                 ).pack(side="right")

    # ── logica de pestanas ────────────────────────────────────────────────────

    def _switch(self, key):
        self._active_tab = key
        for k, btn in self._tab_btns.items():
            btn.set_active(k == key)
        for k, (frame, _) in self._tab_frames.items():
            frame.pack_forget()
        self._tab_frames[key][0].pack(fill="both", expand=True)

    # ── logica de busqueda ────────────────────────────────────────────────────

    def _buscar_click(self):
        nombre = self._entry.get().strip()
        if not nombre:
            self._set_status("Ingresa el nombre de un medicamento.", C["warning"])
            return
        self._btn.config(state="disabled", bg=C["border"], fg=C["text2"])
        self._lbl_drug.config(text="")
        self._set_status("Traduciendo al ingles...", C["text2"])
        self._limpiar()
        self._scanbar.start()
        threading.Thread(target=self._worker, args=(nombre,), daemon=True).start()

    def _worker(self, nombre_es):
        try:
            nombre_en = traducir(nombre_es, source="es", target="en")
            self._set_status(f"Consultando FDA para: {nombre_en.upper()}...", C["text2"])

            resultado = consultar_fda(nombre_en)
            if resultado is None:
                self._set_status(
                    "No encontrado. Intenta con el nombre generico.", C["danger"])
                return

            nombre_oficial = resultado.get("openfda", {}).get(
                "generic_name", [nombre_en])[0].title()
            self._set_status(f"Traduciendo resultados para {nombre_oficial}...", C["text2"])

            datos = {
                "indicaciones":  traducir(extraer_campo(resultado, "indications_and_usage", "indicaciones")),
                "sobredosis":    traducir(extraer_campo(resultado, "overdosage",             "sobredosis")),
                "alertas":       traducir(extraer_campo(resultado, "warnings",               "alertas")),
                "interacciones": traducir(extraer_campo(resultado, "drug_interactions",      "interacciones")),
            }
            self.after(0, lambda: self._mostrar(nombre_oficial, datos))

        except Exception as e:
            self._set_status(f"Error inesperado: {e}", C["danger"])
        finally:
            self.after(0, self._finalizar)

    def _mostrar(self, nombre, datos):
        for key, (frame, txt) in self._tab_frames.items():
            txt.config(state="normal")
            txt.delete("1.0", "end")
            txt.insert("end", datos[key])
            txt.config(state="disabled")
        self._set_status("Resultado encontrado y traducido.", C["success"])
        self._lbl_drug.config(text=f"[ {nombre.upper()} ]")

    def _limpiar(self):
        for key, (frame, txt) in self._tab_frames.items():
            txt.config(state="normal")
            txt.delete("1.0", "end")
            txt.config(state="disabled")

    def _set_status(self, msg, color=None):
        self.after(0, lambda: self._lbl_status.config(
            text=msg, fg=color or C["text2"]))

    def _finalizar(self):
        self._scanbar.stop()
        self._btn.config(state="normal", bg=C["accent"], fg=C["bg"])

# ─── Punto de entrada ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()