from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll
from campo_adaptativo import crear_campo_adaptativo


def abrir_modulo_validacion_cita_meet(ventana_principal):
    ModuloValidacionCitaMeet(ventana_principal)

class ModuloValidacionCitaMeet:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
        
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Validación Cita Meet")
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

    
    def crear_interfaz(self):
        # Título principal
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        
        tk.Label(titulo_frame, text="✅ MÓDULO VALIDACIÓN CITA MEET", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Validación y Supervisión de Reuniones Completadas", font=FUENTE_SUBTITULO, 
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

        tk.Label(frame_izq, text="📋 CITAS PARA VALIDAR", font=FUENTE_SUBTITULO,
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

        tk.Label(frame_der, text="📝 VALIDACIÓN DE LA CITA", font=FUENTE_SUBTITULO,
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

        # Lista de campos en formato: (etiqueta, tipo, bloqueado)
        campos_info = [
            ("ENTRÓ AL MEET?", "entry", True),
            ("CELULAR", "entry", True),
            ("MARCA", "entry", True),
            ("NOMBRES", "entry", False),
            ("APELLIDO PATERNO", "entry", False),
            ("APELLIDO MATERNO", "entry", False),
            ("CARRERA", "combo", False),
            ("POSGRADO", "combo", False),
            ("UNIVERSIDAD", "combo", False),
            ("RESUMEN", "area", True),
            ("RESÚMENES ANTERIORES (MEET)", "area", True),
            ("ASISTENTE DE SUPERVISIÓN DE CITA MEET", "combo", False),
            ("CLASIFICACIÓN (MEET)", "combo", False),
            ("SE ANOTÓ EN LAS AGENDAS (?) (MEET)", "combo1", False),
            ("SE ENVIÓ BROCHURE?", "combo1", False),
            ("GRABACIÓN (MEET)", "entry", False),
            ("OBSERVACIONES DE LA GRABACIÓN (MEET)", "area", False),
            ("VALIDACIÓN DE CITA MEET?", "combo1", False),
        ]

        for i, (campo, tipo, bloqueado) in enumerate(campos_info):
            lbl = tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO,
                        fg=COLOR_TEXTO, anchor="w")
            lbl.grid(row=i, column=0, sticky="w", padx=(10, 20), pady=6)

            widget = None

            if tipo == "combo1":
                widget = ttk.Combobox(form_frame, values=["PENDIENTE", "NO", "SI"],
                                    font=FUENTE, state="readonly")
                widget.set("PENDIENTE")

            elif tipo == "area":
                if campo in ["RESUMEN", "RESÚMENES ANTERIORES (MEET)"]:
                    area_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
                    area_frame.grid(row=i, column=1, sticky="nsew", padx=(20, 10), pady=8)

                    text_widget = tk.Text(area_frame, font=FUENTE, height=10, wrap=tk.WORD,
                                        bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                        insertbackground=COLOR_TEXTO)
                    scrollbar = tk.Scrollbar(area_frame, command=text_widget.yview)
                    text_widget.configure(yscrollcommand=scrollbar.set)

                    text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

                    widget = text_widget  # NO LE HAGAS GRID AL TEXT, solo al area_frame
                else:
                    widget = tk.Text(form_frame, font=FUENTE, height=4, wrap=tk.WORD,
                                    bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                    insertbackground=COLOR_TEXTO)
                    widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)

       
            elif tipo == "entry":
                widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL,
                                fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)

            elif tipo in ["combo", "fecha", "entero"]:
                widget = crear_campo_adaptativo(form_frame, campo, tipo)

            else:
                widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL,
                                fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
            if not (tipo == "area" and campo in ["RESUMEN", "RESÚMENES ANTERIORES (MEET)"]):
                widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=6)


            if bloqueado:
                if isinstance(widget, tk.Text):
                    widget.config(state="disabled", bg=COLOR_ENTRADA_DESHABILITADA,
                                fg=COLOR_TEXTO_SECUNDARIO)
                elif isinstance(widget, tk.Entry):
                    widget.config(state="disabled", disabledbackground=COLOR_ENTRADA_DESHABILITADA,
                                disabledforeground=COLOR_TEXTO_SECUNDARIO)

            self.campos[campo] = widget

    def obtener_citas_para_validar(self):
        """Obtener citas donde entro_meet = 'SI' y validacion_cita_meet != 'SI'"""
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
                    SELECT celular, marca, fecha_meet, hora_meet, nombres, 
                           apellido_paterno, apellido_materno, carrera, posgrado, universidad
                    FROM datos_llamadas 
                    WHERE entro_meet = 'SI' 
                    AND (validacion_cita_meet IS NULL OR validacion_cita_meet != 'SI')
                    ORDER BY fecha_meet ASC, hora_meet ASC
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
            self.lista_validaciones.insert(tk.END, "No hay citas pendientes de validación")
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
            if conn.is_connected():
                cursor = conn.cursor()

                # Obtener datos de datos_llamadas - CONSULTA CORREGIDA
                cursor.execute("""
                    SELECT celular, marca, entro_meet, nombres, apellido_paterno, apellido_materno, 
                           carrera, posgrado, universidad, asistente_supervision_meet, clasificacion_meet,
                           se_anoto_agendas_meet, se_envio_brochure, grabacion_meet, 
                           observaciones_grabacion_meet, validacion_cita_meet
                    FROM datos_llamadas 
                    WHERE celular = %s AND marca = %s AND entro_meet = 'SI'
                """, (celular, marca))
            
                datos = cursor.fetchone()
            
                if not datos:
                    messagebox.showerror("Error", "No se encontraron datos para esta validación.")
                    return

                # Cargar campos fijos
                campos_fijos_valores = {
                    "ENTRÓ AL MEET?": datos[2],
                    "CELULAR": datos[0],
                    "MARCA": datos[1],
                    "NOMBRES": datos[3],
                    "APELLIDO PATERNO": datos[4],
                    "APELLIDO MATERNO": datos[5],
                    "CARRERA": datos[6],
                    "POSGRADO": datos[7],
                    "UNIVERSIDAD": datos[8]
                }

                for campo_key, valor in campos_fijos_valores.items():
                    if campo_key in self.campos:
                        widget = self.campos[campo_key]
                        widget.config(state="normal")
                        widget.delete(0, tk.END)
                        if valor:
                            widget.insert(0, str(valor))
                        widget.config(state="disabled")

                # Generar resumen desde cita_meet
                self.generar_resumen_desde_cita_meet(celular, marca)
                
                # Generar resúmenes anteriores
                self.generar_resumenes_anteriores(celular)

                # Cargar campos editables
                campos_editables_valores = {
                    "ASISTENTE DE SUPERVISIÓN DE CITA MEET": datos[9],
                    "CLASIFICACIÓN (MEET)": datos[10],
                    "SE ANOTÓ EN LAS AGENDAS (?) (MEET)": datos[11],
                    "SE ENVIÓ BROCHURE?": datos[12],
                    "GRABACIÓN (MEET)": datos[13],
                    "OBSERVACIONES DE LA GRABACIÓN (MEET)": datos[14],
                    "VALIDACIÓN DE CITA MEET?": datos[15]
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

    def generar_resumen_desde_cita_meet(self, celular, marca):
        """Generar resumen desde cita_meet"""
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
                    SELECT tipo_meet, docente_meet, tema, bachiller, es_individual,
                        avance, data, servicio, precio, software, cuando_inicia,
                        percepcion_docente, objeciones_cliente, cuando_llamar,
                        cuando_programar_cita, observaciones_meet,
                        estado_arte, antecedentes, tipo_formato, nivel_turniting,
                        enfoque_investigacion, nombre_data, limitaciones_cliente,
                        calidad_estudio
                    FROM cita_meet 
                    WHERE celular = %s AND marca = %s
                """, (celular, marca))

                r = cursor.fetchone()
                resumen = ""
                if r:
                    resumen += (
                        f"☑ TIPO DE MEET: {r[0] or '—'}\n"
                        f"☑ DOCENTE MEET: {r[1] or '—'}\n"
                        f"☑ TEMA: {r[2] or '—'}\n"
                        f"☑ BACHILLER: {r[3] or '—'}\n"
                        f"☑ ¿ES INDIVIDUAL?: {r[4] or '—'}\n"
                        f"☑ AVANCE: {r[5] or '—'}\n"
                        f"☑ DATA: {r[6] or '—'}\n"
                        f"☑ SERVICIO: {r[7] or '—'}\n"
                        f"☑ PRECIO: S/ {r[8] or '—'}\n"
                        f"☑ SOFTWARE: {r[9] or '—'}\n"
                        f"☑ ¿CUÁNDO CREES QUE INICIA?: {r[10] or '—'}\n"
                        f"☑ PERCEPCIÓN DEL DOCENTE: {r[11] or '—'}\n"
                        f"☑ OBJECIONES DEL CLIENTE TEMA: {r[12] or '—'}\n"
                        f"☑ ¿CUÁNDO LLAMAR?: {r[13] or '—'}\n"
                        f"☑ CUÁNDO PROGRAMAR CITA CON ESPECIALISTA: {r[14] or '—'}\n"
                        f"☑ OBSERVACIONES DEL MEET: {r[15] or '—'}\n"
                        f"☑ ESTADO DEL ARTE: {r[16] or '—'}\n"
                        f"☑ ANTECEDENTES: {r[17] or '—'}\n"
                        f"☑ TIPO DE FORMATO: {r[18] or '—'}\n"
                        f"☑ NIVEL DE TURNITING: {r[19] or '—'}\n"
                        f"☑ ENFOQUE DE LA INVESTIGACION: {r[20] or '—'}\n"
                        f"☑ NOMBRE DE LA DATA: {r[21] or '—'}\n"
                        f"☑ LIMITACIONES DEL CLIENTE: {r[22] or '—'}\n"
                        f"☑ CALIDAD DE ESTUDIO: {r[23] or '—'}\n"
                    )
                else:
                    resumen = "NUEVO"

                widget_resumen = self.campos["RESUMEN"]
                widget_resumen.config(state="normal")
                widget_resumen.delete("1.0", tk.END)
                widget_resumen.insert("1.0", resumen)
                widget_resumen.config(state="disabled")

        except Error as e:
            print(f"❌ ERROR: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def generar_resumenes_anteriores(self, celular):
        """Buscar meets anteriores de otras marcas"""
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
                    SELECT dl.marca, dl.fecha_meet, dl.hora_meet,
                        cm.tipo_meet, cm.docente_meet, cm.tema, cm.bachiller,
                        cm.data, cm.nombre_data, cm.servicio, cm.precio, cm.software,
                        cm.cuando_inicia, cm.percepcion_docente, cm.objeciones_cliente,
                        cm.cuando_llamar, cm.cuando_programar_cita, cm.observaciones_meet,
                        cm.estado_arte, cm.antecedentes, cm.tipo_formato, cm.nivel_turniting,
                        cm.enfoque_investigacion, cm.limitaciones_cliente, cm.calidad_estudio,
                        cm.es_individual
                    FROM datos_llamadas dl
                    LEFT JOIN cita_meet cm ON dl.celular = cm.celular AND dl.marca = cm.marca
                    WHERE dl.celular = %s AND dl.entro_meet = 'SI'
                    AND dl.fecha_meet IS NOT NULL AND dl.fecha_meet != ''
                    ORDER BY dl.fecha_meet DESC, dl.hora_meet DESC
                """, (celular,))

                meets = cursor.fetchall()

                resumenes_texto = ""
                contador = 0
                for r in meets:
                    if not r or not r[0]:
                        continue
                    contador += 1
                    resumenes_texto += (
                        f"☑ MARCA: {r[0]}\n"
                        f"☑ FECHA DE MEET: {r[1] or '—'}\n"
                        f"☑ HORA DE MEET: {r[2] or '—'}\n"
                        f"☑ TIPO DE MEET: {r[3] or '—'}\n"
                        f"☑ DOCENTE MEET: {r[4] or '—'}\n"
                        f"☑ TEMA: {r[5] or '—'}\n"
                        f"☑ BACHILLER: {r[6] or '—'}\n"
                        f"☑ DATA: {r[7] or '—'}\n"
                        f"☑ NOMBRE DE LA DATA: {r[8] or '—'}\n"
                        f"☑ SERVICIO: {r[9] or '—'}\n"
                        f"☑ PRECIO: S/ {r[10] or '—'}\n"
                        f"☑ SOFTWARE: {r[11] or '—'}\n"
                        f"☑ ¿CUÁNDO CREES QUE INICIA?: {r[12] or '—'}\n"
                        f"☑ PERCEPCIÓN DEL DOCENTE: {r[13] or '—'}\n"
                        f"☑ OBJECIONES DEL CLIENTE TEMA: {r[14] or '—'}\n"
                        f"☑ ¿CUÁNDO LLAMAR?: {r[15] or '—'}\n"
                        f"☑ CUÁNDO PROGRAMAR CITA CON ESPECIALISTA: {r[16] or '—'}\n"
                        f"☑ OBSERVACIONES DEL MEET: {r[17] or '—'}\n"
                        f"☑ ESTADO DEL ARTE: {r[18] or '—'}\n"
                        f"☑ ANTECEDENTES: {r[19] or '—'}\n"
                        f"☑ TIPO DE FORMATO: {r[20] or '—'}\n"
                        f"☑ NIVEL DE TURNITING: {r[21] or '—'}\n"
                        f"☑ ENFOQUE DE LA INVESTIGACION: {r[22] or '—'}\n"
                        f"☑ LIMITACIONES DEL CLIENTE: {r[23] or '—'}\n"
                        f"☑ CALIDAD DE ESTUDIO: {r[24] or '—'}\n"
                        f"☑ ¿ES INDIVIDUAL?: {r[25] or '—'}\n"
                        f"{'─' * 40}\n"
                    )

                if contador == 0:
                    resumenes_texto = "NUEVO"

                widget_anteriores = self.campos["RESÚMENES ANTERIORES (MEET)"]
                widget_anteriores.config(state="normal")
                widget_anteriores.delete("1.0", tk.END)
                widget_anteriores.insert("1.0", resumenes_texto)
                widget_anteriores.config(state="disabled")

        except Error as e:
            print(f"Error generando resúmenes anteriores: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()


    def limpiar_campos_formulario(self):
        for campo_key, widget in self.campos.items():
            try:
                if campo_key in ["ENTRÓ AL MEET?", "CELULAR", "MARCA", "NOMBRES", "APELLIDO PATERNO", 
                               "APELLIDO MATERNO", "CARRERA", "POSGRADO", "UNIVERSIDAD",
                               "RESUMEN", "RESÚMENES ANTERIORES (MEET)"]:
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
        
        VentanaCorreccionErrores(self.ventana, self.current_celular, self.current_marca, self.actualizar_datos_tras_correccion)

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
            if conn.is_connected():
                cursor = conn.cursor()

                datos_actualizados = {
                    'asistente_supervision_meet': self.campos["ASISTENTE DE SUPERVISIÓN DE CITA MEET"].get().strip(),
                    'clasificacion_meet': self.campos["CLASIFICACIÓN (MEET)"].get().strip(),
                    'se_anoto_agendas_meet': self.campos["SE ANOTÓ EN LAS AGENDAS (?) (MEET)"].get(),
                    'se_envio_brochure': self.campos["SE ENVIÓ BROCHURE?"].get(),
                    'grabacion_meet': self.campos["GRABACIÓN (MEET)"].get().strip(),
                    'observaciones_grabacion_meet': self.campos["OBSERVACIONES DE LA GRABACIÓN (MEET)"].get("1.0", tk.END).strip(),
                    'validacion_cita_meet': self.campos["VALIDACIÓN DE CITA MEET?"].get()
                }

                cursor.execute("""
                    UPDATE datos_llamadas SET 
                        asistente_supervision_meet = %s, clasificacion_meet = %s, se_anoto_agendas_meet = %s,
                        se_envio_brochure = %s, grabacion_meet = %s, observaciones_grabacion_meet = %s,
                        validacion_cita_meet = %s
                    WHERE celular = %s AND marca = %s
                """, (
                    datos_actualizados['asistente_supervision_meet'],
                    datos_actualizados['clasificacion_meet'],
                    datos_actualizados['se_anoto_agendas_meet'],
                    datos_actualizados['se_envio_brochure'],
                    datos_actualizados['grabacion_meet'],
                    datos_actualizados['observaciones_grabacion_meet'],
                    datos_actualizados['validacion_cita_meet'],
                    self.current_celular,
                    self.current_marca
                ))

                conn.commit()

                if datos_actualizados['validacion_cita_meet'] == "SI":
                    messagebox.showinfo("✅ Validación Completada", 
                                      "Validación guardada exitosamente.")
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


class VentanaCorreccionErrores:
    def __init__(self, parent, celular, marca, callback_actualizacion):
        self.celular = celular
        self.marca = marca
        self.callback_actualizacion = callback_actualizacion
        self.campos = {}
        
        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Corrección de Errores - Cita Meet")
        self.ventana.geometry("900x700")
        self.ventana.configure(bg=COLOR_FONDO)
        self.ventana.transient(parent)
        self.ventana.grab_set()
        
        self.crear_interfaz_correccion()
        self.cargar_datos_para_correccion()

    def seleccionar_asistente_con_combo(self):
        ventana_combo = tk.Toplevel(self.ventana)
        ventana_combo.title("Seleccionar Asistente")
        ventana_combo.configure(bg=COLOR_FONDO)
        ventana_combo.geometry("400x200")
        ventana_combo.transient(self.ventana)
        ventana_combo.grab_set()

        tk.Label(ventana_combo, text="👤 Selecciona el asistente que realiza esta validación:",
                bg=COLOR_FONDO, fg=COLOR_TEXTO, font=FUENTE).pack(pady=15)

        frame_combo = tk.Frame(ventana_combo, bg=COLOR_FONDO)
        frame_combo.pack()

        combo_widget = crear_campo_adaptativo(frame_combo, "ASESOR", "combo")
        combo_widget.pack(pady=10)

        def confirmar():
            self.asistente_validacion = combo_widget.get()
            if not self.asistente_validacion:
                messagebox.showwarning("⚠️ Advertencia", "Debes seleccionar un asistente.")
                return
            ventana_combo.destroy()

        btn_confirmar = tk.Button(ventana_combo, text="Aceptar", command=confirmar,
                                bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON)
        btn_confirmar.pack(pady=10)

        self.ventana.wait_window(ventana_combo)

    def crear_interfaz_correccion(self):
        titulo_frame = tk.Frame(self.ventana, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        
        tk.Label(titulo_frame, text="🔧 CORRECCIÓN DE ERRORES", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text=f"Editando datos del meet - {self.celular}", font=FUENTE_SUBTITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        canvas = tk.Canvas(self.ventana, bg=COLOR_FONDO, highlightthickness=0)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(self.ventana, orient="vertical", command=canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        canvas.configure(yscrollcommand=scrollbar.set)

        form_frame = tk.Frame(canvas, bg=COLOR_FONDO)
        canvas.create_window((0, 0), window=form_frame, anchor="nw")
        form_frame.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        # NUEVO: Lista de campos dinámicos con tipo
        campos_info = [
            ("DOCENTE MEET", "combo", False),
            ("TEMA", "text", False),
            ("BACHILLER", "combo", False),
            ("¿ES INDIVIDUAL?", "combo", False),
            ("AVANCE", "text", False),
            ("DATA", "combo", False),
            ("NOMBRE DE LA DATA", "text", False),
            ("SERVICIO", "combo", False),
            ("PRECIO", "entero", False),
            ("SOFTWARE", "text", False),
            ("¿CUÁNDO CREES QUE INICIA?", "fecha", False),
            ("PERCEPCIÓN DEL DOCENTE", "combo", False),
            ("OBJECIONES DEL CLIENTE TEMA", "area", False),
            ("¿CUÁNDO LLAMAR?", "fecha", False),
            ("CUÁNDO PROGRAMAR CITA CON ESPECIALISTA", "fecha", False),
            ("OBSERVACIONES DEL MEET", "area", False),
            ("ESTADO DEL ARTE", "text", False),
            ("ANTECEDENTES", "text", False),
            ("TIPO DE FORMATO", "combo", False),
            ("NIVEL DE TURNITING", "entry", False),
            ("ENFOQUE DE LA INVESTIGACION", "combo", False),
            ("LIMITACIONES DEL CLIENTE", "area", False),
            ("CALIDAD DE ESTUDIO", "text", False)
        ]
        for i, (campo, tipo, bloqueado) in enumerate(campos_info):
            lbl = tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO, 
                        fg=COLOR_TEXTO, anchor="w")
            lbl.grid(row=i, column=0, sticky="w", padx=15, pady=8)

            widget = None

            if tipo == "combo":
                widget = crear_campo_adaptativo(form_frame, campo, "combo")
                widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)

            elif tipo == "fecha":
                widget = crear_campo_adaptativo(form_frame, campo, "fecha")
                widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)

            elif tipo == "entero":
                widget = crear_campo_adaptativo(form_frame, campo, "entero")
                widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)

            elif tipo == "area":
                if campo in ["RESUMEN", "RESÚMENES ANTERIORES (MEET)"]:
                    area_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
                    area_frame.grid(row=i, column=1, sticky="nsew", padx=(20, 10), pady=8)

                    text_widget = tk.Text(area_frame, font=FUENTE, height=10, wrap=tk.WORD,
                                        bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                        insertbackground=COLOR_TEXTO)
                    scrollbar = tk.Scrollbar(area_frame, command=text_widget.yview)
                    text_widget.configure(yscrollcommand=scrollbar.set)

                    text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

                    widget = text_widget  # NO usar .grid aquí, ya fue empacado en el área
                else:
                    widget = tk.Text(form_frame, font=FUENTE, height=4, wrap=tk.WORD,
                                    bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                    insertbackground=COLOR_TEXTO)
                    widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)

            else:  # entry y text
                widget = tk.Entry(form_frame, font=FUENTE, width=60,
                                bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                insertbackground=COLOR_TEXTO)
                widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)
            self.campos[campo] = widget
        # Botones
        btn_frame = tk.Frame(form_frame, bg=COLOR_FONDO)
        btn_frame.grid(row=len(campos_info), column=0, columnspan=2, pady=20)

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
            if conn.is_connected():
                cursor = conn.cursor()

                cursor.execute("""
                    SELECT docente_meet, tema, bachiller, es_individual,
                        avance, data, nombre_data, servicio, precio, software, cuando_inicia,
                        percepcion_docente, objeciones_cliente, cuando_llamar,
                        cuando_programar_cita, observaciones_meet,
                        estado_arte, antecedentes, tipo_formato, nivel_turniting,
                        enfoque_investigacion, limitaciones_cliente, calidad_estudio
                    FROM cita_meet WHERE celular = %s AND marca = %s
                """, (self.celular, self.marca))
               
                datos = cursor.fetchone()
                
                if datos:
                    campos_labels = [
                        "DOCENTE MEET", "TEMA", "BACHILLER", "¿ES INDIVIDUAL?",
                        "AVANCE", "DATA", "NOMBRE DE LA DATA", "SERVICIO", "PRECIO", "SOFTWARE", "¿CUÁNDO CREES QUE INICIA?",
                        "PERCEPCIÓN DEL DOCENTE", "OBJECIONES DEL CLIENTE TEMA", "¿CUÁNDO LLAMAR?",
                        "CUÁNDO PROGRAMAR CITA CON ESPECIALISTA", "OBSERVACIONES DEL MEET",
                        "ESTADO DEL ARTE", "ANTECEDENTES", "TIPO DE FORMATO", "NIVEL DE TURNITING",
                        "ENFOQUE DE LA INVESTIGACION", "LIMITACIONES DEL CLIENTE", "CALIDAD DE ESTUDIO"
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
                                widget.set(str(valor) if valor else "")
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
            self.asistente_validacion = ""
            self.seleccionar_asistente_con_combo()
            asistente = self.asistente_validacion
            if not asistente:
                return

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor()

                campos_map = {
                    "DOCENTE MEET": "docente_meet", 
                    "TEMA": "tema",
                    "BACHILLER": "bachiller",
                    "¿ES INDIVIDUAL?": "es_individual",
                    "AVANCE": "avance",
                    "DATA": "data",
                    "NOMBRE DE LA DATA": "nombre_data",
                    "SERVICIO": "servicio",
                    "PRECIO": "precio",
                    "SOFTWARE": "software",
                    "¿CUÁNDO CREES QUE INICIA?": "cuando_inicia",
                    "PERCEPCIÓN DEL DOCENTE": "percepcion_docente",
                    "OBJECIONES DEL CLIENTE TEMA": "objeciones_cliente",
                    "¿CUÁNDO LLAMAR?": "cuando_llamar",
                    "CUÁNDO PROGRAMAR CITA CON ESPECIALISTA": "cuando_programar_cita",
                    "OBSERVACIONES DEL MEET": "observaciones_meet",
                    "ESTADO DEL ARTE": "estado_arte",
                    "ANTECEDENTES": "antecedentes",
                    "TIPO DE FORMATO": "tipo_formato",
                    "NIVEL DE TURNITING": "nivel_turniting",
                    "ENFOQUE DE LA INVESTIGACION": "enfoque_investigacion",
                    "LIMITACIONES DEL CLIENTE": "limitaciones_cliente",
                    "CALIDAD DE ESTUDIO": "calidad_estudio"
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

                cursor.execute("SELECT COUNT(*) FROM cita_meet WHERE celular = %s AND marca = %s", 
                              (self.celular, self.marca))
                existe = cursor.fetchone()[0] > 0

                if existe:
                    set_clause = ", ".join([f"{field} = %s" for field in datos_nuevos.keys()])
                    values = list(datos_nuevos.values()) + [self.celular, self.marca]
                    
                    cursor.execute(f"""
                        UPDATE cita_meet SET {set_clause}
                        WHERE celular = %s AND marca = %s
                    """, values)
                else:
                    campos_insert = ["celular", "marca"] + list(datos_nuevos.keys())
                    valores_insert = [self.celular, self.marca] + list(datos_nuevos.values())
                    placeholders = ", ".join(["%s" for _ in campos_insert])
                    
                    cursor.execute(f"""
                        INSERT INTO cita_meet ({", ".join(campos_insert)})
                        VALUES ({placeholders})
                    """, valores_insert)

                cursor.execute("""
                    UPDATE datos_llamadas SET asistente_supervision_meet = %s
                    WHERE celular = %s AND marca = %s
                """, (asistente, self.celular, self.marca))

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
