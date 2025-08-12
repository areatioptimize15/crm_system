from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
from mysql.connector import Error
import csv
import os
from datetime import datetime

from tema import *
from utils import cerrar_todas_ventanas_secundarias

class ModuloCargaMasiva:
    def __init__(self, ventana_principal, logged_in_user):
        self.logged_in_user = logged_in_user

        # Solo el administrador puede acceder a este módulo
        if not self.logged_in_user or self.logged_in_user['is_admin'] != 1:
            messagebox.showerror("Acceso Denegado", "Solo los administradores pueden acceder a la carga masiva de datos.")
            return

        cerrar_todas_ventanas_secundarias(ventana_principal)

        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Carga Masiva de Datos")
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

        self.csv_file_path = tk.StringVar()
        self.crear_interfaz()

    def crear_interfaz(self):
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        tk.Label(titulo_frame, text="📊 CARGA MASIVA DE DATOS", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Importa datos de clientes desde un archivo CSV", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        main_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        main_frame.grid_columnconfigure(0, weight=1)

        # Sección de Generación de Plantilla
        template_frame = tk.LabelFrame(main_frame, text="Generar Plantilla CSV", font=FUENTE_SUBTITULO,
                                        bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO, padx=15, pady=15)
        template_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Label(template_frame, text="Haz clic para descargar una plantilla CSV con los campos requeridos para la carga de números.",
                 font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO, wraplength=600).pack(pady=10)
        
        btn_generar_plantilla = tk.Button(template_frame, text="⬇️ Generar Plantilla", command=self.generar_plantilla_csv,
                                          bg=COLOR_BOTON, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=25)
        btn_generar_plantilla.pack(pady=10)
        btn_generar_plantilla.bind("<Enter>", lambda e: btn_generar_plantilla.config(bg=COLOR_BOTON_HOVER))
        btn_generar_plantilla.bind("<Leave>", lambda e: btn_generar_plantilla.config(bg=COLOR_BOTON))

        # Sección de Carga de Datos
        upload_frame = tk.LabelFrame(main_frame, text="Cargar Archivo CSV", font=FUENTE_SUBTITULO,
                                      bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO, padx=15, pady=15)
        upload_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Label(upload_frame, text="Selecciona el archivo CSV a cargar:",
                 font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))
        
        file_selection_frame = tk.Frame(upload_frame, bg=COLOR_FONDO_SECUNDARIO)
        file_selection_frame.pack(fill=tk.X, pady=(0, 10))
        file_selection_frame.grid_columnconfigure(0, weight=1)

        self.file_entry = tk.Entry(file_selection_frame, textvariable=self.csv_file_path, font=FUENTE,
                                   bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO, state="readonly")
        self.file_entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        btn_browse = tk.Button(file_selection_frame, text="Examinar...", command=self.seleccionar_archivo_csv,
                               bg=COLOR_BOTON, fg="white", font=FUENTE_BOTON_PEQUEÑO)
        btn_browse.grid(row=0, column=1)
        btn_browse.bind("<Enter>", lambda e: btn_browse.config(bg=COLOR_BOTON_HOVER))
        btn_browse.bind("<Leave>", lambda e: btn_browse.config(bg=COLOR_BOTON))

        btn_cargar_datos = tk.Button(upload_frame, text="⬆️ Cargar Datos", command=self.cargar_datos_csv,
                                     bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON, width=25, height=2)
        btn_cargar_datos.pack(pady=15)
        btn_cargar_datos.bind("<Enter>", lambda e: btn_cargar_datos.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        btn_cargar_datos.bind("<Leave>", lambda e: btn_cargar_datos.config(bg=COLOR_BOTON_GUARDAR))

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

    def generar_plantilla_csv(self):
        # Definir los encabezados para la tabla subida_numeros
        headers = [
            "celular", "marca", "nombres", "apellido_paterno", "apellido_materno",
            "carrera", "posgrado", "universidad", "fecha_subida", "hora_subida", "asesor_subida"
        ]
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Archivos CSV", "*.csv")],
            title="Guardar Plantilla CSV",
            initialfile="plantilla_subida_numeros.csv"
        )

        if file_path:
            try:
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(headers)
                messagebox.showinfo("Éxito", f"Plantilla CSV generada en:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Error al generar la plantilla CSV: {e}")

    def seleccionar_archivo_csv(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Archivos CSV", "*.csv")],
            title="Seleccionar Archivo CSV"
        )
        if file_path:
            self.csv_file_path.set(file_path)

    def cargar_datos_csv(self):
        file_path = self.csv_file_path.get()
        if not file_path:
            messagebox.showwarning("Advertencia", "Por favor, selecciona un archivo CSV primero.")
            return
        
        if not os.path.exists(file_path):
            messagebox.showerror("Error", "El archivo seleccionado no existe.")
            return

        if not messagebox.askyesno("Confirmar Carga", "¿Estás seguro de que deseas cargar los datos de este archivo CSV? Los registros existentes con el mismo 'celular' y 'marca' serán ignorados."):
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
                
                inserted_count = 0
                skipped_count = 0
                error_count = 0
                errors = []

                with open(file_path, 'r', newline='', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    
                    # Validar que los encabezados mínimos estén presentes
                    required_headers = ["celular", "marca"]
                    if not all(header in reader.fieldnames for header in required_headers):
                        messagebox.showerror("Error de Formato", f"El archivo CSV debe contener al menos las columnas: {', '.join(required_headers)}")
                        return

                    for i, row in enumerate(reader):
                        try:
                            # Preparar datos para la inserción
                            celular = row.get("celular", "").strip()
                            marca = row.get("marca", "").strip()
                            nombres = row.get("nombres", "").strip()
                            apellido_paterno = row.get("apellido_paterno", "").strip()
                            apellido_materno = row.get("apellido_materno", "").strip()
                            carrera = row.get("carrera", "").strip()
                            posgrado = row.get("posgrado", "").strip()
                            universidad = row.get("universidad", "").strip()
                            
                            # Usar fecha y hora actuales si no se proporcionan en el CSV
                            fecha_subida = row.get("fecha_subida", datetime.now().strftime("%Y-%m-%d")).strip()
                            hora_subida = row.get("hora_subida", datetime.now().strftime("%H:%M:%S")).strip()
                            
                            # Usar el asesor logueado si no se proporciona en el CSV
                            asesor_subida = row.get("asesor_subida", self.logged_in_user['username']).strip()

                            if not celular or not marca:
                                errors.append(f"Fila {i+2}: 'celular' o 'marca' vacíos. Fila ignorada.")
                                error_count += 1
                                continue

                            # Intentar insertar, ignorando si ya existe (UNIQUE(celular, marca))
                            cursor.execute("""
                                INSERT IGNORE INTO subida_numeros (
                                    celular, marca, nombres, apellido_paterno, apellido_materno,
                                    carrera, posgrado, universidad, fecha_subida, hora_subida, asesor_subida
                                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """, (celular, marca, nombres, apellido_paterno, apellido_materno,
                                  carrera, posgrado, universidad, fecha_subida, hora_subida, asesor_subida))
                            
                            if cursor.rowcount == 0: # Si no se insertó ninguna fila, significa que ya existía
                                skipped_count += 1
                            else:
                                inserted_count += 1

                        except Exception as row_e:
                            errors.append(f"Fila {i+2}: Error al procesar: {row_e}. Fila ignorada.")
                            error_count += 1
                
                conn.commit()
                
                summary_message = f"Carga de datos completada:\n\n" \
                                  f"✅ Registros insertados: {inserted_count}\n" \
                                  f"⏭️ Registros ignorados (ya existían): {skipped_count}\n" \
                                  f"❌ Registros con errores: {error_count}"
                
                if errors:
                    summary_message += "\n\nDetalles de errores (ver consola para más):"
                    for err in errors[:5]: # Mostrar solo los primeros 5 errores en el messagebox
                        summary_message += f"\n- {err}"
                    if len(errors) > 5:
                        summary_message += "\n...y más errores."
                    print("\n--- DETALLES COMPLETOS DE ERRORES DE CARGA MASIVA ---")
                    for err in errors:
                        print(err)
                    print("----------------------------------------------------")

                messagebox.showinfo("Carga Completada", summary_message)

        except Error as e:
            messagebox.showerror("Error de Carga", f"Ocurrió un error general durante la carga: {e}")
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

def abrir_modulo_carga_masiva(ventana_principal, logged_in_user):
    ModuloCargaMasiva(ventana_principal, logged_in_user)
