# Inventario TI 🧾💻

Aplicación de inventario de equipos para Windows que genera y agrega registros a un archivo **`inventario.csv`**.  
Incluye interfaz moderna con **CustomTkinter**, soporte de **modo claro/oscuro** con persistencia, acceso rápido a la carpeta de inventario y ejecución en un clic.

> Diseñado para uso práctico en tareas de inventario TI y para distribución como ejecutable con **Nuitka**.

---

## ✨ Características

- ✅ **Interfaz gráfica moderna** (CustomTkinter).
- ✅ Generación y actualización automática de **`inventario.csv`**.
- ✅ Detecta información clave del equipo:
  - Nombre del equipo
  - Número de serie
  - Marca / Modelo
  - Tipo de equipo (Notebook/PC)
  - Windows y edición
  - BIOS y fabricante
  - Procesador
  - **RAM instalada real** (sumando módulos físicos)
  - Red LAN y Wi-Fi (con filtros para evitar adaptadores virtuales como Teredo)
- ✅ **Modo claro/oscuro** con botón en el header.
- ✅ Recuerda el tema utilizado en `ui_config.json`.
- ✅ Carpeta de inventario por defecto:
  - En desarrollo: junto al script
  - En ejecutable: **junto al `.exe`**
- ✅ Botones para:
  - **Abrir carpeta de inventario**
  - **Ejecutar inventario**
  - **Cambiar carpeta de salida**
- ✅ Confirmación al cerrar:
  - Oculta la ventana y pregunta si deseas cerrar
  - Si eliges "No", vuelve a mostrar la app

---

## 🧩 Estructura del proyecto

```txt
InventarioPython/
│
├─ inventory_gui.py
├─ inventory_core.py
├─ image/
│   ├─ icon.ico
│   ├─ inventario_light.ico
│   ├─ inventario_dark.ico
│   ├─ inventario_light.png
│   └─ inventario_dark.png
│
└─ (se genera automáticamente)
    ├─ inventario/
    │   └─ inventario.csv
    └─ ui_config.json


📦 Requisitos

Windows 10/11

Python 3.10 64-bit

Dependencias:

customtkinter

psutil

wmi

pywin32 (para win32com)

⚙️ Instalación (modo desarrollo)

Clona el repositorio:

git clone https://github.com/TU_USUARIO/TU_REPO.git
cd TU_REPO


Crea un entorno virtual:
python -m venv venv

Actívalo:
PowerShell
.\venv\Scripts\activate


Instala dependencias:
pip install -r requirements.txt


▶️ Ejecutar
python inventory_gui.py

🧾 Archivo de salida
El sistema crea o actualiza:
inventario/inventario.csv

Encabezados:

FechaRegistro, NombreEquipo, NumeroSerie, Marca, Modelo, TipoEquipo,
Windows, WindowsEdicion, BIOS, BIOSFabricante, Procesador,
RAM_GB_Instalada, LAN_Conexion, LAN_IP, LAN_MAC,
WIFI_Conexion, WIFI_IP, WIFI_MAC

🌓 Modo claro/oscuro

Por defecto: modo claro
Se puede alternar desde el botón del header.
El estado se guarda en:
ui_config.json

🧰 Compilación con Nuitka
✅ Recomendado: Standalone

.\venv\Scripts\activate

python -m nuitka `
  --onefile `
  --windows-console-mode=disable `
  --enable-plugin=tk-inter `
  --include-package=customtkinter `
  --include-package=psutil `
  --include-package=wmi `
  --include-package=win32com `
  --include-data-dir=image=image `
  --nofollow-import-to=win32com.test `
  --nofollow-import-to=unittest `
  --nofollow-import-to=setuptools `
  --windows-icon-from-ico=image\icon.ico `
  --output-dir=dist `
  inventory_gui.py


Salida:

dist\inventory_gui.dist\inventory_gui.exe

⚠️ Onefile
(Más cómodo, pero más propenso a alertas heurísticas)

.\venv\Scripts\activate

python -m nuitka `
  --standalone `
  --windows-console-mode=disable `
  --enable-plugin=tk-inter `
  --include-package=customtkinter `
  --include-package=psutil `
  --include-package=wmi `
  --include-package=win32com `
  --include-data-dir=image=image `
  --nofollow-import-to=win32com.test `
  --nofollow-import-to=unittest `
  --nofollow-import-to=setuptools `
  --windows-icon-from-ico=image\icon.ico `
  --output-dir=dist `
  inventory_gui.py

🛡️ Nota sobre antivirus

Este tipo de herramienta puede recibir alertas heurísticas porque:
consulta hardware/BIOS/serial
inspecciona adaptadores de red
utiliza WMI y librerías del sistema
se distribuye como ejecutable empaquetado

Para reducir falsos positivos:

preferir compilación standalone
agregar metadatos de versión
firmar digitalmente el ejecutable si es posible

🧪 Troubleshooting
RAM detectada incorrecta

Se utiliza suma de módulos físicos Win32_PhysicalMemory.
Si un equipo reporta valores inesperados, revisa:

módulos instalados
configuración BIOS
memoria reservada por iGPU
LAN muestra adaptadores virtuales

La detección filtra nombres típicos de túneles/virtualización.
Se puede ampliar la lista de exclusión en el core, si tu entorno tiene adaptadores especiales.

🗺️ Roadmap

 Exportación a JSON
 Registro de múltiples adaptadores activos
 Modo “inventario masivo” para redes corporativas
 Instalador con Inno Setup