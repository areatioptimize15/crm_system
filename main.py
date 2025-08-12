import tkinter as tk
from tkinter import messagebox
import mysql.connector
from mysql.connector import Error
import config
import os
import importlib.util

# Cargar config.py externo (editable)
import sys
if getattr(sys, 'frozen', False):
    # Ejecutándose desde un ejecutable compilado
    base_path = sys._MEIPASS if hasattr(sys, "_MEIPASS") else os.path.dirname(sys.executable)
else:
    # Ejecutándose desde código fuente
    base_path = os.path.dirname(__file__)

config_path = os.path.join(base_path, "config.py")
spec = importlib.util.spec_from_file_location("config", config_path)
config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config)

# Usar valores del config externo
MARIADB_HOST = config.MARIADB_HOST
MARIADB_USER = config.MARIADB_USER
MARIADB_PASSWORD = config.MARIADB_PASSWORD
MARIADB_DATABASE = config.MARIADB_DATABASE

# Importar funciones de inicialización de la DB y metadatos
from db import inicializar_db, verificar_tabla_campo_metadata
from tema import * # Importar todas las constantes de tema.py
from utils import cerrar_todas_ventanas_secundarias # Asegúrate de tener utils.py

# Importar los módulos existentes (asegúrate de que estos archivos existan en tu proyecto)
# Si alguno de estos módulos no existe, descomenta o crea el archivo correspondiente.
# Por ejemplo, si no tienes 'modulo_llamadas_tesis_ingenierias.py', coméntalo o créalo.
try:
    from modulo_llamadas_tesis_ingenierias import abrir_modulo_llamadas_tesis_ingenierias
