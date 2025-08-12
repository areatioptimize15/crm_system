from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import *

def abrir_modulo_seguimiento_contrato_sin_firma(ventana_principal):
    ModuloSeguimientoContratoSinFirma(ventana_principal)

class ModuloSeguimientoContratoSinFirma:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None

        cerrar_todas_ventanas_secundarias(ventana_principal)

        # VERIFICAR Y CREAR/ACTUALIZAR TABLAS NECESARIAS
        self.verificar_tabla_datos_llamadas()
        self.verificar_tabla_historial_seguimiento_contrato_sin_firma()

        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Seguimiento de Contrato Sin Firma")
        self.ventana.attributes('-fullscreen', True)
        self.ventana.configure(bg=COLOR_FONDO)

        self.ventana.transient(ventana_principal)
        self.ventana.grab_set()

        # Canvas principal con scroll general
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
        self.campos = {}
        self.lista_seguimientos = None
        self.historial_seguimiento_listbox = None

        self.crear_interfaz()
        self.cargar_seguimientos()
        # Habilitar scroll con rueda del mouse
        def _on_mousewheel(event):
            try:
                if self.canvas.winfo_exists() and self.ventana.winfo_exists():
                    self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except (tk.TclError, AttributeError):
                pass
        self.canvas.bind_all("<MouseWheel>", _on_mousewheel)
        self._mousewheel_handler = _on_mousewheel

    def verificar_tabla_datos_llamadas(self):
        """Verificar que la tabla datos_llamadas tenga las columnas necesarias para el seguimiento de contrato."""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            cursor.execute("SHOW COLUMNS FROM datos_llamadas")
            columnas_existentes = [col[0] for col in cursor.fetchall()]

            # Define all columns expected in datos_llamadas, including the new ones
            columnas_requeridas = [
                'celular', 'marca', 'nombres', 'apellido_paterno', 'apellido_materno',
                'carrera', 'posgrado', 'universidad', 'validacion_cita_meet',
                'fecha_envio_contrato', 'link_contrato_sin_firma',
                'desea_explicacion_contrato',
                'fecha_explicacion_contrato', 'hora_explicacion_contrato',
                'entro_explicacion_contrato', 'link_explicacion_contrato',
                'fecha_envio_contrato_con_firma', 'link_contrato_con_firma',
                'estado_contrato_sin_firma'
            ]

            missing_columns = [col for col in columnas_requeridas if col not in columnas_existentes]

            if missing_columns:
                print(f"🔧 Añadiendo columnas faltantes a datos_llamadas: {', '.join(missing_columns)}...")
                for col in missing_columns:
                    # Añadir columnas con tipos y valores por defecto apropiados
                    if col in ['fecha_envio_contrato', 'link_contrato_sin_firma',
                               'fecha_explicacion_contrato', 'hora_explicacion_contrato',
                               'link_explicacion_contrato', 'fecha_envio_contrato_con_firma',
                               'link_contrato_con_firma']:
                        cursor.execute(f"ALTER TABLE datos_llamadas ADD COLUMN {col} TEXT")
                    elif col in ['desea_explicacion_contrato', 'entro_explicacion_contrato',
                                 'estado_contrato_sin_firma', 'validacion_cita_meet']:
                        cursor.execute(f"ALTER TABLE datos_llamadas ADD COLUMN {col} TEXT DEFAULT 'PENDIENTE'")
                    else:
                        # Fallback para otras columnas si faltan (ej., creación inicial)
                        cursor.execute(f"ALTER TABLE datos_llamadas ADD COLUMN {col} TEXT")
                conn.commit()
                print("✅ Columnas añadidas a datos_llamadas correctamente.")
            else:
                print("✅ TABLA datos_llamadas YA EXISTE CON ESTRUCTURA CORRECTA para seguimiento de contrato.")

        except Error as e:
            print(f"⚠️ Advertencia: La tabla datos_llamadas no existe o hay un error operacional: {e}. Por favor, asegúrese de que la tabla 'datos_llamadas' sea creada por el módulo principal o de importación de datos.")
        except Exception as e:
            print(f"❌ ERROR AL VERIFICAR TABLA datos_llamadas: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def verificar_tabla_historial_seguimiento_contrato_sin_firma(self):
        """Crear tabla para historial de llamadas de seguimiento de contrato sin firma"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            cursor.execute("SHOW COLUMNS FROM historial_seguimiento_contrato_sin_firma")
            columnas_existentes = [col[0] for col in cursor.fetchall()]

            if not columnas_existentes:
                print("🔧 CREANDO TABLA historial_seguimiento_contrato_sin_firma...")
                cursor.execute("""
                    CREATE TABLE historial_seguimiento_contrato_sin_firma (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        celular VARCHAR(20) NOT NULL,
                        marca VARCHAR(100) NOT NULL,
                        fecha_llamada VARCHAR(20) NOT NULL,
                        hora_llamada VARCHAR(20) NOT NULL,
                        estado_llamada TEXT,
                        acuerdos_seguimiento TEXT,
                        asesor TEXT,
                        INDEX idx_celular_marca (celular, marca)
                    )
                """)
                conn.commit()
                print("✅ TABLA historial_seguimiento_contrato_sin_firma CREADA CORRECTAMENTE")
            else:
                print("✅ TABLA historial_seguimiento_contrato_sin_firma YA EXISTE")

        except Error as e:
            if e.errno == 1146:  # Table doesn't exist
                print("🔧 CREANDO TABLA historial_seguimiento_contrato_sin_firma...")
                cursor.execute("""
                    CREATE TABLE historial_seguimiento_contrato_sin_firma (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        celular VARCHAR(20) NOT NULL,
                        marca VARCHAR(100) NOT NULL,
                        fecha_llamada VARCHAR(20) NOT NULL,
                        hora_llamada VARCHAR(20) NOT NULL,
                        estado_llamada TEXT,
                        acuerdos_seguimiento TEXT,
                        asesor TEXT,
                        INDEX idx_celular_marca (celular, marca)
                    )
                """)
                conn.commit()
                print("✅ TABLA historial_seguimiento_contrato_sin_firma CREADA CORRECTAMENTE")
        except Exception as e:
            print(f"❌ ERROR AL VERIFICAR TABLA HISTORIAL DE CONTRATO SIN FIRMA: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def crear_interfaz(self):
        # Título principal
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)

        tk.Label(titulo_frame, text="📄 MÓDULO SEGUIMIENTO DE CONTRATO SIN FIRMA", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Seguimiento de Contratos Sin Firma Enviados", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))
        # Frame principal
        frame_principal = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_principal.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        frame_principal.grid_rowconfigure(0, weight=1)
        frame_principal.grid_columnconfigure(0, weight=0, minsize=400)
        frame_principal.grid_columnconfigure(1, weight=1)
        # Panel izquierdo - Lista de seguimientos
        frame_izq = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=10, ipadx=10)
        tk.Label(frame_izq, text="📄 CONTRATOS SIN FIRMA ENVIADOS", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=15)
        lista_frame, self.lista_seguimientos = crear_listbox_con_scroll(
            frame_izq,
            font=FUENTE_LISTA,
            width=45,
            height=25,
            bg=COLOR_LISTA,
            fg=COLOR_TEXTO,
            selectbackground=COLOR_SELECCION,
            selectforeground="white",
            activestyle="dotbox"
        )
        lista_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))

        self.lista_seguimientos.bind("<<ListboxSelect>>", self.on_select_seguimiento)
        # Panel derecho - Formulario de seguimiento
        frame_der = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_der.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=10)
        frame_der.grid_rowconfigure(1, weight=1)
        frame_der.grid_columnconfigure(0, weight=1)
        tk.Label(frame_der, text="📝 SEGUIMIENTO DE CONTRATO SIN FIRMA", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, pady=20)
        self.crear_formulario_seguimiento(frame_der)
        # Frame inferior para botones y historial
        frame_inferior = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_inferior.pack(fill=tk.X, pady=20)
        # Botones principales
        frame_botones = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        frame_botones.pack(pady=10)

        # BOTÓN LLAMAR
        btn_llamar = tk.Button(frame_botones, text="📞 LLAMAR", command=self.abrir_ventana_llamada,
                                     bg=COLOR_BOTON, fg="white", font=FUENTE_BOTON,
                                     width=15, height=2, relief=tk.RAISED, bd=3,
                                     activebackground=COLOR_BOTON_HOVER)
        btn_llamar.pack(side=tk.LEFT, padx=15)

        # BOTÓN PROGRAMAR EXPLICACIÓN
        btn_programar = tk.Button(frame_botones, text="📅 PROGRAMAR EXPLICACIÓN", command=self.abrir_ventana_programar_explicacion,
                                     bg="#FF6B35", fg="white", font=FUENTE_BOTON,
                                     width=25, height=2, relief=tk.RAISED, bd=3,
                                     activebackground="#E55A2B")
        btn_programar.pack(side=tk.LEFT, padx=15)

        # BOTÓN ENVÍO CONTRATO CON FIRMA
        btn_contrato_firma = tk.Button(frame_botones, text="✍️ ENVÍO CONTRATO CON FIRMA", command=self.abrir_ventana_contrato_firma,
                                          bg="#8E44AD", fg="white", font=FUENTE_BOTON,
                                          width=25, height=2, relief=tk.RAISED, bd=3,
                                          activebackground="#7D3C98")
        btn_contrato_firma.pack(side=tk.LEFT, padx=15)

        btn_guardar = tk.Button(frame_botones, text="💾 GUARDAR SEGUIMIENTO", command=self.guardar_seguimiento,
                                 bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON,
                                 width=25, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_GUARDAR_HOVER)
        btn_guardar.pack(side=tk.LEFT, padx=15)
        btn_refrescar = tk.Button(frame_botones, text="🔄 REFRESCAR LISTA", command=self.refrescar_lista,
                                     bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON,
                                     width=20, height=2, relief=tk.RAISED, bd=3,
                                     activebackground=COLOR_BOTON_REFRESCAR_HOVER)
        btn_refrescar.pack(side=tk.LEFT, padx=15)

        # Efectos hover
        botones_hover = [
            (btn_llamar, COLOR_BOTON, COLOR_BOTON_HOVER),
            (btn_programar, "#FF6B35", "#E55A2B"),
            (btn_contrato_firma, "#8E44AD", "#7D3C98"),
            (btn_guardar, COLOR_BOTON_GUARDAR, COLOR_BOTON_GUARDAR_HOVER),
            (btn_refrescar, COLOR_BOTON_REFRESCAR, COLOR_BOTON_REFRESCAR_HOVER)
        ]

        for btn, color, hover_color in botones_hover:
            btn.bind("<Enter>", lambda e, b=btn, hc=hover_color: b.config(bg=hc))
            btn.bind("<Leave>", lambda e, b=btn, nc=color: b.config(bg=nc))
        # HISTORIAL DE LLAMADAS DE SEGUIMIENTO
        frame_historial = tk.Frame(frame_inferior, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_historial.pack(fill=tk.X, padx=50, pady=10)
        tk.Label(frame_historial, text="📚 HISTORIAL DE LLAMADAS - CONTRATO SIN FIRMA", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=10)

        historial_frame, self.historial_seguimiento_listbox = crear_listbox_con_scroll(
            frame_historial,
            height=6,
            font=FUENTE_LISTA,
            bg=COLOR_LISTA,
            fg=COLOR_TEXTO,
            selectbackground=COLOR_SELECCION
        )
        historial_frame.pack(fill=tk.X, padx=20, pady=(0, 15))
        # Botón regresar
        btn_frame = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        btn_frame.pack(pady=15)

        btn_regresar = tk.Button(btn_frame, text="🔙 Regresar al Menú Principal",
                                 command=self.cerrar_ventana, bg=COLOR_BOTON_SALIR, fg="white",
                                 font=FUENTE_BOTON, width=30, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_SALIR_HOVER)
        btn_regresar.pack()

        btn_regresar.bind("<Enter>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_regresar.bind("<Leave>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR))

    def crear_formulario_seguimiento(self, parent):
        form_frame = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        form_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)

        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)
        form_frame.grid_columnconfigure(1, weight=1)

        # SECCIÓN 1: CAMPOS FIJOS (NO EDITABLES)
        tk.Label(form_frame, text="📋 INFORMACIÓN BÁSICA", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, columnspan=2, pady=(0, 10))

        campos_fijos = [
            "CELULAR", "MARCA", "NOMBRES", "APELLIDO PATERNO", "APELLIDO MATERNO",
            "CARRERA", "MAESTRÍA / DOCTORADO", "UNIVERSIDAD",
            "LINK DEL CONTRATO SIN FIRMA", "FECHA DE ENVÍO DE CONTRATO"
        ]
        row = 1
        for campo in campos_fijos:
            tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO,
                     fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="w", padx=(10, 20), pady=6)

            widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_DESHABILITADA,
                                 fg=COLOR_TEXTO_SECUNDARIO, state="disabled")
            widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            self.campos[campo] = widget
            row += 1
        # RESÚMENES CON SCROLL
        resumenes = [
            ("RESUMEN", "resumen_cita_meet"),
            ("RESUMEN DE CITA CON ESPECIALISTA", "resumen_cita_especialista"),
            ("RESUMEN DE EXPLICACIÓN DE CONTRATO", "resumen_explicacion_contrato")
        ]

        for titulo_resumen, key_resumen in resumenes:
            tk.Label(form_frame, text=titulo_resumen, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO,
                     fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw", padx=(10, 20), pady=6)

            # Frame contenedor para el resumen con scroll
            resumen_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
            resumen_frame.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            resumen_frame.grid_columnconfigure(0, weight=1)

            # Canvas para el scroll del resumen
            resumen_canvas = tk.Canvas(resumen_frame, height=100, bg=COLOR_ENTRADA_DESHABILITADA,
                                         highlightthickness=1, highlightbackground=COLOR_TEXTO_SECUNDARIO)
            resumen_canvas.grid(row=0, column=0, sticky="ew")

            # Scrollbar para el resumen
            resumen_scrollbar = tk.Scrollbar(resumen_frame, orient="vertical", command=resumen_canvas.yview,
                                             bg=COLOR_FONDO_SECUNDARIO, troughcolor=COLOR_ENTRADA_DESHABILITADA,
                                             activebackground=COLOR_BOTON_HOVER, width=16)
            resumen_scrollbar.grid(row=0, column=1, sticky="ns")

            resumen_canvas.configure(yscrollcommand=resumen_scrollbar.set)

            # Text widget para el resumen
            resumen_widget = tk.Text(resumen_canvas, font=FUENTE, bg=COLOR_ENTRADA_DESHABILITADA,
                                       fg=COLOR_TEXTO_SECUNDARIO, state="disabled", wrap=tk.WORD,
                                       highlightthickness=0, borderwidth=0)

            # Crear ventana en el canvas
            canvas_window = resumen_canvas.create_window((0, 0), window=resumen_widget, anchor="nw")

            # Configurar el scroll del resumen
            def configure_resumen_scroll(event=None, canvas=resumen_canvas, window=canvas_window):
                canvas.configure(scrollregion=canvas.bbox("all"))
                canvas_width = canvas.winfo_width()
                canvas.itemconfig(window, width=canvas_width)

            resumen_widget.bind('<Configure>', configure_resumen_scroll)
            resumen_canvas.bind('<Configure>', configure_resumen_scroll)

            self.campos[titulo_resumen] = resumen_widget
            row += 1
        # SECCIÓN 2: CAMPOS EDITABLES (SEGUIMIENTO)
        tk.Label(form_frame, text="✏️ SEGUIMIENTO DE CONTRATO SIN FIRMA", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=row, column=0, columnspan=2, pady=(20, 10))
        row += 1

        # DESEA EXPLICACIÓN DE CONTRATO
        tk.Label(form_frame, text="DESEA EXPLICACIÓN DE CONTRATO", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO,
                 fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="w", padx=(10, 20), pady=6)

        widget = ttk.Combobox(form_frame, values=["PENDIENTE", "NO", "SI"],
                                 font=FUENTE, state="readonly")
        widget.set("PENDIENTE")
        widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        self.campos["DESEA EXPLICACIÓN DE CONTRATO"] = widget
        row += 1

    def obtener_seguimientos_disponibles(self):
        """Obtener registros donde se haya enviado el contrato sin firma pero NO el contrato con firma"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            # FILTRO CORREGIDO: Solo mostrar registros donde:
            # 1. Se haya enviado el contrato sin firma (ambos campos llenos)
            # 2. NO se haya completado el envío del contrato con firma (ambos campos vacíos o uno vacío)
            cursor.execute("""
                SELECT dl.celular, dl.marca, dl.fecha_envio_contrato, dl.link_contrato_sin_firma,
                       dl.nombres, dl.apellido_paterno, dl.apellido_materno, dl.carrera,
                       dl.posgrado, dl.universidad
                FROM datos_llamadas dl
                WHERE dl.fecha_envio_contrato IS NOT NULL AND dl.fecha_envio_contrato != ''
                AND dl.link_contrato_sin_firma IS NOT NULL AND dl.link_contrato_sin_firma != ''
                AND (dl.fecha_envio_contrato_con_firma IS NULL OR dl.fecha_envio_contrato_con_firma = ''
                     OR dl.link_contrato_con_firma IS NULL OR dl.link_contrato_con_firma = '')
                ORDER BY dl.fecha_envio_contrato ASC
            """)
            return cursor.fetchall()

        except Exception as e:
            messagebox.showerror("Error", f"Error al obtener seguimientos: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_seguimientos(self):
        self.lista_seguimientos.delete(0, tk.END)
        seguimientos = self.obtener_seguimientos_disponibles()

        if not seguimientos:
            self.lista_seguimientos.insert(tk.END, "No hay contratos sin firma pendientes de seguimiento")
            return

        for seguimiento in seguimientos:
            celular, marca, fecha_envio, link, nombres, ap_pat, ap_mat = seguimiento[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{fecha_envio} - {celular} - {nombre_completo} - {marca}"
            self.lista_seguimientos.insert(tk.END, display_text)

    def on_select_seguimiento(self, event):
        if self.cargando_datos:
            return

        try:
            seleccion = self.lista_seguimientos.curselection()
            if not seleccion:
                return

            indice_actual = seleccion[0]
            seguimiento_actual = self.lista_seguimientos.get(indice_actual)

            if self.ultimo_seleccionado == seguimiento_actual:
                return

            self.ultimo_seleccionado = seguimiento_actual
            self.cargar_datos_seguimiento(seguimiento_actual)

        except Exception as e:
            messagebox.showerror("Error", f"Error en selección: {e}")

    def cargar_datos_seguimiento(self, seguimiento_seleccionado):
        if self.cargando_datos:
            return

        self.cargando_datos = True
        self.limpiar_campos_formulario()

        conn = None
        try:
            if "No hay contratos" in seguimiento_seleccionado:
                return

            partes = seguimiento_seleccionado.split(" - ")
            celular = partes[1] if len(partes) > 1 else ""
            marca = partes[3] if len(partes) > 3 else ""

            self.current_celular = celular
            self.current_marca = marca
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()
            # Obtener datos básicos de datos_llamadas
            cursor.execute("""
                SELECT celular, marca, nombres, apellido_paterno, apellido_materno,
                       carrera, posgrado, universidad, link_contrato_sin_firma, fecha_envio_contrato,
                       desea_explicacion_contrato
                FROM datos_llamadas
                WHERE celular = %s AND marca = %s
            """, (celular, marca))
            datos_basicos = cursor.fetchone()

            if not datos_basicos:
                messagebox.showerror("Error", "No se encontraron datos para este seguimiento.")
                return
            # Cargar campos fijos
            campos_fijos_valores = {
                "CELULAR": datos_basicos[0],
                "MARCA": datos_basicos[1],
                "NOMBRES": datos_basicos[2],
                "APELLIDO PATERNO": datos_basicos[3],
                "APELLIDO MATERNO": datos_basicos[4],
                "CARRERA": datos_basicos[5],
                "MAESTRÍA / DOCTORADO": datos_basicos[6],
                "UNIVERSIDAD": datos_basicos[7],
                "LINK DEL CONTRATO SIN FIRMA": datos_basicos[8],
                "FECHA DE ENVÍO DE CONTRATO": datos_basicos[9]
            }
            for campo_key, valor in campos_fijos_valores.items():
                if campo_key in self.campos:
                    widget = self.campos[campo_key]
                    widget.config(state="normal")
                    widget.delete(0, tk.END)
                    if valor:
                        widget.insert(0, str(valor))
                    widget.config(state="disabled")
            # Generar resúmenes
            self.generar_resumen_cita_meet(celular, marca)
            self.generar_resumen_cita_especialista(celular, marca)
            self.generar_resumen_explicacion_contrato(celular, marca)

            # Cargar campo editable
            desea_explicacion = datos_basicos[10] if datos_basicos[10] else "PENDIENTE"
            self.campos["DESEA EXPLICACIÓN DE CONTRATO"].set(desea_explicacion)

            # Cargar historial de llamadas de seguimiento
            self.cargar_historial_seguimiento(celular, marca)
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
            self.cargando_datos = False

    def generar_resumen_cita_meet(self, celular, marca):
        """Generar resumen desde cita_meet y datos_llamadas para el meet inicial"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            # Fetch data from cita_meet
            cursor.execute("""
                SELECT tipo_meet, docente_meet, tema, bachiller, es_individual,
                       avance, data, servicio, precio, software, cuando_inicia,
                       percepcion_docente, objeciones_cliente, cuando_llamar,
                       cuando_programar_cita, observaciones_meet
                FROM cita_meet
                WHERE celular = %s AND marca = %s
            """, (celular, marca))
            datos_meet = cursor.fetchone()

            # Fetch validation status and contract info from datos_llamadas
            cursor.execute("""
                SELECT validacion_cita_meet, fecha_envio_contrato, link_contrato_sin_firma
                FROM datos_llamadas
                WHERE celular = %s AND marca = %s
            """, (celular, marca))
            datos_llamadas_meet_info = cursor.fetchone()

            resumen_lineas = []

            # Add data from cita_meet
            if datos_meet:
                campos_labels_meet = [
                    "TIPO DE MEET", "DOCENTE MEET", "TEMA", "BACHILLER", "¿ES INDIVIDUAL?",
                    "AVANCE", "DATA", "SERVICIO", "PRECIO", "SOFTWARE", "¿CUÁNDO CREES QUE INICIA?",
                    "PERCEPCIÓN DEL DOCENTE", "OBJECIONES DEL CLIENTE TEMA", "¿CUÁNDO LLAMAR?",
                    "CUÁNDO PROGRAMAR CITA CON ESPECIALISTA", "OBSERVACIONES DEL MEET"
                ]
                for i, valor in enumerate(datos_meet):
                    campo_nombre = campos_labels_meet[i]
                    valor_mostrar = str(valor).strip() if valor and str(valor).strip() else "[VACÍO]"
                    resumen_lineas.append(f"{campo_nombre}: {valor_mostrar}")
            else:
                resumen_lineas.append("No hay datos de la cita Meet registrados.")

            # Add relevant data from datos_llamadas for meet context
            if datos_llamadas_meet_info:
                validacion_cita_meet = datos_llamadas_meet_info[0] if datos_llamadas_meet_info[0] else "[VACÍO]"
                fecha_envio_contrato = datos_llamadas_meet_info[1] if datos_llamadas_meet_info[1] else "[VACÍO]"
                link_contrato_sin_firma = datos_llamadas_meet_info[2] if datos_llamadas_meet_info[2] else "[VACÍO]"

                resumen_lineas.append(f"VALIDACIÓN CITA MEET: {validacion_cita_meet}")
                resumen_lineas.append(f"FECHA ENVÍO CONTRATO SIN FIRMA: {fecha_envio_contrato}")
                resumen_lineas.append(f"LINK CONTRATO SIN FIRMA: {link_contrato_sin_firma}")

            resumen_texto = "\n".join(resumen_lineas)

            widget_resumen = self.campos["RESUMEN"]
            widget_resumen.config(state="normal")
            widget_resumen.delete("1.0", tk.END)
            widget_resumen.insert("1.0", resumen_texto)
            widget_resumen.config(state="disabled")

        except Exception as e:
            # Este print es útil para depuración, pero en producción podrías querer un log más robusto
            print(f"❌ ERROR generando resumen meet: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def generar_resumen_cita_especialista(self, celular, marca):
        """Generar resumen desde cita_especialista"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            cursor.execute("""
                SELECT entro_cita_especialista, docente_cita_especialista, nombre_especialista,
                       dominio_tema, cuando_llamar, envio_contrato_especialista, servicio,
                       observacion_especialista
                FROM cita_especialista
                WHERE celular = %s AND marca = %s
            """, (celular, marca))
            datos_especialista = cursor.fetchone()

            campos_labels = [
                "ENTRÓ A LA CITA CON ESPECIALISTA", "DOCENTE DE LA CITA CON ESPECIALISTA",
                "NOMBRE DEL ESPECIALISTA", "DOMINIO DEL TEMA", "CUÁNDO LLAMAR",
                "ENVÍO DE CONTRATO (C. ESPECIALISTA)", "SERVICIO", "OBSERVACIÓN (C. ESPECIALISTA)"
            ]
            resumen_lineas = []

            if datos_especialista:
                for i, valor in enumerate(datos_especialista):
                    campo_nombre = campos_labels[i]
                    valor_mostrar = str(valor).strip() if valor and str(valor).strip() else "[VACÍO]"
                    resumen_lineas.append(f"{campo_nombre}: {valor_mostrar}")
            else:
                for campo_nombre in campos_labels:
                    resumen_lineas.append(f"{campo_nombre}: [SIN DATOS]")

            resumen_texto = "\n".join(resumen_lineas)

            widget_resumen = self.campos["RESUMEN DE CITA CON ESPECIALISTA"]
            widget_resumen.config(state="normal")
            widget_resumen.delete("1.0", tk.END)
            widget_resumen.insert("1.0", resumen_texto)
            widget_resumen.config(state="disabled")

        except Exception as e:
            print(f"❌ ERROR generando resumen especialista: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def generar_resumen_explicacion_contrato(self, celular, marca):
        """Generar resumen de la explicación de contrato"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            cursor.execute("""
                SELECT docente_explicacion_contrato, ajustes_contratos, cuando_llamar_explicacion,
                       observaciones_explicacion_contrato
                FROM datos_llamadas
                WHERE celular = %s AND marca = %s
            """, (celular, marca))
            datos_explicacion = cursor.fetchone()

            campos_labels = [
                "DOCENTE DE EXPLICACIÓN DE CONTRATO",
                "AJUSTES DE CONTRATOS",
                "CUANDO LLAMAR",
                "OBSERVACIONES DE EXPLICACIÓN DE CONTRATO"
            ]
            resumen_lineas = []

            if datos_explicacion and any(datos_explicacion): # Check if any data exists
                for i, valor in enumerate(datos_explicacion):
                    campo_nombre = campos_labels[i]
                    valor_mostrar = str(valor).strip() if valor and str(valor).strip() else "[VACÍO]"
                    resumen_lineas.append(f"{campo_nombre}: {valor_mostrar}")
            else:
                resumen_lineas.append("El cliente aún no ha pasado por la explicación del contrato.")

            resumen_texto = "\n".join(resumen_lineas)

            widget_resumen = self.campos["RESUMEN DE EXPLICACIÓN DE CONTRATO"]
            widget_resumen.config(state="normal")
            widget_resumen.delete("1.0", tk.END)
            widget_resumen.insert("1.0", resumen_texto)
            widget_resumen.config(state="disabled")

        except Exception as e:
            print(f"❌ ERROR generando resumen explicación: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_historial_seguimiento(self, celular, marca):
        """Cargar historial de llamadas de seguimiento"""
        self.historial_seguimiento_listbox.delete(0, tk.END)

        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            cursor.execute("""
                SELECT fecha_llamada, hora_llamada, estado_llamada, acuerdos_seguimiento, asesor
                FROM historial_seguimiento_contrato_sin_firma
                WHERE celular = %s AND marca = %s
                ORDER BY fecha_llamada DESC, hora_llamada DESC
            """, (celular, marca))
            llamadas = cursor.fetchall()

            if llamadas:
                for llamada in llamadas:
                    fecha, hora, estado, acuerdos, asesor = llamada
                    asesor_info = f" - {asesor}" if asesor else ""
                    resumen = f"{fecha} {hora}{asesor_info} - {estado}: {acuerdos}"
                    self.historial_seguimiento_listbox.insert(tk.END, resumen)
            else:
                self.historial_seguimiento_listbox.insert(tk.END, "No hay llamadas de seguimiento registradas")

        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar historial: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def abrir_ventana_llamada(self):
        """Abrir ventana para registrar llamada de seguimiento"""
        if not self.current_celular or not self.current_marca:
            messagebox.showwarning("Advertencia", "Debe seleccionar un seguimiento de la lista.")
            return

        VentanaLlamadaSeguimientoContrato(self.ventana, self.current_celular, self.current_marca, self.actualizar_historial_tras_llamada)

    def abrir_ventana_programar_explicacion(self):
        """Abrir ventana para programar explicación de contrato"""
        if not self.current_celular or not self.current_marca:
            messagebox.showwarning("Advertencia", "Debe seleccionar un seguimiento de la lista.")
            return

        VentanaProgramarExplicacion(self.ventana, self.current_celular, self.current_marca, self.actualizar_tras_programacion)

    def abrir_ventana_contrato_firma(self):
        """Abrir ventana para envío de contrato con firma"""
        if not self.current_celular or not self.current_marca:
            messagebox.showwarning("Advertencia", "Debe seleccionar un seguimiento de la lista.")
            return

        VentanaContratoConFirma(self.ventana, self.current_celular, self.current_marca, self.actualizar_tras_contrato_firma)

    def actualizar_historial_tras_llamada(self):
        """Actualizar historial después de registrar una llamada"""
        if self.current_celular and self.current_marca:
            self.cargar_historial_seguimiento(self.current_celular, self.current_marca)

    def actualizar_tras_programacion(self):
        """Actualizar después de programar explicación"""
        if self.current_celular and self.current_marca:
            # Recargar datos del seguimiento actual
            seguimiento_actual = self.ultimo_seleccionado
            if seguimiento_actual:
                self.cargar_datos_seguimiento(seguimiento_actual)

    def actualizar_tras_contrato_firma(self):
        """Actualizar después de enviar contrato con firma"""
        # Refrescar la lista completa ya que el registro puede desaparecer
        self.refrescar_lista()

    def limpiar_campos_formulario(self):
        for campo_key, widget in self.campos.items():
            try:
                if isinstance(widget, tk.Text):
                    widget.config(state="normal")
                    widget.delete("1.0", tk.END)
                    widget.config(state="disabled")
                elif isinstance(widget, ttk.Combobox):
                    widget.set("PENDIENTE")
                else:
                    widget.config(state="normal")
                    widget.delete(0, tk.END)
                    widget.config(state="disabled")
            except Exception as e:
                print(f"Error limpiando campo {campo_key}: {e}")
                continue

        # Limpiar historial
        if self.historial_seguimiento_listbox:
            self.historial_seguimiento_listbox.delete(0, tk.END)
            self.historial_seguimiento_listbox.insert(tk.END, "No hay llamadas de seguimiento registradas")

        self.ultimo_seleccionado = None
        self.current_celular = None
        self.current_marca = None

    def guardar_seguimiento(self):
        """Guardar datos de seguimiento"""
        conn = None
        try:
            if not self.current_celular or not self.current_marca:
                messagebox.showwarning("Advertencia", "Debe seleccionar un seguimiento de la lista.")
                return
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()
            # Obtener valor del campo editable
            desea_explicacion = self.campos["DESEA EXPLICACIÓN DE CONTRATO"].get()
            # Actualizar datos en datos_llamadas
            cursor.execute("""
                UPDATE datos_llamadas SET
                    desea_explicacion_contrato = %s
                WHERE celular = %s AND marca = %s
            """, (desea_explicacion, self.current_celular, self.current_marca))
            conn.commit()
            messagebox.showinfo("✅ Guardado", "Información de seguimiento guardada exitosamente.")
        except Exception as e:
            messagebox.showerror("❌ Error", f"Error al guardar seguimiento: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def refrescar_lista(self):
        self.limpiar_campos_formulario()
        self.cargar_seguimientos()
        messagebox.showinfo("🔄 Refrescar", "Lista actualizada.")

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

class VentanaLlamadaSeguimientoContrato:
    """Ventana para registrar llamadas de seguimiento de contrato sin firma"""
    def __init__(self, parent, celular, marca, callback_actualizacion):
        self.celular = celular
        self.marca = marca
        self.callback_actualizacion = callback_actualizacion

        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Registrar Llamada - Seguimiento Contrato Sin Firma")
        self.ventana.geometry("600x400")
        self.ventana.configure(bg=COLOR_FONDO)
        self.ventana.transient(parent)
        self.ventana.grab_set()

        # Centrar ventana
        self.ventana.update_idletasks()
        x = (self.ventana.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.ventana.winfo_screenheight() // 2) - (400 // 2)
        self.ventana.geometry(f"600x400+{x}+{y}")

        self.crear_interfaz_llamada()

    def crear_interfaz_llamada(self,):
        # Título
        titulo_frame = tk.Frame(self.ventana, bg=COLOR_FONDO)
        titulo_frame.pack(pady=20, fill=tk.X)

        tk.Label(titulo_frame, text="📞 REGISTRAR LLAMADA - CONTRATO SIN FIRMA", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text=f"Cliente: {self.celular} - {self.marca}", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))
        # Frame principal
        main_frame = tk.Frame(self.ventana, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)
        # Información automática
        info_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        info_frame.pack(fill=tk.X, padx=20, pady=15)

        fecha_actual = obtener_fecha_actual()
        hora_actual = obtener_hora_actual()

        tk.Label(info_frame, text=f"📅 Fecha: {fecha_actual}", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w")
        tk.Label(info_frame, text=f"🕐 Hora: {hora_actual}", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w")
        # Campos de la llamada
        campos_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        campos_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        # Estado de la llamada
        tk.Label(campos_frame, text="📋 ESTADO DE LA LLAMADA:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.estado_var = tk.StringVar()
        estado_combo = ttk.Combobox(campos_frame, textvariable=self.estado_var,
                                     values=["CONTACTADO", "NO CONTESTA", "OCUPADO", "REAGENDAR", "INTERESADO", "NO INTERESADO", "REVISANDO CONTRATO", "DUDAS SOBRE CONTRATO", "ACEPTA EXPLICACIÓN"],
                                     font=FUENTE, state="readonly", width=50)
        estado_combo.pack(fill=tk.X, pady=(0, 15))
        estado_combo.set("CONTACTADO")
        # Acuerdos de seguimiento
        tk.Label(campos_frame, text="📝 ACUERDOS DE SEGUIMIENTO:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.acuerdos_text = tk.Text(campos_frame, font=FUENTE, height=8,
                                         bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                         insertbackground=COLOR_TEXTO, wrap=tk.WORD)
        self.acuerdos_text.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        # Asesor
        tk.Label(campos_frame, text="👤 ASESOR:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.asesor_entry = tk.Entry(campos_frame, font=FUENTE,
                                         bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                         insertbackground=COLOR_TEXTO)
        self.asesor_entry.pack(fill=tk.X, pady=(0, 15))
        # Botones
        btn_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        btn_frame.pack(fill=tk.X, padx=20, pady=15)
        btn_guardar = tk.Button(btn_frame, text="💾 GUARDAR LLAMADA", command=self.guardar_llamada,
                                 bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON,
                                 width=20, height=2, relief=tk.RAISED, bd=3)
        btn_guardar.pack(side=tk.LEFT, padx=10)
        btn_cancelar = tk.Button(btn_frame, text="❌ CANCELAR", command=self.cerrar_ventana,
                                 bg=COLOR_BOTON_SALIR, fg="white", font=FUENTE_BOTON,
                                 width=15, height=2, relief=tk.RAISED, bd=3)
        btn_cancelar.pack(side=tk.LEFT, padx=10)
        # Efectos hover
        btn_guardar.bind("<Enter>", lambda e: btn_guardar.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        btn_guardar.bind("<Leave>", lambda e: btn_guardar.config(bg=COLOR_BOTON_GUARDAR))
        btn_cancelar.bind("<Enter>", lambda e: btn_cancelar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_cancelar.bind("<Leave>", lambda e: btn_cancelar.config(bg=COLOR_BOTON_SALIR))
        # Focus en el primer campo
        self.acuerdos_text.focus_set()

    def guardar_llamada(self):
        """Guardar la llamada de seguimiento en la base de datos"""
        conn = None
        try:
            # Validar campos
            estado = self.estado_var.get().strip()
            acuerdos = self.acuerdos_text.get("1.0", tk.END).strip()
            asesor = self.asesor_entry.get().strip()
            if not estado:
                messagebox.showwarning("Advertencia", "Debe seleccionar un estado para la llamada.")
                return
            if not acuerdos:
                messagebox.showwarning("Advertencia", "Debe ingresar los acuerdos de seguimiento.")
                return
            if not asesor:
                messagebox.showwarning("Advertencia", "Debe ingresar el nombre del asesor.")
                return
            # Obtener fecha y hora actual
            fecha_actual = obtener_fecha_actual()
            hora_actual = obtener_hora_actual()
            # Guardar en base de datos
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO historial_seguimiento_contrato_sin_firma
                (celular, marca, fecha_llamada, hora_llamada, estado_llamada, acuerdos_seguimiento, asesor)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (self.celular, self.marca, fecha_actual, hora_actual, estado, acuerdos, asesor))
            conn.commit()
            messagebox.showinfo("✅ Llamada Registrada",
                                 f"Llamada de seguimiento registrada exitosamente.\n\n"
                                 f"Fecha: {fecha_actual}\n"
                                 f"Hora: {hora_actual}\n"
                                 f"Estado: {estado}\n"
                                 f"Asesor: {asesor}")
            # Actualizar historial en ventana principal
            self.callback_actualizacion()
            self.cerrar_ventana()
        except Exception as e:
            messagebox.showerror("❌ Error", f"Error al guardar la llamada: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cerrar_ventana(self):
        """Cerrar la ventana de llamada"""
        self.ventana.grab_release()
        self.ventana.destroy()

class VentanaProgramarExplicacion:
    """Ventana para programar explicación de contrato"""
    def __init__(self, parent, celular, marca, callback_actualizacion):
        self.celular = celular
        self.marca = marca
        self.callback_actualizacion = callback_actualizacion

        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Programar Explicación de Contrato")
        self.ventana.geometry("500x350")
        self.ventana.configure(bg=COLOR_FONDO)
        self.ventana.transient(parent)
        self.ventana.grab_set()

        # Centrar ventana
        self.ventana.update_idletasks()
        x = (self.ventana.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.ventana.winfo_screenheight() // 2) - (350 // 2)
        self.ventana.geometry(f"500x350+{x}+{y}")

        self.crear_interfaz_programacion()

    def crear_interfaz_programacion(self):
        # Título
        titulo_frame = tk.Frame(self.ventana, bg=COLOR_FONDO)
        titulo_frame.pack(pady=20, fill=tk.X)

        tk.Label(titulo_frame, text="📅 PROGRAMAR EXPLICACIÓN DE CONTRATO", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text=f"Cliente: {self.celular} - {self.marca}", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))
        # Frame principal
        main_frame = tk.Frame(self.ventana, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)
        # Campos de programación
        campos_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        campos_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Fecha de explicación
        tk.Label(campos_frame, text="📅 FECHA DE EXPLICACIÓN DE CONTRATO:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.fecha_entry = tk.Entry(campos_frame, font=FUENTE,
                                         bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                         insertbackground=COLOR_TEXTO)
        self.fecha_entry.pack(fill=tk.X, pady=(0, 15))
        self.fecha_entry.insert(0, obtener_fecha_actual())
        # Hora de explicación
        tk.Label(campos_frame, text="🕐 HORA DE EXPLICACIÓN DE CONTRATO:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.hora_entry = tk.Entry(campos_frame, font=FUENTE,
                                     bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                     insertbackground=COLOR_TEXTO)
        self.hora_entry.pack(fill=tk.X, pady=(0, 15))
        # Entró a la explicación
        tk.Label(campos_frame, text="✅ ENTRÓ A LA EXPLICACIÓN DE CONTRATO:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.entro_var = tk.StringVar()
        entro_combo = ttk.Combobox(campos_frame, textvariable=self.entro_var,
                                     values=["PENDIENTE", "NO", "SI"],
                                     font=FUENTE, state="readonly")
        entro_combo.pack(fill=tk.X, pady=(0, 15))
        entro_combo.set("PENDIENTE")
        # Link de explicación
        tk.Label(campos_frame, text="🔗 LINK DE LA EXPLICACIÓN DE CONTRATO:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.link_entry = tk.Entry(campos_frame, font=FUENTE,
                                     bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                     insertbackground=COLOR_TEXTO)
        self.link_entry.pack(fill=tk.X, pady=(0, 15))
        # Botones
        btn_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        btn_frame.pack(fill=tk.X, padx=20, pady=15)
        btn_guardar = tk.Button(btn_frame, text="💾 GUARDAR PROGRAMACIÓN", command=self.guardar_programacion,
                                 bg="#FF6B35", fg="white", font=FUENTE_BOTON,
                                 width=20, height=2, relief=tk.RAISED, bd=3)
        btn_guardar.pack(side=tk.LEFT, padx=10)
        btn_cancelar = tk.Button(btn_frame, text="❌ CANCELAR", command=self.cerrar_ventana,
                                 bg=COLOR_BOTON_SALIR, fg="white", font=FUENTE_BOTON,
                                 width=15, height=2, relief=tk.RAISED, bd=3)
        btn_cancelar.pack(side=tk.LEFT, padx=10)
        # Efectos hover
        btn_guardar.bind("<Enter>", lambda e: btn_guardar.config(bg="#E55A2B"))
        btn_guardar.bind("<Leave>", lambda e: btn_guardar.config(bg="#FF6B35"))
        btn_cancelar.bind("<Enter>", lambda e: btn_cancelar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_cancelar.bind("<Leave>", lambda e: btn_cancelar.config(bg=COLOR_BOTON_SALIR))
        # Focus en el primer campo
        self.hora_entry.focus_set()

    def guardar_programacion(self):
        """Guardar la programación de explicación"""
        conn = None
        try:
            # Obtener valores
            fecha = self.fecha_entry.get().strip()
            hora = self.hora_entry.get().strip()
            entro = self.entro_var.get()
            link = self.link_entry.get().strip()
            if not fecha:
                messagebox.showwarning("Advertencia", "Debe ingresar la fecha de explicación.")
                return
            if not hora:
                messagebox.showwarning("Advertencia", "Debe ingresar la hora de explicación.")
                return
            # Guardar en base de datos
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()
            # Actualizar datos_llamadas
            cursor.execute("""
                UPDATE datos_llamadas SET
                    fecha_explicacion_contrato = %s,
                    hora_explicacion_contrato = %s,
                    entro_explicacion_contrato = %s,
                    link_explicacion_contrato = %s
                WHERE celular = %s AND marca = %s
            """, (fecha, hora, entro, link, self.celular, self.marca))
            conn.commit()
            messagebox.showinfo("✅ Programación Guardada",
                                 f"Explicación de contrato programada exitosamente.\n\n"
                                 f"Fecha: {fecha}\n"
                                 f"Hora: {hora}\n"
                                 f"Entró: {entro}")
            # Actualizar en ventana principal
            self.callback_actualizacion()
            self.cerrar_ventana()
        except Exception as e:
            messagebox.showerror("❌ Error", f"Error al guardar la programación: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cerrar_ventana(self):
        """Cerrar la ventana de programación"""
        self.ventana.grab_release()
        self.ventana.destroy()

class VentanaContratoConFirma:
    """Ventana para envío de contrato con firma"""
    def __init__(self, parent, celular, marca, callback_actualizacion):
        self.celular = celular
        self.marca = marca
        self.callback_actualizacion = callback_actualizacion

        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Envío de Contrato Con Firma")
        self.ventana.geometry("500x300")
        self.ventana.configure(bg=COLOR_FONDO)
        self.ventana.transient(parent)
        self.ventana.grab_set()

        # Centrar ventana
        self.ventana.update_idletasks()
        x = (self.ventana.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.ventana.winfo_screenheight() // 2) - (300 // 2)
        self.ventana.geometry(f"500x300+{x}+{y}")

        self.crear_interfaz_contrato_firma()

    def crear_interfaz_contrato_firma(self):
        # Título
        titulo_frame = tk.Frame(self.ventana, bg=COLOR_FONDO)
        titulo_frame.pack(pady=20, fill=tk.X)

        tk.Label(titulo_frame, text="✍️ ENVÍO DE CONTRATO CON FIRMA", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text=f"Cliente: {self.celular} - {self.marca}", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))
        # Frame principal
        main_frame = tk.Frame(self.ventana, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)
        # Campos de envío
        campos_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        campos_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Fecha de envío
        tk.Label(campos_frame, text="📅 FECHA DE ENVÍO DE CONTRATO CON FIRMA:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.fecha_entry = tk.Entry(campos_frame, font=FUENTE,
                                         bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                         insertbackground=COLOR_TEXTO)
        self.fecha_entry.pack(fill=tk.X, pady=(0, 15))
        self.fecha_entry.insert(0, obtener_fecha_actual())
        # Link del contrato con firma
        tk.Label(campos_frame, text="🔗 LINK DEL CONTRATO CON FIRMA:", font=FUENTE,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))

        self.link_entry = tk.Entry(campos_frame, font=FUENTE,
                                     bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                     insertbackground=COLOR_TEXTO)
        self.link_entry.pack(fill=tk.X, pady=(0, 15))
        # Botones
        btn_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        btn_frame.pack(fill=tk.X, padx=20, pady=15)
        btn_guardar = tk.Button(btn_frame, text="💾 ENVIAR CONTRATO CON FIRMA", command=self.guardar_contrato_firma,
                                 bg="#8E44AD", fg="white", font=FUENTE_BOTON,
                                 width=25, height=2, relief=tk.RAISED, bd=3)
        btn_guardar.pack(side=tk.LEFT, padx=10)
        btn_cancelar = tk.Button(btn_frame, text="❌ CANCELAR", command=self.cerrar_ventana,
                                 bg=COLOR_BOTON_SALIR, fg="white", font=FUENTE_BOTON,
                                 width=15, height=2, relief=tk.RAISED, bd=3)
        btn_cancelar.pack(side=tk.LEFT, padx=10)
        # Efectos hover
        btn_guardar.bind("<Enter>", lambda e: btn_guardar.config(bg="#7D3C98"))
        btn_guardar.bind("<Leave>", lambda e: btn_guardar.config(bg="#8E44AD"))
        btn_cancelar.bind("<Enter>", lambda e: btn_cancelar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_cancelar.bind("<Leave>", lambda e: btn_cancelar.config(bg=COLOR_BOTON_SALIR))
        # Focus en el primer campo
        self.link_entry.focus_set()

    def guardar_contrato_firma(self):
        """Guardar el envío de contrato con firma"""
        conn = None
        try:
            # Obtener valores
            fecha = self.fecha_entry.get().strip()
            link = self.link_entry.get().strip()
            if not fecha:
                messagebox.showwarning("Advertencia", "Debe ingresar la fecha de envío.")
                return
            if not link:
                messagebox.showwarning("Advertencia", "Debe ingresar el link del contrato con firma.")
                return
            # Guardar en base de datos
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()
            # Actualizar datos_llamadas
            cursor.execute("""
                UPDATE datos_llamadas SET
                    fecha_envio_contrato_con_firma = %s,
                    link_contrato_con_firma = %s,
                    estado_contrato_sin_firma = %s
                WHERE celular = %s AND marca = %s
            """, (fecha, link, "CONTRATO ENVIADO", self.celular, self.marca)) # El valor "CONTRATO ENVIADO" es clave
            conn.commit()
            messagebox.showinfo("✅ Contrato Con Firma Enviado",
                                 f"Contrato con firma enviado exitosamente.\n\n"
                                 f"🎉 PROCESO COMPLETADO\n"
                                 f"Este registro saldrá del módulo de seguimiento.")
            # Actualizar en ventana principal
            self.callback_actualizacion()
            self.cerrar_ventana()
        except Exception as e:
            messagebox.showerror("❌ Error", f"Error al enviar contrato con firma: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cerrar_ventana(self):
        """Cerrar la ventana de contrato con firma"""
        self.ventana.grab_release()
        self.ventana.destroy()
