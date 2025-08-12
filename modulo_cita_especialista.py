from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll

def abrir_modulo_cita_especialista(ventana_principal):
    ModuloCitaEspecialista(ventana_principal)

class ModuloCitaEspecialista:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
        
       
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Cita con Especialista")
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
        self.lista_citas_especialista = None
        
        self.crear_interfaz()
        self.cargar_citas_especialista()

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
        
        tk.Label(titulo_frame, text="👨‍🏫 MÓDULO CITA CON ESPECIALISTA", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Gestión de Citas Programadas con Especialistas", font=FUENTE_SUBTITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        # Frame principal
        frame_principal = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_principal.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        frame_principal.grid_rowconfigure(0, weight=1)
        frame_principal.grid_columnconfigure(0, weight=0, minsize=400)
        frame_principal.grid_columnconfigure(1, weight=1)

        # Panel izquierdo - Lista de citas con especialista
        frame_izq = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=10, ipadx=10)

        tk.Label(frame_izq, text="📅 CITAS PROGRAMADAS CON ESPECIALISTA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=15)

        lista_frame, self.lista_citas_especialista = crear_listbox_con_scroll(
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
        
        self.lista_citas_especialista.bind("<<ListboxSelect>>", self.on_select_cita_especialista)

        # Panel derecho - Formulario de cita con especialista
        frame_der = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_der.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=10)

        frame_der.grid_rowconfigure(1, weight=1)
        frame_der.grid_columnconfigure(0, weight=1)

        tk.Label(frame_der, text="📝 INFORMACIÓN DE LA CITA CON ESPECIALISTA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, pady=20)

        self.crear_formulario_cita_especialista(frame_der)

        # Frame inferior para botones
        frame_inferior = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_inferior.pack(fill=tk.X, pady=20)

        frame_botones = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        frame_botones.pack(pady=10)
        
        btn_guardar = tk.Button(frame_botones, text="💾 GUARDAR CITA ESPECIALISTA", command=self.guardar_cita_especialista,
                               bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON, 
                               width=30, height=2, relief=tk.RAISED, bd=3,
                               activebackground=COLOR_BOTON_GUARDAR_HOVER)
        btn_guardar.pack(side=tk.LEFT, padx=15)

        btn_refrescar = tk.Button(frame_botones, text="🔄 REFRESCAR LISTA", command=self.refrescar_lista,
                                 bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON,
                                 width=20, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_REFRESCAR_HOVER)
        btn_refrescar.pack(side=tk.LEFT, padx=15)
        
        # Efectos hover
        for btn, color, hover_color in [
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

    def crear_formulario_cita_especialista(self, parent):
        form_frame = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        form_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)
        form_frame.grid_columnconfigure(1, weight=1)
        
        # SECCIÓN 1: CAMPOS FIJOS (NO EDITABLES)
        tk.Label(form_frame, text="📋 INFORMACIÓN BÁSICA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, columnspan=2, pady=(0, 10))
        
        campos_no_editables = [
            "FECHA DE LA CITA CON ESPECIALISTA",
            "HORA DE LA CITA CON ESPECIALISTA",
            "MARCA"
        ]

        campos_editables = [
            "NOMBRES",
            "APELLIDO PATERNO",
            "APELLIDO MATERNO",
            "CARRERA",
            "MAESTRÍA / DOCTORADO",
            "UNIVERSIDAD"
        ]

        row = 1
        for campo in campos_no_editables:
            tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                    fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="w", padx=(10, 20), pady=6)

            widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_DESHABILITADA, fg=COLOR_TEXTO_SECUNDARIO, state="disabled")
            widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            self.campos[campo] = widget
            row += 1

        for campo in campos_editables:
            tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                    fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="w", padx=(10, 20), pady=6)

            widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO)
            widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            self.campos[campo] = widget
            row += 1


        
        # RESUMEN
        tk.Label(form_frame, text="RESUMEN", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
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

        self.campos["RESUMEN"] = resumen_widget
        row += 1

        # -------------------------------
        # RESÚMENES ANTERIORES (MEET)
        tk.Label(form_frame, text="RESÚMENES ANTERIORES (MEET)", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw", padx=(10, 20), pady=6)

        resumenes_anteriores_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
        resumenes_anteriores_frame.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        resumenes_anteriores_frame.grid_columnconfigure(0, weight=1)

        resumenes_anteriores_canvas = tk.Canvas(resumenes_anteriores_frame, height=120, bg=COLOR_ENTRADA_DESHABILITADA,
                                            highlightthickness=1, highlightbackground=COLOR_TEXTO_SECUNDARIO)
        resumenes_anteriores_canvas.grid(row=0, column=0, sticky="ew")

        resumenes_anteriores_scrollbar = tk.Scrollbar(resumenes_anteriores_frame, orient="vertical",
                                                    command=resumenes_anteriores_canvas.yview,
                                                    bg=COLOR_FONDO_SECUNDARIO,
                                                    troughcolor=COLOR_ENTRADA_DESHABILITADA,
                                                    activebackground=COLOR_BOTON_HOVER, width=16)
        resumenes_anteriores_scrollbar.grid(row=0, column=1, sticky="ns")

        resumenes_anteriores_canvas.configure(yscrollcommand=resumenes_anteriores_scrollbar.set)

        resumenes_anteriores_widget = tk.Text(resumenes_anteriores_canvas, font=FUENTE,
                                            bg=COLOR_ENTRADA_DESHABILITADA, fg=COLOR_TEXTO_SECUNDARIO,
                                            state="disabled", wrap=tk.WORD,
                                            highlightthickness=0, borderwidth=0)
        canvas_window_anteriores = resumenes_anteriores_canvas.create_window((0, 0), window=resumenes_anteriores_widget, anchor="nw")
        self.campos["RESÚMENES ANTERIORES (MEET)"] = resumenes_anteriores_widget
        row += 1


        # RESUMEN ESPECIALISTA ANTERIORES con scroll
        tk.Label(form_frame, text="RESUMEN DE CITAS ESPECIALISTAS ANTERIORES", font=FUENTE, 
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=row, column=0, sticky="nw", padx=(10, 20), pady=6)

        especialista_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
        especialista_frame.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        especialista_frame.grid_columnconfigure(0, weight=1)

        especialista_canvas = tk.Canvas(especialista_frame, height=120, bg=COLOR_ENTRADA_DESHABILITADA,
                                    highlightthickness=1, highlightbackground=COLOR_TEXTO_SECUNDARIO)
        especialista_canvas.grid(row=0, column=0, sticky="ew")

        especialista_scrollbar = tk.Scrollbar(especialista_frame, orient="vertical",
                                            command=especialista_canvas.yview,
                                            bg=COLOR_FONDO_SECUNDARIO,
                                            troughcolor=COLOR_ENTRADA_DESHABILITADA,
                                            activebackground=COLOR_BOTON_HOVER, width=16)
        especialista_scrollbar.grid(row=0, column=1, sticky="ns")

        especialista_canvas.configure(yscrollcommand=especialista_scrollbar.set)

        resumen_especialista_widget = tk.Text(especialista_canvas, font=FUENTE,
                                            bg=COLOR_ENTRADA_DESHABILITADA, fg=COLOR_TEXTO_SECUNDARIO,
                                            state="disabled", wrap=tk.WORD, height=10)

        especialista_canvas.create_window((0, 0), window=resumen_especialista_widget, anchor="nw")

        def configure_especialista_scroll(event=None):
            especialista_canvas.configure(scrollregion=especialista_canvas.bbox("all"))
            ancho = especialista_canvas.winfo_width()
            especialista_canvas.itemconfig(1, width=ancho)  # Ajusta el ID del canvas_window si cambia

        resumen_especialista_widget.bind('<Configure>', configure_especialista_scroll)
        especialista_canvas.bind('<Configure>', configure_especialista_scroll)

        def _on_especialista_mousewheel(event):
            try:
                if especialista_canvas.winfo_exists():
                    especialista_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except (tk.TclError, AttributeError):
                pass

        def bind_especialista_scroll(event):
            especialista_canvas.bind_all("<MouseWheel>", _on_especialista_mousewheel)

        def unbind_especialista_scroll(event):
            especialista_canvas.unbind_all("<MouseWheel>")

        especialista_frame.bind("<Enter>", bind_especialista_scroll)
        especialista_frame.bind("<Leave>", unbind_especialista_scroll)

        self.campos["RESUMEN ESPECIALISTA ANTERIORES"] = resumen_especialista_widget

        row += 1



        def configure_anteriores_scroll(event=None):
            resumenes_anteriores_canvas.configure(scrollregion=resumenes_anteriores_canvas.bbox("all"))
            ancho = resumenes_anteriores_canvas.winfo_width()
            resumenes_anteriores_canvas.itemconfig(canvas_window_anteriores, width=ancho)

        resumenes_anteriores_widget.bind('<Configure>', configure_anteriores_scroll)
        resumenes_anteriores_canvas.bind('<Configure>', configure_anteriores_scroll)

        def _on_anteriores_mousewheel(event):
            try:
                if resumenes_anteriores_canvas.winfo_exists():
                    resumenes_anteriores_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except (tk.TclError, AttributeError):
                pass

        def bind_anteriores_scroll(event):
            resumenes_anteriores_canvas.bind_all("<MouseWheel>", _on_anteriores_mousewheel)

        def unbind_anteriores_scroll(event):
            resumenes_anteriores_canvas.unbind_all("<MouseWheel>")

        resumenes_anteriores_frame.bind("<Enter>", bind_anteriores_scroll)
        resumenes_anteriores_frame.bind("<Leave>", unbind_anteriores_scroll)

      
        # -------------------------------
        # ARCHIVOS SUBIDOS
        tk.Label(form_frame, text="ARCHIVOS SUBIDOS", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw", padx=(10, 20), pady=6)

        archivos_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
        archivos_frame.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        archivos_frame.grid_columnconfigure(0, weight=1)

        self.archivos_canvas = tk.Canvas(archivos_frame, height=100, bg=COLOR_ENTRADA_DESHABILITADA, highlightthickness=1, highlightbackground=COLOR_TEXTO_SECUNDARIO)
        self.archivos_canvas.grid(row=0, column=0, sticky="ew")

        self.archivos_scrollbar = tk.Scrollbar(archivos_frame, orient="vertical", command=self.archivos_canvas.yview,
                                            bg=COLOR_FONDO_SECUNDARIO, troughcolor=COLOR_ENTRADA_DESHABILITADA,
                                            activebackground=COLOR_BOTON_HOVER, width=16)
        self.archivos_scrollbar.grid(row=0, column=1, sticky="ns")

        self.archivos_canvas.configure(yscrollcommand=self.archivos_scrollbar.set)

        self.campos["ARCHIVOS SUBIDOS"] = tk.Text(self.archivos_canvas, font=FUENTE,
                                                bg=COLOR_ENTRADA_DESHABILITADA, fg=COLOR_TEXTO_SECUNDARIO,
                                                state="disabled", wrap=tk.WORD,
                                                highlightthickness=0, borderwidth=0)
        self.campos["ARCHIVOS SUBIDOS"].bind(
            "<Double-Button-1>", 
            lambda e, w=self.campos["ARCHIVOS SUBIDOS"]: self.abrir_archivo(w, e)
        )

        self.archivos_window = self.archivos_canvas.create_window((0, 0), window=self.campos["ARCHIVOS SUBIDOS"], anchor="nw")

        def configure_archivos_scroll(event=None):
            self.archivos_canvas.configure(scrollregion=self.archivos_canvas.bbox("all"))
            ancho = self.archivos_canvas.winfo_width()
            self.archivos_canvas.itemconfig(self.archivos_window, width=ancho)

        self.campos["ARCHIVOS SUBIDOS"].bind('<Configure>', configure_archivos_scroll)
        self.archivos_canvas.bind('<Configure>', configure_archivos_scroll)

        def _on_archivos_mousewheel(event):
            try:
                if self.archivos_canvas.winfo_exists():
                    self.archivos_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except (tk.TclError, AttributeError):
                pass

        def bind_archivos_scroll(event):
            self.archivos_canvas.bind_all("<MouseWheel>", _on_archivos_mousewheel)

        def unbind_archivos_scroll(event):
            self.archivos_canvas.unbind_all("<MouseWheel>")

        archivos_frame.bind("<Enter>", bind_archivos_scroll)
        archivos_frame.bind("<Leave>", unbind_archivos_scroll)

        # Botón agregar archivo
        btn_agregar_archivo = tk.Button(archivos_frame, text="📎 Agregar archivo",
                                        font=FUENTE, bg=COLOR_BOTON, fg="white",
                                        command=lambda w=self.campos["ARCHIVOS SUBIDOS"]: self.subir_archivo(w))
        btn_agregar_archivo.grid(row=0, column=2, padx=(10,0), pady=6)

        row += 1

        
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
        
        self.campos["RESUMEN"] = resumen_widget
        row += 1

        # SECCIÓN 2: CAMPOS EDITABLES (CITA CON ESPECIALISTA)
        tk.Label(form_frame, text="✏️ GESTIÓN DE CITA CON ESPECIALISTA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=row, column=0, columnspan=2, pady=(20, 10))
        row += 1
        
        campos_editables = [
            ("ENTRÓ A LA CITA CON ESPECIALISTA?", "combo_sino"),
            ("DOCENTE DE LA CITA CON ESPECIALISTA", "entry"),
            ("NOMBRE DEL ESPECIALISTA", "entry"),
            ("DOMINIO DEL TEMA", "entry"),
            ("CUÁNDO LLAMAR", "entry"),
            ("ENVÍO DE CONTRATO (C. ESPECIALISTA)", "combo_sino"),
            ("SERVICIO", "entry"),
            ("OBSERVACIÓN (C. ESPECIALISTA)", "text")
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
                widget = tk.Text(form_frame, font=FUENTE, height=4, bg=COLOR_ENTRADA_NORMAL, 
                               fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO, wrap=tk.WORD)
            else:  # entry
                widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, 
                                fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
            
            widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            self.campos[campo] = widget
            row += 1

    def obtener_citas_especialista_disponibles(self):
        """Obtener citas programadas con especialista que no han sido completadas"""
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
                    SELECT dl.celular, dl.marca, se.fecha_cita_especialista, se.hora_cita_especialista,
                           dl.nombres, dl.apellido_paterno, dl.apellido_materno, dl.carrera, 
                           dl.posgrado, dl.universidad,
                           COALESCE(ce.entro_cita_especialista, 'PENDIENTE') as entro_especialista
                    FROM datos_llamadas dl
                    INNER JOIN seguimiento_especialista se ON dl.celular = se.celular AND dl.marca = se.marca
                    LEFT JOIN cita_especialista ce ON dl.celular = ce.celular AND dl.marca = ce.marca
                    WHERE se.fecha_cita_especialista IS NOT NULL 
                    AND se.fecha_cita_especialista != ''
                    AND (ce.entro_cita_especialista IS NULL OR ce.entro_cita_especialista != 'SI')
                    ORDER BY se.fecha_cita_especialista ASC, se.hora_cita_especialista ASC
                """)
            
                return cursor.fetchall()
                
        except Error as e:
            messagebox.showerror("Error", f"Error al obtener citas con especialista: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_citas_especialista(self):
        self.lista_citas_especialista.delete(0, tk.END)
        citas = self.obtener_citas_especialista_disponibles()
        
        if not citas:
            self.lista_citas_especialista.insert(tk.END, "No hay citas programadas con especialista")
            return
            
        for cita in citas:
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = cita[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{fecha} {hora} - {celular} - {nombre_completo} - {marca}"
            self.lista_citas_especialista.insert(tk.END, display_text)

    def generar_resumen_especialista_anteriores(self, celular, marca):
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
                    SELECT se.fecha_cita_especialista, se.hora_cita_especialista,
                        ce.entro_cita_especialista, ce.docente_cita_especialista, 
                        ce.nombre_especialista, ce.dominio_tema, ce.cuando_llamar,
                        ce.envio_contrato_especialista, ce.servicio, ce.observacion_especialista,
                        se.marca
                    FROM seguimiento_especialista se
                    INNER JOIN cita_especialista ce ON se.celular = ce.celular AND se.marca = ce.marca
                    WHERE se.celular = %s AND se.marca != %s AND ce.entro_cita_especialista = 'SI'
                """, (celular, marca))

                resultados = cursor.fetchall()

                resumen_texto = ""

                for fila in resultados:
                    fecha_cita, hora_cita, entro, docente, nombre_esp, dominio, cuando_llamar, envio_contrato, servicio, observacion, marca_especialista = fila

                    resumen_texto += (
                        f"☑ FECHA: {fecha_cita or '—'}\n"
                        f"☑ HORA: {hora_cita or '—'}\n"
                        f"☑ ENTRÓ: {entro or '—'}\n"
                        f"☑ DOCENTE: {docente or '—'}\n"
                        f"☑ NOMBRE ESPECIALISTA: {nombre_esp or '—'}\n"
                        f"☑ DOMINIO TEMA: {dominio or '—'}\n"
                        f"☑ CUÁNDO LLAMAR: {cuando_llamar or '—'}\n"
                        f"☑ ENVÍO CONTRATO: {envio_contrato or '—'}\n"
                        f"☑ SERVICIO: {servicio or '—'}\n"
                        f"☑ OBSERVACIÓN: {observacion or '—'}\n"
                        f"☑ MARCA: {marca_especialista}\n"
                        f"{'─' * 40}\n"
                    )

                widget_resumen = self.campos.get("RESUMEN ESPECIALISTA ANTERIORES")
                if widget_resumen:
                    widget_resumen.config(state="normal")
                    widget_resumen.delete("1.0", tk.END)
                    widget_resumen.insert("1.0", resumen_texto if resumen_texto else "No hay citas especialistas anteriores confirmadas.")
                    widget_resumen.config(state="disabled")

        except Error as e:
            print(f"Error generando resumen especialista anteriores: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()


    def on_select_cita_especialista(self, event):
        if self.cargando_datos:
            return
            
        try:
            seleccion = self.lista_citas_especialista.curselection()
            if not seleccion:
                return
                
            indice_actual = seleccion[0]
            cita_actual = self.lista_citas_especialista.get(indice_actual)
            
            if self.ultimo_seleccionado == cita_actual:
                return
                
            self.ultimo_seleccionado = cita_actual
            self.cargar_datos_cita_especialista(cita_actual)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error en selección: {e}")

    def cargar_datos_cita_especialista(self, cita_seleccionada):
        if self.cargando_datos:
            return
        
        self.cargando_datos = True
        self.limpiar_campos_formulario()
        
        conn = None
        try:
            if "No hay citas" in cita_seleccionada:
                return
            
            partes = cita_seleccionada.split(" - ")
            celular = partes[1].strip() if len(partes) > 1 else ""
            marca = partes[-1].strip() if len(partes) > 0 else ""
                      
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

                # Obtener datos básicos de datos_llamadas y seguimiento_especialista
                cursor.execute("""
                    SELECT dl.celular, dl.marca, dl.nombres, dl.apellido_paterno, dl.apellido_materno, 
                           dl.carrera, dl.posgrado, dl.universidad,
                           se.fecha_cita_especialista, se.hora_cita_especialista
                    FROM datos_llamadas dl
                    INNER JOIN seguimiento_especialista se ON dl.celular = se.celular AND dl.marca = se.marca
                    WHERE dl.celular = %s AND dl.marca = %s
                """, (celular, marca))
            
                datos_basicos = cursor.fetchone()
            
                if not datos_basicos:
                    messagebox.showerror("Error", "No se encontraron datos para esta cita con especialista.")
                    return

                # Cargar campos fijos
                campos_fijos_valores = {
                    "FECHA DE LA CITA CON ESPECIALISTA": datos_basicos[8],
                    "HORA DE LA CITA CON ESPECIALISTA": datos_basicos[9],
                    "MARCA": datos_basicos[1],
                    "NOMBRES": datos_basicos[2],
                    "APELLIDO PATERNO": datos_basicos[3],
                    "APELLIDO MATERNO": datos_basicos[4],
                    "CARRERA": datos_basicos[5],
                    "MAESTRÍA / DOCTORADO": datos_basicos[6],
                    "UNIVERSIDAD": datos_basicos[7]
                }
                campos_no_editables = [
                    "FECHA DE LA CITA CON ESPECIALISTA",
                    "HORA DE LA CITA CON ESPECIALISTA",
                    "MARCA"
                ]

                for campo_key, valor in campos_fijos_valores.items():
                    if campo_key in self.campos:
                        widget = self.campos[campo_key]
                        widget.config(state="normal")
                        widget.delete(0, tk.END)
                        if valor:
                            widget.insert(0, str(valor))
                        # Si el campo es NO editable, lo bloqueamos, sino lo dejamos editable
                        if campo_key in campos_no_editables:
                            widget.config(state="disabled")
                        else:
                            widget.config(state="normal")  # este es editable

        

               

                # Generar resumen desde cita_meet
                self.generar_resumen_desde_cita_meet(celular, marca)
                self.generar_resumenes_anteriores(celular)
                self.generar_resumen_especialista_anteriores(celular, marca)


                
                # Cargar datos editables desde cita_especialista
                self.cargar_datos_editables_especialista(celular, marca)

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
            self.cargando_datos = False
        self.cargar_archivos_subidos(celular, marca)
        

    def generar_resumenes_anteriores(self, celular):
        """Buscar meets anteriores de otras marcas para el mismo celular"""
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

                widget_anteriores = self.campos.get("RESÚMENES ANTERIORES (MEET)")
                if widget_anteriores:
                    widget_anteriores.config(state="normal")
                    widget_anteriores.delete("1.0", tk.END)
                    widget_anteriores.insert("1.0", resumenes_texto)
                    widget_anteriores.config(state="disabled")

        except Error as e:
            print(f"Error generando resúmenes anteriores: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
    def generar_resumen_desde_cita_meet(self, celular, marca):
        """Genera el resumen principal para el celular y marca dados"""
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
                    WHERE dl.celular = %s AND dl.marca = %s AND dl.entro_meet = 'SI'
                    ORDER BY dl.fecha_meet DESC, dl.hora_meet DESC
                    LIMIT 1
                """, (celular, marca))

                r = cursor.fetchone()

                if not r:
                    texto_resumen = "No hay resumen disponible."
                else:
                    texto_resumen = (
                        f"☑ MARCA: {r[0] or '—'}\n"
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
                        f"☑ ¿ES INDIVIDUAL?: {r[25] or '—'}"
                    )

                widget_resumen = self.campos.get("RESUMEN")
                if widget_resumen:
                    widget_resumen.config(state="normal")
                    widget_resumen.delete("1.0", tk.END)
                    widget_resumen.insert("1.0", texto_resumen)
                    widget_resumen.config(state="disabled")

        except Error as e:
            print(f"Error generando resumen: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()



    def cargar_datos_editables_especialista(self, celular, marca):
        """Cargar datos editables desde cita_especialista"""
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
                
                # Obtener datos de cita_especialista
                cursor.execute("""
                    SELECT entro_cita_especialista, docente_cita_especialista, nombre_especialista,
                           dominio_tema, cuando_llamar, envio_contrato_especialista, servicio,
                           observacion_especialista
                    FROM cita_especialista 
                    WHERE celular = %s AND marca = %s
                """, (celular, marca))
                
                datos_especialista = cursor.fetchone()
                
                if datos_especialista:
                    campos_editables = [
                        "ENTRÓ A LA CITA CON ESPECIALISTA?", "DOCENTE DE LA CITA CON ESPECIALISTA",
                        "NOMBRE DEL ESPECIALISTA", "DOMINIO DEL TEMA", "CUÁNDO LLAMAR",
                        "ENVÍO DE CONTRATO (C. ESPECIALISTA)", "SERVICIO", "OBSERVACIÓN (C. ESPECIALISTA)"
                    ]
                    
                    for i, valor in enumerate(datos_especialista):
                        if i < len(campos_editables):
                            campo_key = campos_editables[i]
                            if campo_key in self.campos and valor:
                                widget = self.campos[campo_key]
                                
                                if isinstance(widget, ttk.Combobox):
                                    widget.set(str(valor))
                                elif isinstance(widget, tk.Text):
                                    widget.delete("1.0", tk.END)
                                    widget.insert("1.0", str(valor))
                                else:
                                    widget.delete(0, tk.END)
                                    widget.insert(0, str(valor))
                                    
        except Error as e:
            print(f"Error cargando datos editables especialista: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def limpiar_campos_formulario(self):
        for campo_key, widget in self.campos.items():
            try:
                if campo_key in ["FECHA DE LA CITA CON ESPECIALISTA", ..., "UNIVERSIDAD", "RESUMEN"]:
                    if isinstance(widget, tk.Text):
                        widget.config(state="normal")
                        widget.delete("1.0", tk.END)
                    else:
                        widget.delete(0, tk.END)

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

    def guardar_cita_especialista(self):
        """Guardar datos de cita con especialista"""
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

                # Obtener valores de los campos editables
                datos_especialista = {
                    'entro_cita_especialista': self.campos["ENTRÓ A LA CITA CON ESPECIALISTA?"].get(),
                    'docente_cita_especialista': self.campos["DOCENTE DE LA CITA CON ESPECIALISTA"].get().strip(),
                    'nombre_especialista': self.campos["NOMBRE DEL ESPECIALISTA"].get().strip(),
                    'dominio_tema': self.campos["DOMINIO DEL TEMA"].get().strip(),
                    'cuando_llamar': self.campos["CUÁNDO LLAMAR"].get().strip(),
                    'envio_contrato_especialista': self.campos["ENVÍO DE CONTRATO (C. ESPECIALISTA)"].get(),
                    'servicio': self.campos["SERVICIO"].get().strip(),
                    'observacion_especialista': self.campos["OBSERVACIÓN (C. ESPECIALISTA)"].get("1.0", tk.END).strip()
                }

                # Verificar si existe registro en cita_especialista
                cursor.execute("SELECT COUNT(*) FROM cita_especialista WHERE celular = %s AND marca = %s", 
                              (self.current_celular, self.current_marca))
                existe = cursor.fetchone()[0] > 0

                if existe:
                    # Actualizar registro existente
                    cursor.execute("""
                        UPDATE cita_especialista SET 
                            entro_cita_especialista = %s, docente_cita_especialista = %s, 
                            nombre_especialista = %s, dominio_tema = %s, cuando_llamar = %s,
                            envio_contrato_especialista = %s, servicio = %s, observacion_especialista = %s
                        WHERE celular = %s AND marca = %s
                    """, (
                        datos_especialista['entro_cita_especialista'],
                        datos_especialista['docente_cita_especialista'],
                        datos_especialista['nombre_especialista'],
                        datos_especialista['dominio_tema'],
                        datos_especialista['cuando_llamar'],
                        datos_especialista['envio_contrato_especialista'],
                        datos_especialista['servicio'],
                        datos_especialista['observacion_especialista'],
                        self.current_celular,
                        self.current_marca
                    ))
                else:
                    # Crear nuevo registro
                    cursor.execute("""
                        INSERT INTO cita_especialista 
                        (celular, marca, entro_cita_especialista, docente_cita_especialista,
                         nombre_especialista, dominio_tema, cuando_llamar, envio_contrato_especialista,
                         servicio, observacion_especialista)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        self.current_celular,
                        self.current_marca,
                        datos_especialista['entro_cita_especialista'],
                        datos_especialista['docente_cita_especialista'],
                        datos_especialista['nombre_especialista'],
                        datos_especialista['dominio_tema'],
                        datos_especialista['cuando_llamar'],
                        datos_especialista['envio_contrato_especialista'],
                        datos_especialista['servicio'],
                        datos_especialista['observacion_especialista']
                    ))

                conn.commit()

                if datos_especialista['entro_cita_especialista'] == "SI":
                    messagebox.showinfo("✅ Cita Completada", 
                                      "Cita con especialista guardada exitosamente. La cita se ha completado y removido de la lista.")
                    self.refrescar_lista()
                else:
                    messagebox.showinfo("✅ Guardado", "Información de cita con especialista guardada exitosamente.")

        except Error as e:
            messagebox.showerror("❌ Error", f"Error al guardar cita con especialista: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def subir_archivo(self, widget_destino):
        import os
        import shutil
        from tkinter import filedialog, messagebox

        try:
            archivo_local = filedialog.askopenfilename()
            if not archivo_local:
                return

            carpeta_destino = r"\\192.168.1.150\archivos_subidos"

            if not os.path.exists(carpeta_destino):
                os.makedirs(carpeta_destino)

            nombre_archivo = os.path.basename(archivo_local)
            ruta_final = os.path.join(carpeta_destino, nombre_archivo)

            shutil.copy(archivo_local, ruta_final)

            widget_destino.config(state="normal")
            texto_actual = widget_destino.get("1.0", "end-1c").strip()
            nueva_ruta = ruta_final.replace("/", "\\")

            if texto_actual:
                texto_actual += f"\n{nueva_ruta}"
            else:
                texto_actual = nueva_ruta

            widget_destino.delete("1.0", "end")
            widget_destino.insert("1.0", texto_actual)
            widget_destino.config(state="disabled")

            # Guardar inmediatamente en la base de datos
            if not self.current_celular or not self.current_marca:
                messagebox.showwarning("Advertencia", "Debe seleccionar una cita para guardar archivos.")
                return

            try:
                conn = mysql.connector.connect(
                    host=MARIADB_HOST,
                    database=MARIADB_DATABASE,
                    user=MARIADB_USER,
                    password=MARIADB_PASSWORD
                )
                cursor = conn.cursor()

                # Verificar si existe registro en subida_numeros
                cursor.execute("SELECT COUNT(*) FROM subida_numeros WHERE celular = %s AND marca = %s",
                            (self.current_celular, self.current_marca))
                existe = cursor.fetchone()[0] > 0

                if existe:
                    cursor.execute("""
                        UPDATE subida_numeros SET archivo_subidos = %s WHERE celular = %s AND marca = %s
                    """, (texto_actual, self.current_celular, self.current_marca))
                else:
                    cursor.execute("""
                        INSERT INTO subida_numeros (celular, marca, archivo_subidos) VALUES (%s, %s, %s)
                    """, (self.current_celular, self.current_marca, texto_actual))

                conn.commit()
            except Error as e:
                messagebox.showerror("Error", f"No se pudo guardar archivos en base de datos:\n{e}")
            finally:
                if conn and conn.is_connected():
                    conn.close()

            messagebox.showinfo("Éxito", f"Archivo agregado:\n{nombre_archivo}")

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo subir el archivo:\n{e}")

    def abrir_archivo(self, widget, event=None):
        import os
        from tkinter import messagebox
        try:
            index = widget.index(f"@{event.x},{event.y}")
            linea = widget.get(f"{index} linestart", f"{index} lineend").strip()

            if not linea:
                messagebox.showwarning("Advertencia", "No se seleccionó ninguna ruta.")
                return

            if not os.path.isabs(linea):
                carpeta_compartida = r"\\192.168.1.150\archivos_subidos"
                ruta_completa = os.path.join(carpeta_compartida, linea)
            else:
                ruta_completa = linea

            if not os.path.exists(ruta_completa):
                messagebox.showerror("Error", f"No se encontró el archivo:\n{ruta_completa}")
                return

            os.startfile(ruta_completa)

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el archivo:\n{e}")

    def cargar_archivos_subidos(self, celular, marca):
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
                SELECT archivo_subidos
                FROM subida_numeros
                WHERE celular = %s AND marca = %s
            """, (celular, marca))

            resultado = cursor.fetchone()
            texto_archivos = resultado[0] if resultado and resultado[0] else ""

            widget_archivos = self.campos.get("ARCHIVOS SUBIDOS")
            if widget_archivos:
                widget_archivos.config(state="normal")
                widget_archivos.delete("1.0", "end")
                widget_archivos.insert("1.0", texto_archivos)
                widget_archivos.config(state="disabled")

        except Error as e:
            print(f"Error cargando archivos subidos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def refrescar_lista(self):
        self.limpiar_campos_formulario()
        self.cargar_citas_especialista()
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
