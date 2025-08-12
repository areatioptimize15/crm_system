from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll

def abrir_modulo_validacion_cita_especialista(ventana_principal):
    ModuloValidacionCitaEspecialista(ventana_principal)

class ModuloValidacionCitaEspecialista:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
        
        # Verificar y agregar campos faltantes
        self.verificar_campos_validacion()
        
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Validación Cita con Especialista")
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
        self.lista_validaciones = None
        
        self.crear_interfaz()
        self.cargar_validaciones()

        # Habilitar scroll con rueda del mouse
        def _on_mousewheel(event):
            try:
                if self.canvas.winfo_exists() and self.ventana.winfo_exists():
                    self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except (tk.TclError, AttributeError):
                pass

        self.canvas.bind_all("<MouseWheel>", _on_mousewheel)
        self._mousewheel_handler = _on_mousewheel

    def verificar_campos_validacion(self):
        """Verificar y agregar campos faltantes para validación de especialista"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            
            if not conn.is_connected():
                return
                
            cursor = conn.cursor()
            
            # Verificar columnas existentes
            cursor.execute("""
                SELECT COLUMN_NAME 
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = 'crm' 
                AND TABLE_NAME = 'datos_llamadas'
            """)
            columnas_existentes = [col[0] for col in cursor.fetchall()]
            
            # Campos necesarios
            campos_necesarios = [
                'asistente_supervision_cita_especialista',
                'clasificacion_cita_especialista', 
                'grabacion_cita_especialista',
                'observaciones_grabacion_cita_especialista',
                'validacion_cita_especialista'
            ]
            
            # Agregar campos faltantes
            for campo in campos_necesarios:
                if campo not in columnas_existentes:
                    try:
                        cursor.execute(f"ALTER TABLE datos_llamadas ADD COLUMN {campo} TEXT")
                        print(f"✅ Campo '{campo}' agregado")
                    except mysql.connector.Error:
                        pass  # Campo ya existe
            
            conn.commit()
            
        except Error as e:
            print(f"Error verificando campos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def crear_interfaz(self):
        # Título principal
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        
        tk.Label(titulo_frame, text="✅ MÓDULO VALIDACIÓN CITA CON ESPECIALISTA", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Validación y Supervisión de Citas con Especialistas", font=FUENTE_SUBTITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        # Frame principal
        frame_principal = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_principal.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        frame_principal.grid_rowconfigure(0, weight=1)
        frame_principal.grid_columnconfigure(0, weight=0, minsize=400)
        frame_principal.grid_columnconfigure(1, weight=1)

        # Panel izquierdo - Lista de validaciones
        frame_izq = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=10, ipadx=10)

        tk.Label(frame_izq, text="📋 CITAS CON ESPECIALISTA PARA VALIDAR", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=15)

        lista_frame, self.lista_validaciones = crear_listbox_con_scroll(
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
        
        self.lista_validaciones.bind("<<ListboxSelect>>", self.on_select_validacion)

        # Panel derecho - Formulario de validación
        frame_der = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_der.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=10)

        frame_der.grid_rowconfigure(1, weight=1)
        frame_der.grid_columnconfigure(0, weight=1)

        tk.Label(frame_der, text="📝 VALIDACIÓN DE LA CITA CON ESPECIALISTA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, pady=20)

        self.crear_formulario_validacion(frame_der)

        # Frame inferior para botones
        frame_inferior = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_inferior.pack(fill=tk.X, pady=20)

        frame_botones = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        frame_botones.pack(pady=10)
        
        btn_corregir = tk.Button(frame_botones, text="🔧 CORREGIR ERRORES", command=self.abrir_correccion_errores,
                                bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON, 
                                width=20, height=2, relief=tk.RAISED, bd=3,
                                activebackground=COLOR_BOTON_REFRESCAR_HOVER)
        btn_corregir.pack(side=tk.LEFT, padx=15)

        btn_guardar = tk.Button(frame_botones, text="💾 GUARDAR VALIDACIÓN", command=self.guardar_validacion,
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
        for btn, color, hover_color in [
            (btn_corregir, COLOR_BOTON_REFRESCAR, COLOR_BOTON_REFRESCAR_HOVER),
            (btn_guardar, COLOR_BOTON_GUARDAR, COLOR_BOTON_GUARDAR_HOVER),
            (btn_refrescar, COLOR_BOTON_REFRESCAR, COLOR_BOTON_REFRESCAR_HOVER)
        ]:
            btn.bind("<Enter>", lambda e, b=btn, hc=hover_color: b.config(bg=hc))
            btn.bind("<Leave>", lambda e, b=btn, nc=color: b.config(bg=nc))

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

    def crear_formulario_validacion(self, parent):
        form_frame = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        form_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)
        form_frame.grid_columnconfigure(1, weight=1)
        
        # SECCIÓN 1: CAMPOS FIJOS (BLOQUEADOS)
        tk.Label(form_frame, text="📋 INFORMACIÓN BÁSICA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, columnspan=2, pady=(0, 10))
        
        campos_fijos = [
            "ENTRÓ A LA CITA CON ESPECIALISTA?", "CELULAR", "MARCA", "NOMBRES", 
            "APELLIDO PATERNO", "APELLIDO MATERNO", "CARRERA", "MAESTRÍA / DOCTORADO", "UNIVERSIDAD"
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

        # SECCIÓN 2: RESUMEN AUTOMÁTICO
        tk.Label(form_frame, text="📄 RESUMEN AUTOMÁTICO", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=row, column=0, columnspan=2, pady=(20, 10))
        row += 1
        
        # RESUMEN
        tk.Label(form_frame, text="RESUMEN", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw", padx=(10, 20), pady=6)
        
        resumen_widget = tk.Text(form_frame, font=FUENTE, height=8, bg=COLOR_ENTRADA_DESHABILITADA, 
                               fg=COLOR_TEXTO_SECUNDARIO, state="disabled", wrap=tk.WORD)
        resumen_widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        self.campos["RESUMEN"] = resumen_widget
        row += 1

        # SECCIÓN 3: CAMPOS EDITABLES
        tk.Label(form_frame, text="✏️ VALIDACIÓN Y SUPERVISIÓN", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=row, column=0, columnspan=2, pady=(20, 10))
        row += 1
        
        campos_editables = [
            ("ASISTENTE DE SUPERVISIÓN DE CITA CON ESPECIALISTA", "entry"),
            ("CLASIFICACIÓN (CITA CON ESPECIALISTA)", "entry"),
            ("GRABACIÓN (CITA CON ESPECIALISTA)", "entry"),
            ("OBSERVACIONES DE LA GRABACIÓN (CITA CON ESPECIALISTA)", "text"),
            ("VALIDACIÓN DE CITA CON ESPECIALISTA?", "combo_sino")
        ]
        
        for campo, tipo in campos_editables:
            tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                    fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw" if tipo == "text" else "w", 
                                                    padx=(10, 20), pady=6)
            
            if tipo == "combo_sino":
                widget = ttk.Combobox(form_frame, values=["PENDIENTE", "NO", "SI"], 
                                     font=FUENTE, state="readonly")
                widget.set("PENDIENTE")
            elif tipo == "text":
                widget = tk.Text(form_frame, font=FUENTE, height=3, bg=COLOR_ENTRADA_NORMAL, 
                               fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO, wrap=tk.WORD)
            else:  # entry
                widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, 
                                fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
            
            widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            self.campos[campo] = widget
            row += 1

    def obtener_citas_para_validar(self):
        """Obtener citas donde entro_cita_especialista = 'SI' y validacion_cita_especialista != 'SI'"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            
            if not conn.is_connected():
                return []
                
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT dl.celular, dl.marca, se.fecha_cita_especialista, se.hora_cita_especialista,
                       dl.nombres, dl.apellido_paterno, dl.apellido_materno, dl.carrera, 
                       dl.posgrado, dl.universidad, ce.entro_cita_especialista
                FROM datos_llamadas dl
                INNER JOIN seguimiento_especialista se ON dl.celular = se.celular AND dl.marca = se.marca
                INNER JOIN cita_especialista ce ON dl.celular = ce.celular AND dl.marca = ce.marca
                WHERE ce.entro_cita_especialista = 'SI'
                AND (dl.validacion_cita_especialista IS NULL OR dl.validacion_cita_especialista != 'SI')
                ORDER BY se.fecha_cita_especialista ASC, se.hora_cita_especialista ASC
            """)
        
            return cursor.fetchall()
            
        except Error as e:
            messagebox.showerror("Error", f"Error al obtener citas para validar: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_validaciones(self):
        self.lista_validaciones.delete(0, tk.END)
        validaciones = self.obtener_citas_para_validar()
        
        if not validaciones:
            self.lista_validaciones.insert(tk.END, "No hay citas con especialista pendientes de validación")
            return
            
        for validacion in validaciones:
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = validacion[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{fecha} {hora} - {celular} - {nombre_completo} - {marca}"
            self.lista_validaciones.insert(tk.END, display_text)

    def on_select_validacion(self, event):
        if self.cargando_datos:
            return
            
        try:
            seleccion = self.lista_validaciones.curselection()
            if not seleccion:
                return
                
            indice_actual = seleccion[0]
            validacion_actual = self.lista_validaciones.get(indice_actual)
            
            if self.ultimo_seleccionado == validacion_actual:
                return
                
            self.ultimo_seleccionado = validacion_actual
            self.cargar_datos_validacion(validacion_actual)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error en selección: {e}")

    def cargar_datos_validacion(self, validacion_seleccionada):
        if self.cargando_datos:
            return
        
        self.cargando_datos = True
        self.limpiar_campos_formulario()
        
        conn = None
        try:
            if "No hay citas" in validacion_seleccionada:
                return
            
            partes = validacion_seleccionada.split(" - ")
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
            
            if not conn.is_connected():
                return
                
            cursor = conn.cursor()

            # Obtener datos de datos_llamadas y cita_especialista
            cursor.execute("""
                SELECT dl.celular, dl.marca, dl.nombres, dl.apellido_paterno, dl.apellido_materno, 
                       dl.carrera, dl.posgrado, dl.universidad, ce.entro_cita_especialista,
                       dl.asistente_supervision_cita_especialista, dl.clasificacion_cita_especialista,
                       dl.grabacion_cita_especialista, dl.observaciones_grabacion_cita_especialista,
                       dl.validacion_cita_especialista
                FROM datos_llamadas dl
                INNER JOIN cita_especialista ce ON dl.celular = ce.celular AND dl.marca = ce.marca
                WHERE dl.celular = %s AND dl.marca = %s AND ce.entro_cita_especialista = 'SI'
            """, (celular, marca))
        
            datos = cursor.fetchone()
        
            if not datos:
                messagebox.showerror("Error", "No se encontraron datos para esta validación.")
                return

            # Cargar campos fijos
            campos_fijos_valores = {
                "ENTRÓ A LA CITA CON ESPECIALISTA?": datos[8],
                "CELULAR": datos[0],
                "MARCA": datos[1],
                "NOMBRES": datos[2],
                "APELLIDO PATERNO": datos[3],
                "APELLIDO MATERNO": datos[4],
                "CARRERA": datos[5],
                "MAESTRÍA / DOCTORADO": datos[6],
                "UNIVERSIDAD": datos[7]
            }

            for campo_key, valor in campos_fijos_valores.items():
                if campo_key in self.campos:
                    widget = self.campos[campo_key]
                    widget.config(state="normal")
                    widget.delete(0, tk.END)
                    if valor:
                        widget.insert(0, str(valor))
                    widget.config(state="disabled")

            # Generar resumen desde cita_especialista
            self.generar_resumen_desde_cita_especialista(celular, marca)

            # Cargar campos editables
            campos_editables_valores = {
                "ASISTENTE DE SUPERVISIÓN DE CITA CON ESPECIALISTA": datos[9],
                "CLASIFICACIÓN (CITA CON ESPECIALISTA)": datos[10],
                "GRABACIÓN (CITA CON ESPECIALISTA)": datos[11],
                "OBSERVACIONES DE LA GRABACIÓN (CITA CON ESPECIALISTA)": datos[12],
                "VALIDACIÓN DE CITA CON ESPECIALISTA?": datos[13]
            }

            for campo_key, valor in campos_editables_valores.items():
                if campo_key in self.campos:
                    widget = self.campos[campo_key]
                    
                    if isinstance(widget, ttk.Combobox):
                        widget.set(str(valor) if valor else "PENDIENTE")
                    elif isinstance(widget, tk.Text):
                        widget.delete("1.0", tk.END)
                        if valor:
                            widget.insert("1.0", str(valor))
                    else:  # Entry
                        widget.delete(0, tk.END)
                        if valor:
                            widget.insert(0, str(valor))

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
            self.cargando_datos = False

    def generar_resumen_desde_cita_especialista(self, celular, marca):
        """Generar resumen desde cita_especialista"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            
            if not conn.is_connected():
                return
                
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
            
            widget_resumen = self.campos["RESUMEN"]
            widget_resumen.config(state="normal")
            widget_resumen.delete("1.0", tk.END)
            widget_resumen.insert("1.0", resumen_texto)
            widget_resumen.config(state="disabled")
            
        except Error as e:
            print(f"❌ ERROR: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def limpiar_campos_formulario(self):
        for campo_key, widget in self.campos.items():
            try:
                if campo_key in ["ENTRÓ A LA CITA CON ESPECIALISTA?", "CELULAR", "MARCA", "NOMBRES", 
                               "APELLIDO PATERNO", "APELLIDO MATERNO", "CARRERA", "MAESTRÍA / DOCTORADO", 
                               "UNIVERSIDAD", "RESUMEN"]:
                    # Campos bloqueados
                    if isinstance(widget, tk.Text):
                        widget.config(state="normal")
                        widget.delete("1.0", tk.END)
                        widget.config(state="disabled")
                    else:
                        widget.config(state="normal")
                        widget.delete(0, tk.END)
                        widget.config(state="disabled")
                else:
                    # Campos editables
                    if isinstance(widget, ttk.Combobox):
                        widget.set("PENDIENTE")
                    elif isinstance(widget, tk.Text):
                        widget.delete("1.0", tk.END)
                    else:
                        widget.delete(0, tk.END)
            except Exception as e:
                print(f"Error limpiando campo {campo_key}: {e}")
                continue
        
        self.ultimo_seleccionado = None
        self.current_celular = None
        self.current_marca = None

    def abrir_correccion_errores(self):
        if not self.current_celular or not self.current_marca:
            messagebox.showwarning("Advertencia", "Debe seleccionar una cita de la lista.")
            return
        
        VentanaCorreccionErroresEspecialista(self.ventana, self.current_celular, self.current_marca, self.actualizar_datos_tras_correccion)

    def actualizar_datos_tras_correccion(self):
        if self.ultimo_seleccionado:
            self.cargar_datos_validacion(self.ultimo_seleccionado)

    def guardar_validacion(self):
        conn = None
        try:
            if not self.current_celular or not self.current_marca:
                messagebox.showwarning("Advertencia", "Debe seleccionar una cita de la lista.")
                return

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            
            if not conn.is_connected():
                return
                
            cursor = conn.cursor()

            datos_actualizados = {
                'asistente_supervision_cita_especialista': self.campos["ASISTENTE DE SUPERVISIÓN DE CITA CON ESPECIALISTA"].get().strip(),
                'clasificacion_cita_especialista': self.campos["CLASIFICACIÓN (CITA CON ESPECIALISTA)"].get().strip(),
                'grabacion_cita_especialista': self.campos["GRABACIÓN (CITA CON ESPECIALISTA)"].get().strip(),
                'observaciones_grabacion_cita_especialista': self.campos["OBSERVACIONES DE LA GRABACIÓN (CITA CON ESPECIALISTA)"].get("1.0", tk.END).strip(),
                'validacion_cita_especialista': self.campos["VALIDACIÓN DE CITA CON ESPECIALISTA?"].get()
            }

            # Agregar fecha y hora de validación si se marca como SI
            if datos_actualizados['validacion_cita_especialista'] == "SI":
                fecha_actual = obtener_fecha_actual()
                hora_actual = obtener_hora_actual()
                
                cursor.execute("""
                    UPDATE datos_llamadas SET 
                        asistente_supervision_cita_especialista = %s, 
                        clasificacion_cita_especialista = %s, 
                        grabacion_cita_especialista = %s,
                        observaciones_grabacion_cita_especialista = %s, 
                        validacion_cita_especialista = %s,
                        fecha_validacion_cita_especialista = %s,
                        hora_validacion_cita_especialista = %s
                    WHERE celular = %s AND marca = %s
                """, (
                    datos_actualizados['asistente_supervision_cita_especialista'],
                    datos_actualizados['clasificacion_cita_especialista'],
                    datos_actualizados['grabacion_cita_especialista'],
                    datos_actualizados['observaciones_grabacion_cita_especialista'],
                    datos_actualizados['validacion_cita_especialista'],
                    fecha_actual,
                    hora_actual,
                    self.current_celular,
                    self.current_marca
                ))
            else:
                cursor.execute("""
                    UPDATE datos_llamadas SET 
                        asistente_supervision_cita_especialista = %s, 
                        clasificacion_cita_especialista = %s, 
                        grabacion_cita_especialista = %s,
                        observaciones_grabacion_cita_especialista = %s, 
                        validacion_cita_especialista = %s
                    WHERE celular = %s AND marca = %s
                """, (
                    datos_actualizados['asistente_supervision_cita_especialista'],
                    datos_actualizados['clasificacion_cita_especialista'],
                    datos_actualizados['grabacion_cita_especialista'],
                    datos_actualizados['observaciones_grabacion_cita_especialista'],
                    datos_actualizados['validacion_cita_especialista'],
                    self.current_celular,
                    self.current_marca
                ))

            conn.commit()

            if datos_actualizados['validacion_cita_especialista'] == "SI":
                messagebox.showinfo("✅ Validación Completada", 
                                  "Validación guardada exitosamente. La cita ha sido validada completamente y removida de la lista.")
                self.refrescar_lista()
            else:
                messagebox.showinfo("✅ Guardado", "Información de validación guardada exitosamente.")

        except Error as e:
            messagebox.showerror("❌ Error", f"Error al guardar validación: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def refrescar_lista(self):
        self.limpiar_campos_formulario()
        self.cargar_validaciones()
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


class VentanaCorreccionErroresEspecialista:
    def __init__(self, parent, celular, marca, callback_actualizacion):
        self.celular = celular
        self.marca = marca
        self.callback_actualizacion = callback_actualizacion
        self.campos = {}
        
        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Corrección de Errores - Cita con Especialista")
        self.ventana.geometry("900x700")
        self.ventana.configure(bg=COLOR_FONDO)
        self.ventana.transient(parent)
        self.ventana.grab_set()
        
        self.crear_interfaz_correccion()
        self.cargar_datos_para_correccion()

    def crear_interfaz_correccion(self):
        titulo_frame = tk.Frame(self.ventana, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        
        tk.Label(titulo_frame, text="🔧 CORRECCIÓN DE ERRORES", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text=f"Editando datos de cita con especialista - {self.celular}", font=FUENTE_SUBTITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        canvas = tk.Canvas(self.ventana, bg=COLOR_FONDO, highlightthickness=0)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(self.ventana, orient="vertical", command=canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        canvas.configure(yscrollcommand=scrollbar.set)

        form_frame = tk.Frame(canvas, bg=COLOR_FONDO)
        canvas.create_window((0, 0), window=form_frame, anchor="nw")

        form_frame.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        campos_correccion = [
            "ENTRÓ A LA CITA CON ESPECIALISTA", "DOCENTE DE LA CITA CON ESPECIALISTA",
            "NOMBRE DEL ESPECIALISTA", "DOMINIO DEL TEMA", "CUÁNDO LLAMAR",
            "ENVÍO DE CONTRATO (C. ESPECIALISTA)", "SERVICIO", "OBSERVACIÓN (C. ESPECIALISTA)"
        ]

        for i, campo in enumerate(campos_correccion):
            tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO, 
                    fg=COLOR_TEXTO, anchor="w").grid(row=i, column=0, sticky="w", padx=15, pady=8)
            
            if campo in ["OBSERVACIÓN (C. ESPECIALISTA)"]:
                widget = tk.Text(form_frame, font=FUENTE, width=60, height=3,
                               bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                               insertbackground=COLOR_TEXTO, wrap=tk.WORD)
            elif campo in ["ENTRÓ A LA CITA CON ESPECIALISTA", "ENVÍO DE CONTRATO (C. ESPECIALISTA)"]:
                widget = ttk.Combobox(form_frame, values=["PENDIENTE", "NO", "SI"], 
                                     font=FUENTE, width=57, state="readonly")
            else:
                widget = tk.Entry(form_frame, font=FUENTE, width=60,
                                bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                insertbackground=COLOR_TEXTO)
            
            widget.grid(row=i, column=1, padx=15, pady=8, sticky="w")
            self.campos[campo] = widget

        btn_frame = tk.Frame(form_frame, bg=COLOR_FONDO)
        btn_frame.grid(row=len(campos_correccion), column=0, columnspan=2, pady=20)

        btn_guardar = tk.Button(btn_frame, text="💾 GUARDAR CORRECCIONES", command=self.guardar_correcciones,
                               bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON, 
                               width=20, height=2, relief=tk.RAISED, bd=3)
        btn_guardar.pack(side=tk.LEFT, padx=10)

        btn_cancelar = tk.Button(btn_frame, text="❌ CANCELAR", command=self.cerrar_ventana,
                                bg=COLOR_BOTON_SALIR, fg="white", font=FUENTE_BOTON, 
                                width=15, height=2, relief=tk.RAISED, bd=3)
        btn_cancelar.pack(side=tk.LEFT, padx=10)

    def cargar_datos_para_correccion(self):
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            
            if not conn.is_connected():
                return
                
            cursor = conn.cursor()

            cursor.execute("""
                SELECT entro_cita_especialista, docente_cita_especialista, nombre_especialista,
                       dominio_tema, cuando_llamar, envio_contrato_especialista, servicio,
                       observacion_especialista
                FROM cita_especialista WHERE celular = %s AND marca = %s
            """, (self.celular, self.marca))
            
            datos = cursor.fetchone()
            
            if datos:
                campos_labels = [
                    "ENTRÓ A LA CITA CON ESPECIALISTA", "DOCENTE DE LA CITA CON ESPECIALISTA",
                    "NOMBRE DEL ESPECIALISTA", "DOMINIO DEL TEMA", "CUÁNDO LLAMAR",
                    "ENVÍO DE CONTRATO (C. ESPECIALISTA)", "SERVICIO", "OBSERVACIÓN (C. ESPECIALISTA)"
                ]

                for i, valor in enumerate(datos):
                    campo_key = campos_labels[i]
                    if campo_key in self.campos:
                        widget = self.campos[campo_key]
                        
                        if isinstance(widget, tk.Text):
                            widget.delete("1.0", tk.END)
                            if valor:
                                widget.insert("1.0", str(valor))
                        elif isinstance(widget, ttk.Combobox):
                            widget.set(str(valor) if valor else "PENDIENTE")
                        else:
                            widget.delete(0, tk.END)
                            if valor:
                                widget.insert(0, str(valor))

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def guardar_correcciones(self):
        conn = None
        try:
            asistente = simpledialog.askstring("Asistente", "Ingrese su nombre:")
            if not asistente:
                return

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            
            if not conn.is_connected():
                return
                
            cursor = conn.cursor()

            campos_map = {
                "ENTRÓ A LA CITA CON ESPECIALISTA": "entro_cita_especialista",
                "DOCENTE DE LA CITA CON ESPECIALISTA": "docente_cita_especialista",
                "NOMBRE DEL ESPECIALISTA": "nombre_especialista",
                "DOMINIO DEL TEMA": "dominio_tema",
                "CUÁNDO LLAMAR": "cuando_llamar",
                "ENVÍO DE CONTRATO (C. ESPECIALISTA)": "envio_contrato_especialista",
                "SERVICIO": "servicio",
                "OBSERVACIÓN (C. ESPECIALISTA)": "observacion_especialista"
            }

            datos_nuevos = {}
            for campo_key, db_field in campos_map.items():
                if campo_key in self.campos:
                    widget = self.campos[campo_key]
                    
                    if isinstance(widget, tk.Text):
                        valor_nuevo = widget.get("1.0", tk.END).strip()
                    elif isinstance(widget, ttk.Combobox):
                        valor_nuevo = widget.get()
                    else:
                        valor_nuevo = widget.get().strip()
                    
                    datos_nuevos[db_field] = valor_nuevo

            # Actualizar cita_especialista
            set_clause = ", ".join([f"{field} = %s" for field in datos_nuevos.keys()])
            values = list(datos_nuevos.values()) + [self.celular, self.marca]
            
            cursor.execute(f"""
                UPDATE cita_especialista SET {set_clause}
                WHERE celular = %s AND marca = %s
            """, values)

            # Actualizar asistente en datos_llamadas
            fecha_actual = obtener_fecha_actual()
            hora_actual = obtener_hora_actual()
            
            cursor.execute("""
                UPDATE datos_llamadas SET 
                    asistente_supervision_cita_especialista = %s,
                    fecha_correccion_cita_especialista = %s,
                    hora_correccion_cita_especialista = %s
                WHERE celular = %s AND marca = %s
            """, (asistente, fecha_actual, hora_actual, self.celular, self.marca))

            conn.commit()
            messagebox.showinfo("✅ Guardado", "Correcciones guardadas exitosamente.")
            
            self.callback_actualizacion()
            self.cerrar_ventana()

        except Error as e:
            messagebox.showerror("❌ Error", f"Error: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cerrar_ventana(self):
        self.ventana.grab_release()
        self.ventana.destroy()
