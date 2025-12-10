import csv
import os
import platform
import socket
from dataclasses import dataclass, asdict
from datetime import datetime

# Dependencias opcionales con fallback
try:
    import psutil
except Exception:
    psutil = None

try:
    import wmi
except Exception:
    wmi = None

try:
    import winreg
except Exception:
    winreg = None


CSV_HEADERS = [
    "FechaRegistro",
    "NombreEquipo",
    "NumeroSerie",
    "Marca",
    "Modelo",
    "TipoEquipo",
    "Windows",
    "WindowsEdicion",
    "BIOS",
    "BIOSFabricante",
    "Procesador",
    "RAM_GB_Instalada",
    "LAN_Conexion",
    "LAN_IP",
    "LAN_MAC",
    "WIFI_Conexion",
    "WIFI_IP",
    "WIFI_MAC",
]


@dataclass
class InventoryRow:
    FechaRegistro: str = ""
    NombreEquipo: str = ""
    NumeroSerie: str = ""
    Marca: str = ""
    Modelo: str = ""
    TipoEquipo: str = ""
    Windows: str = ""
    WindowsEdicion: str = ""
    BIOS: str = ""
    BIOSFabricante: str = ""
    Procesador: str = ""
    RAM_GB_Instalada: str = ""
    LAN_Conexion: str = ""
    LAN_IP: str = ""
    LAN_MAC: str = ""
    WIFI_Conexion: str = ""
    WIFI_IP: str = ""
    WIFI_MAC: str = ""


# --------------------------
# Helpers WMI
# --------------------------

def _wmi_first(attr: str, cls_name: str, default: str = "") -> str:
    if not wmi:
        return default
    try:
        c = wmi.WMI()
        items = getattr(c, cls_name)()
        if not items:
            return default
        val = getattr(items[0], attr, default)
        if val is None:
            return default
        if isinstance(val, (list, tuple)) and val:
            return str(val[0])
        return str(val)
    except Exception:
        return default


def _wmi_first_obj(cls_name: str):
    if not wmi:
        return None
    try:
        c = wmi.WMI()
        items = getattr(c, cls_name)()
        return items[0] if items else None
    except Exception:
        return None


# --------------------------
# Windows edition/version
# --------------------------

def _read_windows_reg_value(path: str, name: str) -> str:
    if not winreg:
        return ""
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path)
        val, _ = winreg.QueryValueEx(key, name)
        winreg.CloseKey(key)
        return str(val)
    except Exception:
        return ""


def get_windows_info():
    """
    Devuelve (windows_version_simple, windows_edition_string)
    """
    base = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    product_name = _read_windows_reg_value(base, "ProductName")
    current_build = _read_windows_reg_value(base, "CurrentBuildNumber")
    edition_id = _read_windows_reg_value(base, "EditionID")

    win_simple = ""
    try:
        build_int = int(current_build) if current_build else 0
        if build_int >= 22000:
            win_simple = "11"
        elif build_int > 0:
            win_simple = "10"
    except Exception:
        pass

    if not win_simple:
        rel = platform.release()
        win_simple = rel if rel else ""

    win_edition = product_name or edition_id or ""
    return win_simple, win_edition


# --------------------------
# Tipo de equipo
# --------------------------

def detect_device_type():
    """
    Heurística simple:
    - Si hay batería -> Notebook/Portatil
    - Si no -> Desktop/PC
    """
    try:
        bat = _wmi_first_obj("Win32_Battery")
        if bat:
            return "Notebook/Portatil"
    except Exception:
        pass
    return "Desktop/PC"


# --------------------------
# RAM (mejorada)
# --------------------------

_GB = 1024 ** 3