except ImportError:
    def abrir_modulo_llamadas_tesis_ingenierias(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Llamadas - TESIS INGENIERÍAS' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_llamadas_tesis_minas import abrir_modulo_llamadas_tesis_minas
except ImportError:
    def abrir_modulo_llamadas_tesis_minas(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Llamadas - TESIS MINAS' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_llamadas_tesis_civil import abrir_modulo_llamadas_tesis_civil
except ImportError:
    def abrir_modulo_llamadas_tesis_civil(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Llamadas - TESIS CIVIL' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_llamadas_tesis_mecelect import abrir_modulo_llamadas_tesis_mecelect
except ImportError:
    def abrir_modulo_llamadas_tesis_mecelect(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Llamadas - TESIS MEC-ELECT' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_llamadas_tesis_institute import abrir_modulo_llamadas_tesis_institute
except ImportError:
    def abrir_modulo_llamadas_tesis_institute(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Llamadas - TESIS INSTITUTE' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_llamadas_tesis_optimize import abrir_modulo_llamadas_tesis_optimize
except ImportError:
    def abrir_modulo_llamadas_tesis_optimize(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Llamadas - TESIS OPTIMIZE' no ha sido implementado aún.", parent=ventana)
try:
    from subida_numeros import abrir_subida_numeros # Nota: tu original usa 'abrir_subida_numeros'
except ImportError:
    def abrir_subida_numeros(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Subida de Números' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_confirmar_meets import abrir_modulo_confirmar_meets
except ImportError:
    def abrir_modulo_confirmar_meets(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Confirmar Meets' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_cita_meet import abrir_modulo_cita_meet
except ImportError:
    def abrir_modulo_cita_meet(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Cita Meet' no ha sido implementado aún.", parent=ventana)

print("Intentando importar modulo_validacion_cita_meet...")
try:
    from modulo_validacion_cita_meet import abrir_modulo_validacion_cita_meet
    print("✔ Módulo 'modulo_validacion_cita_meet' importado correctamente.")
except Exception as e:
    print(f"❌ ERROR al importar 'modulo_validacion_cita_meet': {e}")
    def abrir_modulo_validacion_cita_meet(ventana, user=None): 
        messagebox.showinfo("Módulo No Encontrado", "El módulo 'Validación Cita Meet' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_seguimiento_meet import abrir_modulo_seguimiento_meet
except ImportError:
    def abrir_modulo_seguimiento_meet(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Seguimiento Meet' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_cita_especialista import abrir_modulo_cita_especialista
except ImportError:
    def abrir_modulo_cita_especialista(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Cita con Especialista' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_validacion_cita_especialista import abrir_modulo_validacion_cita_especialista
except ImportError:
    def abrir_modulo_validacion_cita_especialista(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Validación Cita Especialista' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_seguimiento_citas_especialista import abrir_modulo_seguimiento_citas_especialista
except ImportError:
    def abrir_modulo_seguimiento_citas_especialista(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Seguimiento Citas Especialista' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_seguimiento_contrato_sin_firma import abrir_modulo_seguimiento_contrato_sin_firma
except ImportError:
    def abrir_modulo_seguimiento_contrato_sin_firma(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Seguimiento Contrato Sin Firma' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_explicacion_contrato import abrir_modulo_explicacion_contrato
except ImportError:
    def abrir_modulo_explicacion_contrato(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Explicación de Contrato' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_validacion_explicacion_contrato import abrir_modulo_validacion_explicacion_contrato
except ImportError:
    def abrir_modulo_validacion_explicacion_contrato(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Validación Explicación de Contrato' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_seguimiento_contrato_con_firma import abrir_modulo_seguimiento_contrato_con_firma
except ImportError:
    def abrir_modulo_seguimiento_contrato_con_firma(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Seguimiento Contrato Con Firma' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_venta_cerrada import abrir_modulo_venta_cerrada
except ImportError:
    def abrir_modulo_venta_cerrada(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'Venta Cerrada' no ha sido implementado aún.", parent=ventana)
try:
    from modulo_edicion_campos import abrir_modulo_edicion_campos
except ImportError:
    def abrir_modulo_edicion_campos(ventana, user=None): messagebox.showinfo("Módulo No Encontrado", "El módulo 'EDICIÓN DE CAMPOS' no ha sido implementado aún.", parent=ventana)


# Importar los nuevos módulos de gestión de usuarios
from login_screen import LoginScreen
from modulo_usuarios import abrir_modulo_usuarios
from modulo_asignacion_modulos import abrir_modulo_asignacion_modulos
from modulo_carga_masiva import abrir_modulo_carga_masiva
from modulo_auditoria import abrir_modulo_auditoria # ¡NUEVA IMPORTACIÓN!

class CRMApp:
    def __init__(self):
        self.ventana = tk.Tk()
        self.ventana.title("CRM - Sistema de Llamadas TESIS")
        self.ventana.attributes("-fullscreen", True)
        self.ventana.configure(bg=COLOR_FONDO)

        # Inicializar la base de datos y la tabla de metadatos
        inicializar_db()
        verificar_tabla_campo_metadata()

        self.logged_in_user = None # Almacenará la información del usuario logueado

        # Iniciar la pantalla de login
        self.login_app = LoginScreen(self.ventana)
        self.ventana.wait_window(self.login_app.login_window) # Esperar a que la ventana de login se cierre

        self.logged_in_user = self.login_app.get_logged_in_user()

        if not self.logged_in_user:
            try:
                if self.ventana.winfo_exists():
                    self.ventana.destroy()
            except tk.TclError:
                pass  # Ya fue destruida
            os._exit(0)

        # Configurar protocolo de cierre solo si el login fue exitoso
        self.ventana.protocol("WM_DELETE_WINDOW", self.salir_aplicacion)

        self.crear_interfaz_principal()

    def crear_interfaz_principal(self):
        # Limpiar cualquier widget anterior si se vuelve a llamar
        for widget in self.ventana.winfo_children():
            widget.destroy()

        # Crear Canvas principal para scroll
        canvas = tk.Canvas(self.ventana, bg=COLOR_FONDO, highlightthickness=0)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        # Scrollbar vertical
        scrollbar = tk.Scrollbar(self.ventana, orient="vertical", command=canvas.yview,
                                 bg=COLOR_FONDO, troughcolor=COLOR_FONDO,
                                 activebackground=COLOR_BOTON_HOVER)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        # Configurar canvas con scrollbar
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Frame scrollable principal
        scrollable_frame = tk.Frame(canvas, bg=COLOR_FONDO)
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        # Ajustar el tamaño de la ventana del canvas para que el scrollable_frame se ajuste al ancho
        # Y actualizar el scrollregion cuando el contenido del scrollable_frame cambie
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))) # <--- LÍNEA AÑADIDA/MODIFICADA

        # Header mejorado
        header_frame = tk.Frame(scrollable_frame, bg=COLOR_FONDO_SECUNDARIO, height=100)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        header_frame.pack_propagate(False)

        # Título principal mejorado
        tk.Label(header_frame, text="🏢 CRM ÁREA COMERCIAL - Optimize Outsourcing",
                 font=FUENTE_TITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=5)
        # Subtítulo
        tk.Label(header_frame, text="Sistema Integral de Relaciones con el Cliente",
                 font=FUENTE_SUBTITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO_SECUNDARIO).pack()
        tk.Label(header_frame, text=f"Usuario: {self.logged_in_user['username']}", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        # Frame principal para botones
        main_frame = tk.Frame(scrollable_frame, bg=COLOR_FONDO)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=50)
        # Frame para botones con mejor distribución
        frame_botones = tk.Frame(main_frame, bg=COLOR_FONDO)
        frame_botones.pack(expand=True)

        # Definir los módulos y sus funciones asociadas
        # Los nombres de los módulos deben coincidir exactamente con los textos de los botones en main.py
        # y con los nombres usados en modulo_asignacion_modulos.py
        self.modulos = {
            # Módulos antiguos (solo se les pasa la ventana principal)
            "Subida de Números": lambda: abrir_subida_numeros(self.ventana),
            "Confirmar Meets": lambda: abrir_modulo_confirmar_meets(self.ventana),
            "Cita Meet": lambda: abrir_modulo_cita_meet(self.ventana),
            "Validación Cita Meet": lambda: abrir_modulo_validacion_cita_meet(self.ventana),
            "Seguimiento Meet": lambda: abrir_modulo_seguimiento_meet(self.ventana),
            "Cita con Especialista": lambda: abrir_modulo_cita_especialista(self.ventana),
            "Validación Cita Especialista": lambda: abrir_modulo_validacion_cita_especialista(self.ventana),
            "Seguimiento Citas Especialista": lambda: abrir_modulo_seguimiento_citas_especialista(self.ventana),
            "Seguimiento Contrato Sin Firma": lambda: abrir_modulo_seguimiento_contrato_sin_firma(self.ventana),
            "Explicación de Contrato": lambda: abrir_modulo_explicacion_contrato(self.ventana),
            "Validación Explicación de Contrato": lambda: abrir_modulo_validacion_explicacion_contrato(self.ventana),
            "Seguimiento Contrato Con Firma": lambda: abrir_modulo_seguimiento_contrato_con_firma(self.ventana),
            "Venta Cerrada": lambda: abrir_modulo_venta_cerrada(self.ventana),
            "EDICIÓN DE CAMPOS": lambda: abrir_modulo_edicion_campos(self.ventana),
            "Llamadas - TESIS INGENIERÍAS": lambda: abrir_modulo_llamadas_tesis_ingenierias(self.ventana),
            "Llamadas - TESIS MINAS": lambda: abrir_modulo_llamadas_tesis_minas(self.ventana),
            "Llamadas - TESIS CIVIL": lambda: abrir_modulo_llamadas_tesis_civil(self.ventana),
            "Llamadas - TESIS MEC-ELECT": lambda: abrir_modulo_llamadas_tesis_mecelect(self.ventana),
            "Llamadas - TESIS INSTITUTE": lambda: abrir_modulo_llamadas_tesis_institute(self.ventana),
            "Llamadas - TESIS OPTIMIZE": lambda: abrir_modulo_llamadas_tesis_optimize(self.ventana),
            
            # Módulos nuevos (se les pasa la ventana principal Y el usuario logueado)
            "Gestión de Usuarios": lambda: abrir_modulo_usuarios(self.ventana, self.logged_in_user),
            "Asignación de Módulos": lambda: abrir_modulo_asignacion_modulos(self.ventana, self.logged_in_user),
            "Carga Masiva de Datos": lambda: abrir_modulo_carga_masiva(self.ventana, self.logged_in_user),
            "Auditoría de Llamadas": lambda: abrir_modulo_auditoria(self.ventana, self.logged_in_user), # ¡NUEVA ENTRADA!
        }

        # Obtener permisos del usuario logueado
        user_id = self.logged_in_user['id']
        is_admin = self.logged_in_user['is_admin']
        permisos_usuario = self.obtener_permisos_usuario(user_id)

        # --- INICIO DE DEPURACIÓN (Mantengo esto para que puedas verificar) ---
        print(f"\n--- Verificación de Permisos para Usuario: {self.logged_in_user['username']} (ID: {user_id}, Admin: {bool(is_admin)}) ---")
        print(f"Permisos cargados de la DB para este usuario: {permisos_usuario}")
        print("Módulos que se intentarán mostrar:")
        # --- FIN DE DEPURACIÓN ---

        # Crear botones dinámicamente
        row_idx = 0
        col_idx = 0
        for nombre_modulo, funcion_modulo in self.modulos.items():
            should_display = False
            if is_admin == 1:
                should_display = True
            elif nombre_modulo in permisos_usuario:
                should_display = True
            
            # --- INICIO DE DEPURACIÓN ---
            print(f"  - '{nombre_modulo}': ¿Mostrar? {should_display}")
            # --- FIN DE DEPURACIÓN ---

            if should_display:
                btn = tk.Button(frame_botones, text=nombre_modulo, command=funcion_modulo,
                                bg=COLOR_BOTON, fg="white", font=FUENTE_BOTON,
                                width=50, height=3, relief=tk.RAISED, bd=3,
                                activebackground=COLOR_BOTON_HOVER, cursor="hand2")
                btn.grid(row=row_idx, column=col_idx, padx=10, pady=6)

                # Efectos hover mejorados
                def on_enter(e, button=btn, hcolor=COLOR_BOTON_HOVER):
                    button.config(bg=hcolor, relief=tk.SUNKEN)
                def on_leave(e, button=btn, ncolor=COLOR_BOTON):
                    button.config(bg=ncolor, relief=tk.RAISED)

                btn.bind("<Enter>", on_enter)
                btn.bind("<Leave>", on_leave)

                col_idx += 1
                if col_idx > 2: # 3 botones por fila
                    col_idx = 0
                    row_idx += 1

        # Botón de Salir del Sistema (siempre visible)
        btn_salir = tk.Button(frame_botones, text="❌ Salir del Sistema", command=self.salir_aplicacion,
                              bg=COLOR_BOTON_SALIR, fg="white", font=FUENTE_BOTON,
                              width=50, height=3, relief=tk.RAISED, bd=3,
                              activebackground=COLOR_BOTON_SALIR_HOVER, cursor="hand2")
        btn_salir.grid(row=row_idx, column=0, columnspan=3, pady=6) # Ocupa toda la fila
        btn_salir.bind("<Enter>", lambda e: btn_salir.config(bg=COLOR_BOTON_SALIR_HOVER, relief=tk.SUNKEN))
        btn_salir.bind("<Leave>", lambda e: btn_salir.config(bg=COLOR_BOTON_SALIR, relief=tk.RAISED))


        # Footer con información del sistema
        footer_frame = tk.Frame(scrollable_frame, bg=COLOR_FONDO_SECUNDARIO, height=60)
        footer_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=(20, 0))
        footer_frame.pack_propagate(False)

        tk.Label(footer_frame, text="🚀 CRM v8.0 Optimize Outsourcing",
                 font=("Segoe UI", 10), bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=20)
        # Habilitar scroll con rueda del mouse
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

    def obtener_permisos_usuario(self, user_id):
        conn = None
        permisos = set()
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD,
                charset='utf8mb4',
                collation='utf8mb4_unicode_ci'
            )
            cursor = conn.cursor()
            cursor.execute("SELECT module_name FROM permisos_modulos WHERE user_id = %s", (user_id,))
            for (module_name,) in cursor.fetchall():
                permisos.add(module_name)
        except Error as e:
            print(f"Error al obtener permisos del usuario: {e}")
        finally:
            if conn and conn.is_connected():
                cursor.close()
                conn.close()
        return permisos

    def salir_aplicacion(self):
        """Cierra la aplicación de forma segura"""
        if messagebox.askokcancel("Salir", "¿Está seguro que desea salir del sistema?"):
            cerrar_todas_ventanas_secundarias(self.ventana) # Cierra todas las ventanas secundarias abiertas
            self.ventana.quit()
            self.ventana.destroy()

    def ejecutar(self):
        """Inicia la aplicación"""
        self.ventana.mainloop()

if __name__ == "__main__":
    app = CRMApp()
    app.ejecutar()
print("Ruta actual:", os.getcwd())