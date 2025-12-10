import os
import sys
import json
import subprocess
import customtkinter as ctk
from tkinter import messagebox, filedialog

from inventory_core import write_inventory_csv

# ============================================================
#   Inventario TI - GUI
#   - Tema claro/oscuro con persistencia
#   - Botones estilo limpio sin "doble botón"
#   - Carpeta de inventario por defecto junto al .exe
#   - Íconos por tema + fallback a icon.ico
#   - Confirmación al cerrar
#   - ✅ Versión visible en UI
# ============================================================

# ---------------------------
# Versión del programa
# ---------------------------

APP_NAME = "Inventario TI"
APP_VERSION = "1.0.0"
APP_DISPLAY_NAME = f"{APP_NAME} - v{APP_VERSION}"

# ---------------------------
# Rutas correctas para Nuitka
# ---------------------------

def app_dir() -> str:
    """
    Carpeta real donde está el ejecutable final.

    Orden de preferencia:
    1) __compiled__.containing_dir (Nuitka standalone/onefile)
    2) sys.argv[0]
    3) sys.executable
    4) __file__ (modo normal)
    """
    # 1) Ruta oficial recomendada por Nuitka
    try:
        containing = __compiled__.containing_dir  # type: ignore[name-defined]
        if containing:
            return os.path.abspath(containing)
    except Exception:
        pass

    # 2) Fallbacks
    try:
        if sys.argv and sys.argv[0]:
            return os.path.dirname(os.path.abspath(sys.argv[0]))
    except Exception:
        pass

    try:
        return os.path.dirname(os.path.abspath(sys.executable))
    except Exception:
        pass

    return os.path.dirname(os.path.abspath(__file__))


def bundled_dir() -> str:
    """
    Carpeta interna donde Nuitka extrae recursos en onefile.
    Útil solo como fallback de lectura de imágenes.
    """
    try:
        return os.path.dirname(sys.executable)
    except Exception:
        return app_dir()


def find_image_file(name: str) -> str:
    """
    Busca primero al lado del exe (app_dir),
    si no existe, usa la carpeta extraída de onefile (bundled_dir).
    """
    for base in (app_dir(), bundled_dir()):
        p = os.path.join(base, "image", name)
        if os.path.isfile(p):
            return p
    return os.path.join(app_dir(), "image", name)


def config_path() -> str:
    # Guardar el estado del tema junto al exe real
    return os.path.join(app_dir(), "ui_config.json")


def icon_path_light() -> str:
    return find_image_file("inventario_light.ico")


def icon_path_dark() -> str:
    return find_image_file("inventario_dark.ico")


def icon_path_default() -> str:
    # Ícono general (fallback)
    return find_image_file("icon.ico")


# ✅ Carpeta por defecto junto al exe
DEFAULT_OUTPUT_DIR = os.path.join(app_dir(), "inventario")


class InventarioApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.output_dir = DEFAULT_OUTPUT_DIR
        self._running = False

        # --- Cargar tema guardado ---
        self.theme_mode = self.load_theme()  # "Light" o "Dark"

        # --- Aplicar tema ---
        ctk.set_appearance_mode(self.theme_mode)

        # Título incluye versión
        self.title(APP_DISPLAY_NAME)

        # Icono ventana según tema (con fallback)
        self.apply_window_icon()

        # Tamaño + centrado
        self.after(0, lambda: self.center_window(500, 300))

        # Confirmación al cerrar
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Layout base
        self.grid_columnconfigure(0, weight=1)

        # ---------------------------
        # Header: título + versión + toggle
        # ---------------------------
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, padx=20, pady=(18, 6), sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        header.grid_columnconfigure(1, weight=0)

        # Dos filas para dejar la versión bajo el título
        self.title_label = ctk.CTkLabel(
            header,
            text="Inventario de Equipos",
            font=ctk.CTkFont(size=22, weight="bold")
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        # self.version_label = ctk.CTkLabel(
        #     header,
        #     text=f"Versión {APP_VERSION}",
        #     font=ctk.CTkFont(size=11),
        # )
        # self.version_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Botón toggle tema (arriba derecha)
        self.theme_btn = ctk.CTkButton(
            header,
            text="",
            width=34,
            height=28,
            corner_radius=8,
            fg_color="transparent",
            command=self.toggle_theme,
            border_width=1
        )
        # ocupa el alto del header (2 filas)
        self.theme_btn.grid(row=0, column=1, rowspan=2, sticky="e")

        self.refresh_theme_button()

        # Subtitle
        self.subtitle = ctk.CTkLabel(
            self,
            text="Genera y agrega registros al archivo inventario.csv",
            font=ctk.CTkFont(size=13)
        )
        self.subtitle.grid(row=1, column=0, padx=20, pady=(0, 12), sticky="w")

        self.path_label = ctk.CTkLabel(
            self,
            text=f"Carpeta actual:\n{self.output_dir}",
            justify="left"
        )
        self.path_label.grid(row=2, column=0, padx=20, pady=(0, 12), sticky="w")

        # ---------------------------
        # Botones principales
        # ---------------------------
        btn_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        btn_frame.grid(row=3, column=0, padx=20, pady=(6, 6), sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        self.open_folder_btn = ctk.CTkButton(
            btn_frame,
            text="Abrir carpeta de inventario",
            command=self.open_output_folder
        )
        self.open_folder_btn.grid(row=0, column=0, padx=(0, 8), pady=8, sticky="ew")

        self.run_btn = ctk.CTkButton(
            btn_frame,
            text="Ejecutar inventario",
            command=self.run_inventory
        )
        self.run_btn.grid(row=0, column=1, padx=(8, 0), pady=8, sticky="ew")

        self.change_dir_btn = ctk.CTkButton(
            self,
            text="Cambiar carpeta...",
            height=28,
            corner_radius=8,
            command=self.choose_output_dir
        )
        self.change_dir_btn.grid(row=4, column=0, padx=20, pady=(2, 10))

        # centrado en una sola línea
        self.status = ctk.CTkLabel(
            self,
            text="",
            anchor="center",
            justify="center"
        )
        self.status.grid(row=5, column=0, padx=20, pady=(0, 10), sticky="ew")

        self.apply_theme_styles()

    # ---------------------------
    # Tema: guardar/cargar/toggle
    # ---------------------------
    def load_theme(self) -> str:
        try:
            p = config_path()
            if os.path.isfile(p):
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                mode = data.get("theme", "Light")
                return "Dark" if mode == "Dark" else "Light"
        except Exception:
            pass
        return "Light"

    def save_theme(self):
        try:
            with open(config_path(), "w", encoding="utf-8") as f:
                json.dump({"theme": self.theme_mode}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def apply_window_icon(self):
        # Ícono según tema
        try:
            if self.theme_mode == "Dark":
                self.iconbitmap(icon_path_dark())
            else:
                self.iconbitmap(icon_path_light())
            return
        except Exception:
            pass

        # fallback general
        try:
            self.iconbitmap(icon_path_default())
        except Exception:
            pass

    def refresh_theme_button(self):
        if self.theme_mode == "Light":
            self.theme_btn.configure(
                text="🌙",
                text_color="black",
                hover_color="#DADADA",
                border_color="#BDBDBD",
                fg_color="transparent"
            )
        else:
            self.theme_btn.configure(
                text="☀️",
                text_color="white",
                hover_color="#3A3A3A",
                border_color="#5A5A5A",
                fg_color="transparent"
            )

    def toggle_theme(self):
        self.theme_mode = "Dark" if self.theme_mode == "Light" else "Light"
        ctk.set_appearance_mode(self.theme_mode)

        self.apply_window_icon()
        self.refresh_theme_button()
        self.apply_theme_styles()
        self.save_theme()

    def apply_theme_styles(self):
        # Estilos coherentes para Light y Dark.
        if self.theme_mode == "Light":
            main_style = {
                "height": 40,
                "corner_radius": 10,
                "fg_color": "#4B4B4B",
                "hover_color": "#5C5C5C",
                "text_color": "white",
                "border_width": 0,
                "bg_color": "transparent",
            }
            small_style = {
                "fg_color": "#4B4B4B",
                "hover_color": "#5C5C5C",
                "text_color": "white",
                "border_width": 0,
            }
        else:
            main_style = {
                "height": 40,
                "corner_radius": 10,
                "fg_color": "#4B4B4B",
                "hover_color": "#5C5C5C",
                "text_color": "white",
                "border_width": 0,
                "bg_color": "transparent",
            }
            small_style = {
                "fg_color": "#2F2F2F",
                "hover_color": "#3A3A3A",
                "text_color": "white",
                "border_width": 0,
            }

        self.open_folder_btn.configure(**main_style)
        self.run_btn.configure(**main_style)
        self.change_dir_btn.configure(height=28, corner_radius=8, **small_style)

    # ---------------------------
    # Ventana
    # ---------------------------
    def center_window(self, ancho=500, alto=300):
        self.update_idletasks()
        x = (self.winfo_screenwidth() - ancho) // 2
        y = (self.winfo_screenheight() - alto) // 2
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        # Bloquear tamaño
        self.resizable(False, False)

    # ---------------------------
    # Cierre con confirmación
    # ---------------------------
    def on_close(self):
        try:
            self.withdraw()
            self.update_idletasks()

            resp = messagebox.askyesno(
                "Cerrar Inventario",
                "¿Está seguro de cerrar el inventario?",
                parent=self
            )

            if resp:
                self.save_theme()
                self.destroy()
            else:
                self.deiconify()
                self.lift()
                self.focus_force()

        except Exception:
            self.destroy()

    # ---------------------------
    # Carpeta
    # ---------------------------
    def refresh_path_label(self):
        self.path_label.configure(text=f"Carpeta actual:\n{self.output_dir}")

    def choose_output_dir(self):
        new_dir = filedialog.askdirectory(
            initialdir=self.output_dir,
            title="Seleccionar carpeta de inventario"
        )
        if new_dir:
            self.output_dir = new_dir
            self.refresh_path_label()

    def open_output_folder(self):
        os.makedirs(self.output_dir, exist_ok=True)
        try:
            os.startfile(self.output_dir)
        except Exception:
            try:
                subprocess.Popen(["explorer", self.output_dir])
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo abrir la carpeta.\n{e}")

    # ---------------------------
    # Inventario
    # ---------------------------
    def run_inventory(self):
        if self._running:
            return
        self._running = True

        original_run_text = self.run_btn.cget("text")

        self.status.configure(text="Ejecutando inventario...")
        self.run_btn.configure(text="Ejecutando...", hover=False)
        self.update_idletasks()

        try:
            csv_path = write_inventory_csv(self.output_dir)
            self.status.configure(text="Inventario finalizado.")

            messagebox.showinfo(
                "Proceso completado",
                f"Información obtenida correctamente.\n\nArchivo:\n{csv_path}"
            )

        except Exception as e:
            self.status.configure(text="Ocurrió un error.")
            messagebox.showerror(
                "Error",
                f"No se pudo generar el inventario.\n\nDetalle:\n{e}"
            )

        finally:
            self.run_btn.configure(text=original_run_text, hover=True)
            self._running = False


if __name__ == "__main__":
    app = InventarioApp()
    app.mainloop()
