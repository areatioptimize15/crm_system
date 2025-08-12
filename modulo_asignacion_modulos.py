from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error

from tema import *
from utils import cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll

class ModuloAsignacionModulos:
    def __init__(self, ventana_principal, logged_in_user):
        self.logged_in_user = logged_in_user

        # Solo el administrador puede acceder a este módulo
        if not self.logged_in_user or self.logged_in_user['is_admin'] != 1:
            messagebox.showerror("Acceso Denegado", "Solo los administradores pueden acceder a la asignación de módulos.")
            return

        cerrar_todas_ventanas_secundarias(ventana_principal)

        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Asignación de Módulos")
        self.ventana.attributes('-fullscreen', True)
        self.ventana.configure(bg=COLOR_FONDO)

        self.ventana.transient(ventana_principal)
        self.ventana.grab_set()

        self.canvas = tk.Canvas(self.ventana, bg=COLOR_FONDO, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar = tk.Scrollbar(self.ventana, orient="vertical", command=self.canvas.yview,
                                     bg=COLOR_FONDO, troughcolor=COLOR_FONDO,
                                     activebackground=COLOR_BOTON_HOVER)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollable_frame = tk.Frame(self.canvas, bg=COLOR_FONDO)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        def configure_scroll_region(event=None):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            canvas_width = self.canvas.winfo_width()
            self.canvas.itemconfig(self.canvas_window, width=canvas_width)
        self.scrollable_frame.bind('<Configure>', configure_scroll_region)
        self.canvas.bind('<Configure>', configure_scroll_region)
        def _on_mousewheel(event):
            try:
                if self.canvas.winfo_exists() and self.ventana.winfo_exists():
                    self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except (tk.TclError, AttributeError):
                pass
        self.canvas.bind_all("<MouseWheel>", _on_mousewheel)
        self._mousewheel_handler = _on_mousewheel

        self.modulos_disponibles = self.obtener_nombres_modulos() # Lista de nombres de módulos
        self.user_module_vars = {} # Para almacenar las IntVar de los checkboxes

        self.crear_interfaz()
        self.cargar_usuarios()

    def obtener_nombres_modulos(self):
        # Estos nombres deben coincidir exactamente con los textos de los botones en main.py
        return [
            "Subida de Números",
            "Confirmar Meets",
            "Cita Meet",
            "Validación Cita Meet",
            "Seguimiento Meet",
            "Cita con Especialista",
            "Validación Cita Especialista",
            "Seguimiento Citas Especialista",
            "Seguimiento Contrato Sin Firma",
            "Explicación de Contrato",
            "Validación Explicación de Contrato",
            "Seguimiento Contrato Con Firma",
            "Venta Cerrada",
            "EDICIÓN DE CAMPOS",
            "Llamadas - TESIS INGENIERÍAS",
            "Llamadas - TESIS MINAS",
            "Llamadas - TESIS CIVIL",
            "Llamadas - TESIS MEC-ELECT",
            "Llamadas - TESIS INSTITUTE",
            "Llamadas - TESIS OPTIMIZE",
            "Gestión de Usuarios", # Nuevo módulo
            "Asignación de Módulos", # Nuevo módulo
            "Carga Masiva de Datos", # Módulo de carga masiva
            "Auditoría de Llamadas" # ¡NUEVO MÓDULO DE AUDITORÍA!
        ]

    def crear_interfaz(self):
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        tk.Label(titulo_frame, text="🔐 ASIGNACIÓN DE MÓDULOS", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Controla el acceso de los usuarios a los módulos del sistema", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        main_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=2) # Más espacio para los módulos

        # Frame Izquierdo: Lista de Usuarios
        frame_izq = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        frame_izq.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        tk.Label(frame_izq, text="Seleccionar Usuario:", font=FUENTE_SUBTITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=10)
        
        lista_frame, self.lista_usuarios = crear_listbox_con_scroll(
            frame_izq,
            font=FUENTE_LISTA,
            height=15,
            bg=COLOR_LISTA,
            fg=COLOR_TEXTO,
            selectbackground=COLOR_SELECCION,
            selectforeground="white",
            activestyle="dotbox"
        )
        lista_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.lista_usuarios.bind("<<ListboxSelect>>", self.on_select_usuario)

        # Frame Derecho: Asignación de Módulos
        self.frame_der = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        self.frame_der.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        tk.Label(self.frame_der, text="Asignar Módulos:", font=FUENTE_SUBTITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=10)

        self.modulos_checkbox_frame = tk.Frame(self.frame_der, bg=COLOR_FONDO_SECUNDARIO)
        self.modulos_checkbox_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Crear checkboxes para cada módulo
        for i, modulo_name in enumerate(self.modulos_disponibles):
            var = tk.IntVar()
            cb = tk.Checkbutton(self.modulos_checkbox_frame, text=modulo_name, variable=var,
                                font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO,
                                selectcolor=COLOR_SELECCION, activebackground=COLOR_FONDO_SECUNDARIO,
                                anchor="w")
            cb.grid(row=i, column=0, sticky="ew", pady=2)
            self.modulos_checkbox_frame.grid_columnconfigure(0, weight=1)
            self.user_module_vars[modulo_name] = var

        # Botones de acción
        buttons_frame = tk.Frame(self.frame_der, bg=COLOR_FONDO_SECUNDARIO)
        buttons_frame.pack(pady=10)

        btn_guardar = tk.Button(buttons_frame, text="💾 Guardar Permisos", command=self.guardar_permisos,
                                bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=20)
        btn_guardar.pack(side=tk.LEFT, padx=5)
        btn_guardar.bind("<Enter>", lambda e: btn_guardar.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        btn_guardar.bind("<Leave>", lambda e: btn_guardar.config(bg=COLOR_BOTON_GUARDAR))

        btn_limpiar = tk.Button(buttons_frame, text="🧹 Limpiar Selección", command=self.limpiar_seleccion,
                                bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=20)
        btn_limpiar.pack(side=tk.LEFT, padx=5)
        btn_limpiar.bind("<Enter>", lambda e: btn_limpiar.config(bg=COLOR_BOTON_REFRESCAR_HOVER))
        btn_limpiar.bind("<Leave>", lambda e: btn_limpiar.config(bg=COLOR_BOTON_REFRESCAR))

        # Botón Regresar
        btn_frame_regresar = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        btn_frame_regresar.pack(pady=15)

        btn_regresar = tk.Button(btn_frame_regresar, text="🔙 Regresar al Menú Principal",
                                 command=self.cerrar_ventana, bg=COLOR_BOTON_SALIR, fg="white",
                                 font=FUENTE_BOTON, width=30, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_SALIR_HOVER)
        btn_regresar.pack()
        btn_regresar.bind("<Enter>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_regresar.bind("<Leave>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR))

    def cargar_usuarios(self):
        self.lista_usuarios.delete(0, tk.END)
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor()
                cursor.execute("SELECT id, username, is_admin FROM usuarios ORDER BY username ASC")
                usuarios = cursor.fetchall()
                for user_id, username, is_admin in usuarios:
                    admin_tag = " (ADMIN)" if is_admin == 1 else ""
                    self.lista_usuarios.insert(tk.END, f"{username}{admin_tag} (ID: {user_id})")
        except Error as e:
            messagebox.showerror("Error", f"Error al cargar usuarios: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def on_select_usuario(self, event):
        try:
            seleccion = self.lista_usuarios.curselection()
            if not seleccion:
                self.limpiar_seleccion()
                return

            indice = seleccion[0]
            texto_seleccionado = self.lista_usuarios.get(indice)
            user_id = int(texto_seleccionado.split("(ID: ")[1][:-1]) # Extraer ID del texto
            self.current_user_id = user_id # Guardar el ID del usuario seleccionado

            self.cargar_permisos_usuario(user_id)
        except Exception as e:
            messagebox.showerror("Error", f"Error al seleccionar usuario: {e}")

    def cargar_permisos_usuario(self, user_id):
        # Resetear todos los checkboxes
        for var in self.user_module_vars.values():
            var.set(0)

        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor()
                cursor.execute("SELECT module_name FROM permisos_modulos WHERE user_id = %s", (user_id,))
                permisos = cursor.fetchall()
                
                for (module_name,) in permisos:
                    if module_name in self.user_module_vars:
                        self.user_module_vars[module_name].set(1) # Marcar el checkbox si tiene permiso
        except Error as e:
            messagebox.showerror("Error", f"Error al cargar permisos del usuario: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def limpiar_seleccion(self):
        self.lista_usuarios.selection_clear(0, tk.END)
        self.current_user_id = None
        for var in self.user_module_vars.values():
            var.set(0)

    def guardar_permisos(self):
        if self.current_user_id is None:
            messagebox.showwarning("Advertencia", "Selecciona un usuario para asignar permisos.")
            return

        # No permitir que un no-ADMIN cambie los permisos del usuario ADMIN
        conn = mysql.connector.connect(
            host=MARIADB_HOST,
            database=MARIADB_DATABASE,
            user=MARIADB_USER,
            password=MARIADB_PASSWORD
        )
        cursor = conn.cursor()
        cursor.execute("SELECT username FROM usuarios WHERE id = %s", (self.current_user_id,))
        selected_username = cursor.fetchone()[0]
        conn.close()

        if selected_username == "ADMIN" and self.logged_in_user['username'] != "ADMIN":
            messagebox.showwarning("Advertencia", "Solo el usuario 'ADMIN' puede modificar los permisos de la cuenta 'ADMIN'.")
            return

        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor()
                
                # Eliminar todos los permisos existentes para el usuario
                cursor.execute("DELETE FROM permisos_modulos WHERE user_id = %s", (self.current_user_id,))
                
                # Insertar los nuevos permisos seleccionados
                for module_name, var in self.user_module_vars.items():
                    if var.get() == 1: # Si el checkbox está marcado
                        cursor.execute("INSERT INTO permisos_modulos (user_id, module_name) VALUES (%s, %s)",
                                       (self.current_user_id, module_name))
                
                conn.commit()
                messagebox.showinfo("Éxito", "Permisos guardados exitosamente.")
                self.cargar_permisos_usuario(self.current_user_id) # Recargar para confirmar
        except Error as e:
            messagebox.showerror("Error", f"Error al guardar permisos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cerrar_ventana(self):
        try:
            if hasattr(self, '_mousewheel_handler') and self.canvas.winfo_exists():
                self.canvas.unbind_all("<MouseWheel>")
        except (tk.TclError, AttributeError):
            pass

        try:
            self.ventana.grab_release()
            self.ventana.destroy()
        except (tk.TclError, AttributeError):
            pass

def abrir_modulo_asignacion_modulos(ventana_principal, logged_in_user):
    ModuloAsignacionModulos(ventana_principal, logged_in_user)
