from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll

def abrir_modulo_seguimiento_citas_especialista(ventana_principal):
    ModuloSeguimientoCitasEspecialista(ventana_principal)

class ModuloSeguimientoCitasEspecialista:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
        
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Seguimiento de Citas con Especialista")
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

    def crear_interfaz(self):
        # Título principal
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        
        tk.Label(titulo_frame, text="📋 MÓDULO SEGUIMIENTO DE CITAS CON ESPECIALISTA", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Seguimiento de Citas Validadas con Especialistas", font=FUENTE_SUBTITULO, 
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

        tk.Label(frame_izq, text="📋 CITAS VALIDADAS PARA SEGUIMIENTO", font=FUENTE_SUBTITULO,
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

        tk.Label(frame_der, text="📝 SEGUIMIENTO DE CITA CON ESPECIALISTA", font=FUENTE_SUBTITULO,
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
        for btn, color, hover_color in [
            (btn_llamar, COLOR_BOTON, COLOR_BOTON_HOVER),
            (btn_guardar, COLOR_BOTON_GUARDAR, COLOR_BOTON_GUARDAR_HOVER),
            (btn_refrescar, COLOR_BOTON_REFRESCAR, COLOR_BOTON_REFRESCAR_HOVER)
        ]:
            btn.bind("<Enter>", lambda e, b=btn, hc=hover_color: b.config(bg=hc))
            btn.bind("<Leave>", lambda e, b=btn, nc=color: b.config(bg=nc))

        # HISTORIAL DE LLAMADAS DE SEGUIMIENTO
        frame_historial = tk.Frame(frame_inferior, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_historial.pack(fill=tk.X, padx=50, pady=10)

        tk.Label(frame_historial, text="📚 HISTORIAL DE LLAMADAS DE SEGUIMIENTO", font=FUENTE_SUBTITULO,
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
            "CARRERA", "MAESTRÍA / DOCTORADO", "UNIVERSIDAD"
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

        # RESUMEN CON SCROLL
        tk.Label(form_frame, text="RESUMEN DE CITA CON ESPECIALISTA", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw", padx=(10, 20), pady=6)
        
        # Frame contenedor para el resumen con scroll
        resumen_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
        resumen_frame.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        resumen_frame.grid_columnconfigure(0, weight=1)
        
        # Canvas para el scroll del resumen
        resumen_canvas = tk.Canvas(resumen_frame, height=120, bg=COLOR_ENTRADA_DESHABILITADA, 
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
        def configure_resumen_scroll(event=None):
            resumen_canvas.configure(scrollregion=resumen_canvas.bbox("all"))
            canvas_width = resumen_canvas.winfo_width()
            resumen_canvas.itemconfig(canvas_window, width=canvas_width)
        
        resumen_widget.bind('<Configure>', configure_resumen_scroll)
        resumen_canvas.bind('<Configure>', configure_resumen_scroll)
        
        # Habilitar scroll con rueda del mouse en el resumen
        def _on_resumen_mousewheel(event):
            try:
                if resumen_canvas.winfo_exists():
                    resumen_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except (tk.TclError, AttributeError):
                pass
        
        # Bind del scroll solo cuando el mouse está sobre el área del resumen
        def bind_resumen_scroll(event):
            resumen_canvas.bind_all("<MouseWheel>", _on_resumen_mousewheel)
        
        def unbind_resumen_scroll(event):
            resumen_canvas.unbind_all("<MouseWheel>")
        
        resumen_frame.bind("<Enter>", bind_resumen_scroll)
        resumen_frame.bind("<Leave>", unbind_resumen_scroll)
        
        self.campos["RESUMEN DE CITA CON ESPECIALISTA"] = resumen_widget
        row += 1

        # SECCIÓN 2: CAMPOS EDITABLES (SEGUIMIENTO)
        tk.Label(form_frame, text="✏️ SEGUIMIENTO DE CITA CON ESPECIALISTA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=row, column=0, columnspan=2, pady=(20, 10))
        row += 1
        
        campos_editables = [
            ("ASISTENTE DE SEGUIMIENTO", "entry"),
            ("ENVIAR CONTRATO SIN FIRMA", "combo_sino"),
            ("LINK DEL CONTRATO SIN FIRMA", "entry"),
            ("FECHA DE ENVÍO DE CONTRATO", "entry")
        ]
        
        for campo, tipo in campos_editables:
            tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                    fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="w", 
                                                    padx=(10, 20), pady=6)
            
            if tipo == "combo_sino":
                widget = ttk.Combobox(form_frame, values=["PENDIENTE", "NO", "SI"], 
                                     font=FUENTE, state="readonly")
                widget.set("PENDIENTE")
            else:  # entry
                widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, 
                                fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
            
            widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            self.campos[campo] = widget
            row += 1

    def obtener_seguimientos_disponibles(self):
        """Obtener citas donde validacion_cita_especialista = 'SI' y NO se haya enviado el contrato"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            
            if not conn.is_connected():
                raise Error("No se pudo conectar a MariaDB")
            
            cursor = conn.cursor()
            
            # FILTRO ACTUALIZADO: Solo mostrar registros donde NO se haya completado el envío del contrato
            cursor.execute("""
                SELECT dl.celular, dl.marca, se.fecha_cita_especialista, se.hora_cita_especialista,
                       dl.nombres, dl.apellido_paterno, dl.apellido_materno, dl.carrera, 
                       dl.posgrado, dl.universidad
                FROM datos_llamadas dl
                INNER JOIN seguimiento_especialista se ON dl.celular = se.celular AND dl.marca = se.marca
                INNER JOIN cita_especialista ce ON dl.celular = ce.celular AND dl.marca = ce.marca
                WHERE dl.validacion_cita_especialista = 'SI'
                AND (dl.fecha_envio_contrato IS NULL OR dl.fecha_envio_contrato = '' 
                     OR dl.link_contrato_sin_firma IS NULL OR dl.link_contrato_sin_firma = '')
                ORDER BY se.fecha_cita_especialista ASC, se.hora_cita_especialista ASC
            """)
        
            return cursor.fetchall()
            
        except Error as e:
            messagebox.showerror("Error", f"Error al obtener seguimientos: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_seguimientos(self):
        self.lista_seguimientos.delete(0, tk.END)
        seguimientos = self.obtener_seguimientos_disponibles()
        
        if not seguimientos:
            self.lista_seguimientos.insert(tk.END, "No hay citas validadas pendientes de seguimiento")
            return
            
        for seguimiento in seguimientos:
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = seguimiento[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{fecha} {hora} - {celular} - {nombre_completo} - {marca}"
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
            if "No hay citas" in seguimiento_seleccionado:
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
            
            if not conn.is_connected():
                raise Error("No se pudo conectar a MariaDB")
            
            cursor = conn.cursor()

            # Obtener datos básicos de datos_llamadas
            cursor.execute("""
                SELECT celular, marca, nombres, apellido_paterno, apellido_materno, 
                       carrera, posgrado, universidad, asistente_seguimiento_especialista,
                       enviar_contrato_sin_firma, link_contrato_sin_firma, fecha_envio_contrato
                FROM datos_llamadas 
                WHERE celular = %s AND marca = %s AND validacion_cita_especialista = 'SI'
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
                "UNIVERSIDAD": datos_basicos[7]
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
            
            # Cargar datos editables
            campos_editables_valores = {
                "ASISTENTE DE SEGUIMIENTO": datos_basicos[8],
                "ENVIAR CONTRATO SIN FIRMA": datos_basicos[9],
                "LINK DEL CONTRATO SIN FIRMA": datos_basicos[10],
                "FECHA DE ENVÍO DE CONTRATO": datos_basicos[11]
            }

            for campo_key, valor in campos_editables_valores.items():
                if campo_key in self.campos:
                    widget = self.campos[campo_key]
                    
                    if isinstance(widget, ttk.Combobox):
                        widget.set(str(valor) if valor else "PENDIENTE")
                    else:  # Entry
                        widget.delete(0, tk.END)
                        if valor:
                            widget.insert(0, str(valor))
            
            # Cargar historial de llamadas de seguimiento
            self.cargar_historial_seguimiento(celular, marca)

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
                raise Error("No se pudo conectar a MariaDB")
            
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
            
        except Error as e:
            print(f"❌ ERROR: {e}")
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
            
            if not conn.is_connected():
                raise Error("No se pudo conectar a MariaDB")
            
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT fecha_llamada, hora_llamada, estado_llamada, acuerdos_seguimiento, asesor 
                FROM historial_seguimiento_citas_especialista 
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
                
        except Error as e:
            messagebox.showerror("Error", f"Error al cargar historial: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def abrir_ventana_llamada(self):
        """Abrir ventana para registrar llamada de seguimiento"""
        if not self.current_celular or not self.current_marca:
            messagebox.showwarning("Advertencia", "Debe seleccionar un seguimiento de la lista.")
            return
        
        VentanaLlamadaSeguimientoCitas(self.ventana, self.current_celular, self.current_marca, self.actualizar_historial_tras_llamada)

    def actualizar_historial_tras_llamada(self):
        """Actualizar historial después de registrar una llamada"""
        if self.current_celular and self.current_marca:
            self.cargar_historial_seguimiento(self.current_celular, self.current_marca)

    def limpiar_campos_formulario(self):
        for campo_key, widget in self.campos.items():
            try:
                if campo_key in ["CELULAR", "MARCA", "NOMBRES", "APELLIDO PATERNO", "APELLIDO MATERNO",
                               "CARRERA", "MAESTRÍA / DOCTORADO", "UNIVERSIDAD", "RESUMEN DE CITA CON ESPECIALISTA"]:
                    # Campos no editables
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
                    else:
                        widget.delete(0, tk.END)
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
            
            if not conn.is_connected():
                raise Error("No se pudo conectar a MariaDB")
            
            cursor = conn.cursor()

            # Obtener valores de los campos editables
            datos_seguimiento = {
                'asistente_seguimiento_especialista': self.campos["ASISTENTE DE SEGUIMIENTO"].get().strip(),
                'enviar_contrato_sin_firma': self.campos["ENVIAR CONTRATO SIN FIRMA"].get(),
                'link_contrato_sin_firma': self.campos["LINK DEL CONTRATO SIN FIRMA"].get().strip(),
                'fecha_envio_contrato': self.campos["FECHA DE ENVÍO DE CONTRATO"].get().strip()
            }

            # Actualizar datos en datos_llamadas
            cursor.execute("""
                UPDATE datos_llamadas SET 
                    asistente_seguimiento_especialista = %s, 
                    enviar_contrato_sin_firma = %s, 
                    link_contrato_sin_firma = %s,
                    fecha_envio_contrato = %s
                WHERE celular = %s AND marca = %s
            """, (
                datos_seguimiento['asistente_seguimiento_especialista'],
                datos_seguimiento['enviar_contrato_sin_firma'],
                datos_seguimiento['link_contrato_sin_firma'],
                datos_seguimiento['fecha_envio_contrato'],
                self.current_celular,
                self.current_marca
            ))

            conn.commit()
            
            # Verificar si se completó el envío del contrato
            if (datos_seguimiento['fecha_envio_contrato'] and 
                datos_seguimiento['link_contrato_sin_firma'] and
                datos_seguimiento['fecha_envio_contrato'].strip() != '' and
                datos_seguimiento['link_contrato_sin_firma'].strip() != ''):
                
                messagebox.showinfo("✅ Guardado", 
                                  "Información de seguimiento guardada exitosamente.\n\n"
                                  "🎉 CONTRATO ENVIADO COMPLETADO\n"
                                  "Este registro desaparecerá de la lista al refrescar.")
                
                # Refrescar automáticamente la lista
                self.refrescar_lista()
            else:
                messagebox.showinfo("✅ Guardado", "Información de seguimiento guardada exitosamente.")

        except Error as e:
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


class VentanaLlamadaSeguimientoCitas:
    """Ventana para registrar llamadas de seguimiento de citas con especialista"""
    def __init__(self, parent, celular, marca, callback_actualizacion):
        self.celular = celular
        self.marca = marca
        self.callback_actualizacion = callback_actualizacion
        
        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Registrar Llamada de Seguimiento - Citas con Especialista")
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

    def crear_interfaz_llamada(self):
        # Título
        titulo_frame = tk.Frame(self.ventana, bg=COLOR_FONDO)
        titulo_frame.pack(pady=20, fill=tk.X)
        
        tk.Label(titulo_frame, text="📞 REGISTRAR LLAMADA DE SEGUIMIENTO", font=FUENTE_TITULO, 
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
                                   values=["CONTACTADO", "NO CONTESTA", "OCUPADO", "REAGENDAR", "INTERESADO", "NO INTERESADO", "CONTRATO ENVIADO", "CONTRATO FIRMADO"],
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
            
            if not conn.is_connected():
                raise Error("No se pudo conectar a MariaDB")
            
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO historial_seguimiento_citas_especialista 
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

        except Error as e:
            messagebox.showerror("❌ Error", f"Error al guardar la llamada: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cerrar_ventana(self):
        """Cerrar la ventana de llamada"""
        self.ventana.grab_release()
        self.ventana.destroy()
