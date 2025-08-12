from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
from mysql.connector import Error
import requests
import csv
import io
import os # Para manejar rutas de archivos

# Asumiendo que 'tema.py' y 'utils.py' existen y contienen las definiciones de COLOR_FONDO, FUENTE, etc.
from tema import *
from utils import cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll

class ModuloEdicionCampos:
    def __init__(self, ventana_principal):
        self.csv_url = "https://hebbkx1anhila5yf.public.blob.vercel-storage.com/Estructura_de_la_Base_de_Datos-CuIRcF41HL1CPIaDFnhqz493h9tjjG.csv"
        self.all_tables_columns = self._load_schema_from_csv()

        cerrar_todas_ventanas_secundarias(ventana_principal)

        self.verificar_tabla_campo_metadata()

        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Edición de Campos")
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

    def _load_schema_from_csv(self):
        """Carga el esquema de la base de datos desde el CSV proporcionado."""
        schema_data = {}
        try:
            response = requests.get(self.csv_url)
            response.raise_for_status() # Lanza un error para códigos de estado HTTP erróneos
            csv_file = io.StringIO(response.text)
            reader = csv.DictReader(csv_file)
            for row in reader:
                table_name = row["Tabla"]
                column_name = row["Nombre de Columna"]
                if table_name not in schema_data:
                    schema_data[table_name] = []
                schema_data[table_name].append(column_name)
            return schema_data
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error de Conexión", f"No se pudo cargar el esquema desde la URL: {e}\nPor favor, verifica tu conexión a internet o la URL del CSV.")
            return {}
        except Exception as e:
            messagebox.showerror("Error de CSV", f"Error al procesar el archivo CSV: {e}")
            return {}

    def verificar_tabla_campo_metadata(self):
        """Verifica y crea la tabla campo_metadata si no existe."""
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
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS campo_metadata (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        nombre_tabla VARCHAR(255) NOT NULL,
                        nombre_columna VARCHAR(255) NOT NULL,
                        tipo_campo VARCHAR(50) NOT NULL, -- 'texto_libre', 'fecha', 'hora', 'lista_seleccion'
                        opciones_lista TEXT, -- Comma-separated values for 'lista_seleccion'
                        UNIQUE KEY unique_tabla_columna (nombre_tabla, nombre_columna)
                    )
                """)
                conn.commit()
                print("✅ Tabla 'campo_metadata' verificada/creada correctamente.")
        except Error as e:
            messagebox.showerror("Error de Base de Datos", f"Error al verificar/crear la tabla 'campo_metadata': {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def crear_interfaz(self):
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        tk.Label(titulo_frame, text="⚙️ MÓDULO EDICIÓN DE CAMPOS", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Define el comportamiento y validación de tus campos", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        main_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        main_frame.grid_columnconfigure(1, weight=1)

        # --- Selección de Tabla ---
        tk.Label(main_frame, text="Seleccionar Tabla:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.tabla_var = tk.StringVar()
        self.tabla_combobox = ttk.Combobox(main_frame, textvariable=self.tabla_var, font=FUENTE, state="readonly")
        self.tabla_combobox.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.tabla_combobox.bind("<<ComboboxSelected>>", self.on_select_tabla)

        # --- Selección de Columna ---
        tk.Label(main_frame, text="Seleccionar Columna:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.columna_var = tk.StringVar()
        self.columna_combobox = ttk.Combobox(main_frame, textvariable=self.columna_var, font=FUENTE, state="readonly")
        self.columna_combobox.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        self.columna_combobox.bind("<<ComboboxSelected>>", self.on_select_columna)

        # --- Tipo de Campo (Inicializar antes de cargar tablas) ---
        tk.Label(main_frame, text="Tipo de Campo:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=2, column=0, padx=10, pady=10, sticky="w")
        self.tipo_campo_var = tk.StringVar(value="texto_libre")
        tipo_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        tipo_frame.grid(row=2, column=1, padx=10, pady=10, sticky="ew")

        tk.Radiobutton(tipo_frame, text="Texto Libre", variable=self.tipo_campo_var, value="texto_libre",
                       font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO, selectcolor=COLOR_SELECCION,
                       command=self.toggle_opciones_lista_input).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(tipo_frame, text="Fecha (DD/MM/AAAA)", variable=self.tipo_campo_var, value="fecha",
                       font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO, selectcolor=COLOR_SELECCION,
                       command=self.toggle_opciones_lista_input).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(tipo_frame, text="Hora (HH:MM)", variable=self.tipo_campo_var, value="hora",
                       font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO, selectcolor=COLOR_SELECCION,
                       command=self.toggle_opciones_lista_input).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(tipo_frame, text="Lista de Selección", variable=self.tipo_campo_var, value="lista_seleccion",
                       font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO, selectcolor=COLOR_SELECCION,
                       command=self.toggle_opciones_lista_input).pack(side=tk.LEFT, padx=5)

        # --- Opciones de Lista (oculto por defecto) ---
        self.opciones_lista_label = tk.Label(main_frame, text="Opciones de Lista (separadas por coma):", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO)
        self.opciones_lista_entry = tk.Entry(main_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)

        # Cargar tablas y columnas iniciales DESPUÉS de que todos los widgets existan
        self.cargar_tablas()

        # --- Botones de Acción ---
        button_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        button_frame.pack(pady=20)

        btn_guardar = tk.Button(button_frame, text="💾 GUARDAR CONFIGURACIÓN", command=self.guardar_configuracion,
                                 bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON,
                                 width=30, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_GUARDAR_HOVER)
        btn_guardar.pack(side=tk.LEFT, padx=10)
        btn_guardar.bind("<Enter>", lambda e, b=btn_guardar, hc=COLOR_BOTON_GUARDAR_HOVER: b.config(bg=hc))
        btn_guardar.bind("<Leave>", lambda e, b=btn_guardar, nc=COLOR_BOTON_GUARDAR: b.config(bg=nc))

        btn_exportar = tk.Button(button_frame, text="📤 EXPORTAR METADATA", command=self.exportar_metadata,
                                 bg=COLOR_BOTON, fg="white", font=FUENTE_BOTON,
                                 width=25, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_HOVER)
        btn_exportar.pack(side=tk.LEFT, padx=10)
        btn_exportar.bind("<Enter>", lambda e, b=btn_exportar, hc=COLOR_BOTON_HOVER: b.config(bg=hc))
        btn_exportar.bind("<Leave>", lambda e, b=btn_exportar, nc=COLOR_BOTON: b.config(bg=nc))

        btn_importar = tk.Button(button_frame, text="📥 IMPORTAR METADATA", command=self.importar_metadata,
                                 bg=COLOR_BOTON, fg="white", font=FUENTE_BOTON,
                                 width=25, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_HOVER)
        btn_importar.pack(side=tk.LEFT, padx=10)
        btn_importar.bind("<Enter>", lambda e, b=btn_importar, hc=COLOR_BOTON_HOVER: b.config(bg=hc))
        btn_importar.bind("<Leave>", lambda e, b=btn_importar, nc=COLOR_BOTON: b.config(bg=nc))

        # --- Botón Regresar ---
        btn_frame_regresar = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        btn_frame_regresar.pack(pady=15)

        btn_regresar = tk.Button(btn_frame_regresar, text="🔙 Regresar al Menú Principal",
                                 command=self.cerrar_ventana, bg=COLOR_BOTON_SALIR, fg="white",
                                 font=FUENTE_BOTON, width=30, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_SALIR_HOVER)
        btn_regresar.pack()

        btn_regresar.bind("<Enter>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_regresar.bind("<Leave>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR))

    def cargar_tablas(self):
        """Carga los nombres de las tablas en el combobox."""
        if self.all_tables_columns:
            self.tabla_combobox['values'] = sorted(list(self.all_tables_columns.keys()))
            if self.all_tables_columns:
                # Seleccionar la primera tabla por defecto y cargar sus columnas
                self.tabla_combobox.set(self.tabla_combobox['values'][0])
                self.on_select_tabla() # Llama a on_select_tabla para poblar el combobox de columnas

    def on_select_tabla(self, event=None):
        """Actualiza el combobox de columnas cuando se selecciona una tabla."""
        selected_table = self.tabla_var.get()
        if selected_table and selected_table in self.all_tables_columns:
            columns = sorted(self.all_tables_columns[selected_table])
            self.columna_combobox['values'] = columns
            self.columna_combobox.set("") # Limpiar selección de columna
            self.limpiar_configuracion_campo() # Limpiar campos de tipo y opciones
        else:
            self.columna_combobox['values'] = []
            self.columna_combobox.set("")
            self.limpiar_configuracion_campo()

    def on_select_columna(self, event=None):
        """Carga la configuración existente para la columna seleccionada."""
        selected_table = self.tabla_var.get()
        selected_column = self.columna_var.get()
        if selected_table and selected_column:
            self.cargar_configuracion_campo(selected_table, selected_column)
        else:
            self.limpiar_configuracion_campo()

    def toggle_opciones_lista_input(self):
        """Muestra u oculta el campo de opciones de lista según el tipo de campo seleccionado."""
        if self.tipo_campo_var.get() == "lista_seleccion":
            self.opciones_lista_label.grid(row=3, column=0, padx=10, pady=10, sticky="w")
            self.opciones_lista_entry.grid(row=3, column=1, padx=10, pady=10, sticky="ew")
        else:
            self.opciones_lista_label.grid_forget()
            self.opciones_lista_entry.grid_forget()
            self.opciones_lista_entry.delete(0, tk.END) # Limpiar el contenido

    def limpiar_configuracion_campo(self):
        """Limpia los campos de tipo de campo y opciones de lista."""
        self.tipo_campo_var.set("texto_libre")
        self.opciones_lista_entry.delete(0, tk.END)
        self.toggle_opciones_lista_input() # Asegura que el campo de opciones se oculte si no es lista

    def cargar_configuracion_campo(self, nombre_tabla, nombre_columna):
        """Carga la configuración de un campo desde la base de datos."""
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
                cursor.execute("SELECT tipo_campo, opciones_lista FROM campo_metadata WHERE nombre_tabla = %s AND nombre_columna = %s", (nombre_tabla, nombre_columna))
                result = cursor.fetchone()

                self.limpiar_configuracion_campo() # Limpiar antes de cargar

                if result:
                    tipo_campo, opciones_lista = result
                    self.tipo_campo_var.set(tipo_campo)
                    if tipo_campo == "lista_seleccion" and opciones_lista:
                        self.opciones_lista_entry.insert(0, opciones_lista)
                    print(f"DEBUG: Configuración cargada para {nombre_tabla}.{nombre_columna}: Tipo='{tipo_campo}', Opciones='{opciones_lista}'") # DEBUG PRINT
                else:
                    print(f"DEBUG: No se encontró configuración para {nombre_tabla}.{nombre_columna}. Usando valores por defecto.") # DEBUG PRINT
                self.toggle_opciones_lista_input() # Actualizar visibilidad del campo de opciones
        except Error as e:
            messagebox.showerror("Error de Carga", f"Error al cargar la configuración del campo: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def guardar_configuracion(self):
        """Guarda la configuración del campo en la base de datos."""
        nombre_tabla = self.tabla_var.get()
        nombre_columna = self.columna_var.get()
        tipo_campo = self.tipo_campo_var.get()
        opciones_lista = self.opciones_lista_entry.get().strip() if tipo_campo == "lista_seleccion" else ""

        if not nombre_tabla or not nombre_columna:
            messagebox.showwarning("Advertencia", "Por favor, selecciona una tabla y una columna.")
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
                cursor.execute("""
                    INSERT INTO campo_metadata (nombre_tabla, nombre_columna, tipo_campo, opciones_lista)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        tipo_campo = VALUES(tipo_campo),
                        opciones_lista = VALUES(opciones_lista)
                """, (nombre_tabla, nombre_columna, tipo_campo, opciones_lista))
                conn.commit()
                messagebox.showinfo("✅ Guardado", f"Configuración para '{nombre_columna}' en '{nombre_tabla}' guardada exitosamente.")
        except Error as e:
            messagebox.showerror("❌ Error", f"Error al guardar la configuración: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def exportar_metadata(self):
        """Exporta los datos de la tabla campo_metadata a un archivo CSV."""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Archivos CSV", "*.csv"), ("Todos los archivos", "*.*")],
            title="Guardar Metadatos de Campos"
        )
        if not file_path:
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
                cursor.execute("SELECT nombre_tabla, nombre_columna, tipo_campo, opciones_lista FROM campo_metadata")
                rows = cursor.fetchall()
                column_names = [description[0] for description in cursor.description]

                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    csv_writer = csv.writer(csvfile)
                    csv_writer.writerow(column_names) # Escribir encabezados
                    csv_writer.writerows(rows) # Escribir datos

                messagebox.showinfo("✅ Exportado", f"Metadatos exportados exitosamente a:\n{os.path.basename(file_path)}")
        except Error as e:
            messagebox.showerror("❌ Error de Exportación", f"Error al exportar metadatos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def importar_metadata(self):
        """Importa datos a la tabla campo_metadata desde un archivo CSV."""
        file_path = filedialog.askopenfilename(
            defaultextension=".csv",
            filetypes=[("Archivos CSV", "*.csv"), ("Todos los archivos", "*.*")],
            title="Seleccionar Archivo de Metadatos"
        )
        if not file_path:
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
                imported_count = 0

                with open(file_path, 'r', newline='', encoding='utf-8') as csvfile:
                    csv_reader = csv.DictReader(csvfile)
                    # Asegurarse de que las columnas esperadas estén en el CSV
                    expected_headers = ['nombre_tabla', 'nombre_columna', 'tipo_campo', 'opciones_lista']
                    if not all(header in csv_reader.fieldnames for header in expected_headers):
                        messagebox.showerror("Error de Importación", "El archivo CSV no tiene los encabezados esperados: 'nombre_tabla', 'nombre_columna', 'tipo_campo', 'opciones_lista'.")
                        return

                    for row in csv_reader:
                        nombre_tabla = row.get('nombre_tabla', '').strip()
                        nombre_columna = row.get('nombre_columna', '').strip()
                        tipo_campo = row.get('tipo_campo', '').strip()
                        opciones_lista = row.get('opciones_lista', '').strip()

                        if not nombre_tabla or not nombre_columna or not tipo_campo:
                            print(f"Advertencia: Fila omitida por datos incompletos: {row}")
                            continue # Saltar filas incompletas

                        cursor.execute("""
                            INSERT INTO campo_metadata (nombre_tabla, nombre_columna, tipo_campo, opciones_lista)
                            VALUES (%s, %s, %s, %s)
                            ON DUPLICATE KEY UPDATE
                                tipo_campo = VALUES(tipo_campo),
                                opciones_lista = VALUES(opciones_lista)
                        """, (nombre_tabla, nombre_columna, tipo_campo, opciones_lista))
                        imported_count += 1
                conn.commit()
                messagebox.showinfo("✅ Importado", f"Metadatos importados exitosamente desde:\n{os.path.basename(file_path)}\n({imported_count} registros procesados).")
                self.on_select_tabla() # Refrescar la interfaz después de la importación
        except Error as e:
            messagebox.showerror("❌ Error de Importación", f"Error al importar metadatos: {e}")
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

def abrir_modulo_edicion_campos(ventana_principal, callback_menu_principal):
    ModuloEdicionCampos(ventana_principal)
