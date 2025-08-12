from cx_Freeze import setup, Executable
import sys

# ✅ Aquí sí incluyes config.py como archivo externo
include_files = ["config.py"]

# Paquetes que cx_Freeze debe empaquetar
include_packages = ["mysql", "mysql.connector", "tkinter", "os", "time"]

# Configuración de base para apps con ventana (sin consola)
base = "Win32GUI" if sys.platform == "win32" else None

setup(
    name="CRM AREA COMERCIAL",
    version="1.0",
    description="Sistema completo con MySQL y Tkinter",
    options={
        "build_exe": {
            "packages": include_packages,
            "include_files": include_files,
            "include_msvcr": True,  # Incluye runtime de Microsoft (para Windows)
        }
    },
    executables=[Executable("main.py", base=base)]
)