def _bytes_to_gb_rounded(b: int) -> int:
    # Redondeo estable al GB más cercano
    try:
        return int((b + (_GB // 2)) // _GB)
    except Exception:
        return 0


def get_installed_ram_gb() -> str:
    """
    Intenta obtener RAM instalada real (sumando módulos físicos).
    Fallback a TotalPhysicalMemory o psutil si no hay WMI.
    """
    # 1) Sumatoria de módulos físicos (más exacto para 8/16/32 GB)
    if wmi:
        try:
            c = wmi.WMI()
            mems = c.Win32_PhysicalMemory()
            if mems:
                total = 0
                for m in mems:
                    cap = getattr(m, "Capacity", None)
                    if cap:
                        total += int(cap)
                gb = _bytes_to_gb_rounded(total)
                if gb > 0:
                    return str(gb)
        except Exception:
            pass

        # 2) Fallback: TotalPhysicalMemory
        try:
            total_mem = _wmi_first("TotalPhysicalMemory", "Win32_ComputerSystem", "")
            if total_mem:
                gb = _bytes_to_gb_rounded(int(total_mem))
                if gb > 0:
                    return str(gb)
        except Exception:
            pass

    # 3) Fallback final: psutil
    if psutil:
        try:
            total = int(psutil.virtual_memory().total)
            gb = _bytes_to_gb_rounded(total)
            if gb > 0:
                return str(gb)
        except Exception:
            pass

    return ""


# --------------------------
# Red (LAN/WIFI) mejorada
# --------------------------

_EXCLUDED_IFACE_KEYWORDS = [
    "teredo",
    "tunneling",
    "tunnel",
    "isatap",
    "loopback",
    "virtual",
    "vmware",
    "hyper-v",
    "hyperv",
    "bluetooth",
    "npcap",
    "wan miniport",
    "pppoe",
]


def _is_excluded_iface(name: str) -> bool:
    n = name.lower()
    return any(k in n for k in _EXCLUDED_IFACE_KEYWORDS)


def _is_wifi_name(name: str) -> bool:
    n = name.lower()
    return any(k in n for k in ["wi-fi", "wifi", "wireless", "wlan"])


def _is_lan_name(name: str) -> bool:
    n = name.lower()
    if _is_excluded_iface(name):
        return False
    return any(k in n for k in ["ethernet", "lan", "realtek", "intel", "gigabit"])


def _valid_mac(mac: str) -> bool:
    if not mac:
        return False
    m = mac.replace(":", "-").upper().strip()
    if m == "00-00-00-00-00-00":
        return False
    # Algunos túneles muestran cadenas largas de ceros
    if m.replace("-", "") == "0" * len(m.replace("-", "")):
        return False
    return True


def _get_ipv4_and_mac_for_iface(iface: str):
    if not psutil:
        return "", ""
    try:
        addrs = psutil.net_if_addrs().get(iface, [])
        ip = ""
        mac = ""
        for a in addrs:
            fam = getattr(a, "family", None)

            if fam == socket.AF_INET:
                ip = a.address or ""

            # MAC detection robusta
            if str(fam).endswith("AF_LINK") or fam == getattr(psutil, "AF_LINK", object()):
                mac = a.address or ""

            if not mac and isinstance(a.address, str):
                addr = a.address
                if len(addr) >= 11 and (":" in addr or "-" in addr):
                    # probable MAC
                    mac = addr

        return ip, mac
    except Exception:
        return "", ""


def _score_iface(name: str, ip: str, mac: str) -> int:
    score = 0
    if ip and "." in ip:
        score += 10
    if _valid_mac(mac):
        score += 5
    if _is_wifi_name(name):
        score += 3
    if _is_lan_name(name):
        score += 3
    return score


def get_network_info():
    """
    Retorna dict con:
      LAN_Conexion, LAN_IP, LAN_MAC,
      WIFI_Conexion, WIFI_IP, WIFI_MAC
    """
    result = {
        "LAN_Conexion": "",
        "LAN_IP": "",
        "LAN_MAC": "",
        "WIFI_Conexion": "",
        "WIFI_IP": "",
        "WIFI_MAC": "",
    }

    if not psutil:
        return result

    try:
        stats = psutil.net_if_stats()
        interfaces = list(stats.keys())

        active = []
        for name in interfaces:
            st = stats.get(name)
            if not st or not st.isup:
                continue
            if _is_excluded_iface(name):
                continue

            ip, mac = _get_ipv4_and_mac_for_iface(name)
            # si no tiene ni ip ni mac válida, no aporta mucho
            active.append((name, ip, mac, _score_iface(name, ip, mac)))

        # Separar candidatos
        wifi_candidates = [x for x in active if _is_wifi_name(x[0])]
        lan_candidates = [x for x in active if _is_lan_name(x[0])]

        # Si no se detectó LAN por nombre, tomar candidatos "no wifi"
        if not lan_candidates:
            lan_candidates = [x for x in active if not _is_wifi_name(x[0])]

        # Ordenar por score desc
        wifi_candidates.sort(key=lambda t: t[3], reverse=True)
        lan_candidates.sort(key=lambda t: t[3], reverse=True)

        if lan_candidates:
            name, ip, mac, _ = lan_candidates[0]
            # Evitar asignar algo tipo Teredo si colara por nombre raro
            if not _is_excluded_iface(name):
                result["LAN_Conexion"] = name
                result["LAN_IP"] = ip
                result["LAN_MAC"] = mac if _valid_mac(mac) else ""

        if wifi_candidates:
            name, ip, mac, _ = wifi_candidates[0]
            result["WIFI_Conexion"] = name
            result["WIFI_IP"] = ip
            result["WIFI_MAC"] = mac if _valid_mac(mac) else ""

    except Exception:
        pass

    return result


# --------------------------
# Recolección principal
# --------------------------

def collect_inventory() -> InventoryRow:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    nombre_equipo = platform.node() or ""

    serial = _wmi_first("SerialNumber", "Win32_BIOS", "")
    marca = _wmi_first("Manufacturer", "Win32_ComputerSystem", "")
    modelo = _wmi_first("Model", "Win32_ComputerSystem", "")

    bios_version = _wmi_first("SMBIOSBIOSVersion", "Win32_BIOS", "")
    bios_fabricante = _wmi_first("Manufacturer", "Win32_BIOS", "")

    procesador = _wmi_first("Name", "Win32_Processor", "")

    # ✅ RAM mejorada
    ram_gb = get_installed_ram_gb()

    tipo_equipo = detect_device_type()

    win_simple, win_edition = get_windows_info()

    net = get_network_info()

    row = InventoryRow(
        FechaRegistro=now,
        NombreEquipo=nombre_equipo,
        NumeroSerie=serial,
        Marca=marca,
        Modelo=modelo,
        TipoEquipo=tipo_equipo,
        Windows=win_simple,
        WindowsEdicion=win_edition,
        BIOS=bios_version,
        BIOSFabricante=bios_fabricante,
        Procesador=procesador,
        RAM_GB_Instalada=ram_gb,
        LAN_Conexion=net.get("LAN_Conexion", ""),
        LAN_IP=net.get("LAN_IP", ""),
        LAN_MAC=net.get("LAN_MAC", ""),
        WIFI_Conexion=net.get("WIFI_Conexion", ""),
        WIFI_IP=net.get("WIFI_IP", ""),
        WIFI_MAC=net.get("WIFI_MAC", ""),
    )

    return row


def write_inventory_csv(output_dir: str, filename: str = "inventario.csv") -> str:
    """
    Crea o agrega una fila en el CSV usando comillas en todos los campos.
    Retorna ruta final del archivo.
    """
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, filename)

    row = collect_inventory()
    data = asdict(row)

    file_exists = os.path.isfile(path)

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=CSV_HEADERS,
            quoting=csv.QUOTE_ALL
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({h: data.get(h, "") for h in CSV_HEADERS})

    return path
