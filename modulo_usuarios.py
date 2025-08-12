from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
import hashlib # Para hashear contraseñas

from tema import *
from utils import cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll

class ModuloUsuarios:
    def __init__(self, ventana_principal, logged_in_user):
        self.logged_in_user = logged_in_user

        # Solo el administrador puede acceder a este módulo
        if not self.logged_in_user or self.logged_in_user['is_admin'] != 1:
            messagebox.showerror("Acceso Denegado", "Solo los administradores pueden acceder a la gestión de usuarios.")
            return

        cerrar_todas_ventanas_secundarias(ventana_principal)

        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Gestión de Usuarios")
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

        self.crear_interfaz()
        self.cargar_usuarios()

    def crear_interfaz(self):
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        tk.Label(titulo_frame, text="👥 GESTIÓN DE USUARIOS", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Crear, Editar y Eliminar Cuentas de Usuario", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        main_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)

        # Frame Izquierdo: Lista de Usuarios
        frame_izq = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        frame_izq.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        tk.Label(frame_izq, text="Lista de Usuarios:", font=FUENTE_SUBTITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=10)
        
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

        # Frame Derecho: Formulario de Usuario
        frame_der = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        frame_der.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        tk.Label(frame_der, text="Detalles del Usuario:", font=FUENTE_SUBTITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=10)

        form_frame = tk.Frame(frame_der, bg=COLOR_FONDO_SECUNDARIO)
        form_frame.pack(fill=tk.X, padx=10, pady=10)
        form_frame.grid_columnconfigure(1, weight=1)

        tk.Label(form_frame, text="Nombre de Usuario:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, sticky="w", pady=5)
        self.username_entry = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
        self.username_entry.grid(row=0, column=1, sticky="ew", pady=5)

        tk.Label(form_frame, text="Contraseña:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=1, column=0, sticky="w", pady=5)
        self.password_entry = tk.Entry(form_frame, font=FUENTE, show="*", bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
        self.password_entry.grid(row=1, column=1, sticky="ew", pady=5)

        self.is_admin_var = tk.IntVar()
        self.is_admin_checkbox = tk.Checkbutton(form_frame, text="Es Administrador", variable=self.is_admin_var,
                                                font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO,
                                                selectcolor=COLOR_SELECCION, activebackground=COLOR_FONDO_SECUNDARIO)
        self.is_admin_checkbox.grid(row=2, column=0, columnspan=2, sticky="w", pady=5)

        # Botones de acción para el formulario
        form_buttons_frame = tk.Frame(frame_der, bg=COLOR_FONDO_SECUNDARIO)
        form_buttons_frame.pack(pady=10)

        btn_crear = tk.Button(form_buttons_frame, text="➕ Crear Usuario", command=self.crear_usuario,
                              bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=15)
        btn_crear.pack(side=tk.LEFT, padx=5)
        btn_crear.bind("<Enter>", lambda e: btn_crear.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        btn_crear.bind("<Leave>", lambda e: btn_crear.config(bg=COLOR_BOTON_GUARDAR))

        btn_actualizar = tk.Button(form_buttons_frame, text="✏️ Actualizar Usuario", command=self.actualizar_usuario,
                                   bg=COLOR_BOTON, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=18)
        btn_actualizar.pack(side=tk.LEFT, padx=5)
        btn_actualizar.bind("<Enter>", lambda e: btn_actualizar.config(bg=COLOR_BOTON_HOVER))
        btn_actualizar.bind("<Leave>", lambda e: btn_actualizar.config(bg=COLOR_BOTON))

        btn_eliminar = tk.Button(form_buttons_frame, text="🗑️ Eliminar Usuario", command=self.eliminar_usuario,
                                 bg=COLOR_BOTON_SALIR, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=15)
        btn_eliminar.pack(side=tk.LEFT, padx=5)
        btn_eliminar.bind("<Enter>", lambda e: btn_eliminar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_eliminar.bind("<Leave>", lambda e: btn_eliminar.config(bg=COLOR_BOTON_SALIR))

        btn_limpiar = tk.Button(form_buttons_frame, text="🧹 Limpiar", command=self.limpiar_formulario,
                                bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=10)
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
                self.limpiar_formulario()
                return

            indice = seleccion[0]
            texto_seleccionado = self.lista_usuarios.get(indice)
            user_id = int(texto_seleccionado.split("(ID: ")[1][:-1]) # Extraer ID del texto

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor()
                cursor.execute("SELECT username, is_admin FROM usuarios WHERE id = %s", (user_id,))
                usuario = cursor.fetchone()
                conn.close()

                if usuario:
                    username, is_admin = usuario
                    self.username_entry.delete(0, tk.END)
                    self.username_entry.insert(0, username)
                    self.password_entry.delete(0, tk.END) # No cargar la contraseña hasheada
                    self.is_admin_var.set(is_admin)
                    self.current_user_id = user_id # Guardar el ID del usuario seleccionado
                else:
                    self.limpiar_formulario()
        except Error as e:
            messagebox.showerror("Error", f"Error al seleccionar usuario: {e}")

    def limpiar_formulario(self):
        self.username_entry.delete(0, tk.END)
        self.password_entry.delete(0, tk.END)
        self.is_admin_var.set(0)
        self.current_user_id = None # Resetear el ID del usuario seleccionado
        self.lista_usuarios.selection_clear(0, tk.END) # Deseleccionar de la lista

    def crear_usuario(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        is_admin = self.is_admin_var.get()

        if not username or not password:
            messagebox.showwarning("Advertencia", "El nombre de usuario y la contraseña no pueden estar vacíos.")
            return

        if username == "ADMIN" and self.logged_in_user['username'] != "ADMIN":
            messagebox.showwarning("Advertencia", "Solo el usuario 'ADMIN' puede modificar la cuenta 'ADMIN'.")
            return

        password_hash = hashlib.sha256(password.encode()).hexdigest()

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
                cursor.execute("INSERT INTO usuarios (username, password_hash, is_admin) VALUES (%s, %s, %s)",
                               (username, password_hash, is_admin))
                conn.commit()
                messagebox.showinfo("Éxito", f"Usuario '{username}' creado exitosamente.")
                self.limpiar_formulario()
                self.cargar_usuarios()
        except Error as e:
            if e.errno == 1062:  # Duplicate entry error in MariaDB
                messagebox.showerror("Error", f"El nombre de usuario '{username}' ya existe.")
            else:
                messagebox.showerror("Error", f"Error al crear usuario: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def actualizar_usuario(self):
        if self.current_user_id is None:
            messagebox.showwarning("Advertencia", "Selecciona un usuario para actualizar.")
            return

        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip() # Puede estar vacío si no se cambia
        is_admin = self.is_admin_var.get()

        if not username:
            messagebox.showwarning("Advertencia", "El nombre de usuario no puede estar vacío.")
            return

        # No permitir que un no-ADMIN cambie la cuenta ADMIN
        if username == "ADMIN" and self.logged_in_user['username'] != "ADMIN":
            messagebox.showwarning("Advertencia", "Solo el usuario 'ADMIN' puede modificar la cuenta 'ADMIN'.")
            return

        # No permitir que el ADMIN se quite a sí mismo el rol de admin si es el único admin
        if self.logged_in_user['username'] == "ADMIN" and self.current_user_id == self.logged_in_user['id'] and is_admin == 0:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM usuarios WHERE is_admin = 1")
                num_admins = cursor.fetchone()[0]
                conn.close()
                if num_admins == 1:
                    messagebox.showwarning("Advertencia", "No puedes quitarte el rol de administrador si eres el único administrador en el sistema.")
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

                # Actualizar nombre de usuario y rol de admin
                cursor.execute("UPDATE usuarios SET username = %s, is_admin = %s WHERE id = %s",
                               (username, is_admin, self.current_user_id))

                # Si se proporcionó una nueva contraseña, hashearla y actualizarla
                if password:
                    password_hash = hashlib.sha256(password.encode()).hexdigest()
                    cursor.execute("UPDATE usuarios SET password_hash = %s WHERE id = %s",
                                   (password_hash, self.current_user_id))

                conn.commit()
                messagebox.showinfo("Éxito", f"Usuario '{username}' actualizado exitosamente.")
                self.limpiar_formulario()
                self.cargar_usuarios()
        except Error as e:
            if e.errno == 1062:  # Duplicate entry error in MariaDB
                messagebox.showerror("Error", f"El nombre de usuario '{username}' ya existe.")
            else:
                messagebox.showerror("Error", f"Error al actualizar usuario: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def eliminar_usuario(self):
        if self.current_user_id is None:
            messagebox.showwarning("Advertencia", "Selecciona un usuario para eliminar.")
            return

        # No permitir eliminar al propio usuario logueado
        if self.current_user_id == self.logged_in_user['id']:
            messagebox.showwarning("Advertencia", "No puedes eliminar tu propia cuenta de usuario.")
            return

        # No permitir eliminar al usuario ADMIN si es el único admin
        conn = mysql.connector.connect(
            host=MARIADB_HOST,
            database=MARIADB_DATABASE,
            user=MARIADB_USER,
            password=MARIADB_PASSWORD
        )
        if conn.is_connected():
            cursor = conn.cursor()
            cursor.execute("SELECT username, is_admin FROM usuarios WHERE id = %s", (self.current_user_id,))
            user_to_delete = cursor.fetchone()
            conn.close()

            if user_to_delete and user_to_delete[1] == 1: # Si es admin
                conn = mysql.connector.connect(
                    host=MARIADB_HOST,
                    database=MARIADB_DATABASE,
                    user=MARIADB_USER,
                    password=MARIADB_PASSWORD
                )
                if conn.is_connected():
                    cursor = conn.cursor()
                    cursor.execute("SELECT COUNT(*) FROM usuarios WHERE is_admin = 1")
                    num_admins = cursor.fetchone()[0]
                    conn.close()
                    if num_admins == 1:
                        messagebox.showwarning("Advertencia", "No puedes eliminar al único usuario administrador del sistema.")
                        return

        username_to_delete = self.username_entry.get().strip()
        if messagebox.askyesno("Confirmar Eliminación", f"¿Está seguro que desea eliminar al usuario '{username_to_delete}'? Esto eliminará también sus permisos de módulo."):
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
                    cursor.execute("DELETE FROM usuarios WHERE id = %s", (self.current_user_id,))
                    conn.commit()
                    messagebox.showinfo("Éxito", f"Usuario '{username_to_delete}' eliminado exitosamente.")
                    self.limpiar_formulario()
                    self.cargar_usuarios()
            except Error as e:
                messagebox.showerror("Error", f"Error al eliminar usuario: {e}")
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

def abrir_modulo_usuarios(ventana_principal, logged_in_user):
    ModuloUsuarios(ventana_principal, logged_in_user)
