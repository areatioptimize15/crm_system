from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
import hashlib

from tema import * # Asegúrate de que tema.py esté en el mismo directorio

class LoginScreen:
    def __init__(self, master):
        self.master = master
        self.master.withdraw() # Oculta la ventana principal hasta que el login sea exitoso
        
        # Configuración de MariaDB
        self.db_config = {
            
            'host': '192.168.1.150',
            'user': 'usuario',
            'password': '1234',
            'database': 'crm'
        }
        
        self.logged_in_user = None # Almacenará la información del usuario logueado

        self.login_window = tk.Toplevel(master)
        self.login_window.title("Iniciar Sesión")
        self.login_window.attributes('-fullscreen', True) # ¡Ahora es pantalla completa!
        self.login_window.configure(bg=COLOR_FONDO)

        self.login_window.protocol("WM_DELETE_WINDOW", self.on_closing) # Manejar cierre de ventana

        self.create_widgets()

    def create_widgets(self):
        # Usar un frame central para contener los elementos del login y que se vea bien en pantalla completa
        center_frame = tk.Frame(self.login_window, bg=COLOR_FONDO)
        center_frame.pack(expand=True) # Esto centrará el main_frame dentro de la ventana completa

        main_frame = tk.Frame(center_frame, bg=COLOR_FONDO_SECUNDARIO, padx=40, pady=40, relief=tk.RAISED, bd=2) # Aumenta el padding
        main_frame.pack(expand=True) # Esto centrará el contenido dentro del main_frame

        tk.Label(main_frame, text="🔑 INICIAR SESIÓN", font=FUENTE_TITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=20) # Aumenta el pady

        tk.Label(main_frame, text="Usuario:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(20, 5)) # Aumenta el pady
        self.username_entry = tk.Entry(main_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO, width=40) # Aumenta el ancho del entry
        self.username_entry.pack(fill=tk.X, pady=(0, 20)) # Aumenta el pady
        self.username_entry.focus_set()

        tk.Label(main_frame, text="Contraseña:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(20, 5)) # Aumenta el pady
        self.password_entry = tk.Entry(main_frame, font=FUENTE, show="*", bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO, width=40) # Aumenta el ancho del entry
        self.password_entry.pack(fill=tk.X, pady=(0, 30)) # Aumenta el pady
        self.password_entry.bind("<Return>", lambda event: self.login()) # Permite iniciar sesión con Enter

        login_button = tk.Button(main_frame, text="Acceder", command=self.login,
                                 bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON, width=20, height=2) # Aumenta el ancho y alto del botón
        login_button.pack(pady=20) # Aumenta el pady
        login_button.bind("<Enter>", lambda e: login_button.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        login_button.bind("<Leave>", lambda e: login_button.config(bg=COLOR_BOTON_GUARDAR))

    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if not username or not password:
            messagebox.showwarning("Advertencia", "Por favor, ingresa usuario y contraseña.", parent=self.login_window)
            return

        password_hash = hashlib.sha256(password.encode()).hexdigest()

        conn = None
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, is_admin FROM usuarios WHERE username = %s AND password_hash = %s",
                           (username, password_hash))
            user_data = cursor.fetchone()

            if user_data:
                self.logged_in_user = {
                    'id': user_data[0],
                    'username': user_data[1],
                    'is_admin': user_data[2]
                }
                messagebox.showinfo("Éxito", f"Bienvenido, {username}!", parent=self.login_window)
                self.login_window.destroy() # Cierra la ventana de login
                self.master.deiconify() # Muestra la ventana principal
            else:
                messagebox.showerror("Error de Autenticación", "Usuario o contraseña incorrectos.", parent=self.login_window)
        except Error as e:
            messagebox.showerror("Error", f"Error al intentar iniciar sesión: {e}", parent=self.login_window)
        except Exception as e:
            messagebox.showerror("Error", f"Error inesperado: {e}", parent=self.login_window)
        finally:
            if conn:
                cursor.close()
                conn.close()

    def on_closing(self):
        if messagebox.askokcancel("Salir", "¿Deseas salir de la aplicación?", parent=self.login_window):
            self.master.quit() # Cierra la aplicación completamente
            self.master.destroy()

    def get_logged_in_user(self):
        return self.logged_in_user
