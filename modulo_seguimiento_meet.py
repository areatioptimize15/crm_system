from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll
from campo_adaptativo import crear_campo_adaptativo

def abrir_modulo_seguimiento_meet(ventana_principal):
    ModuloSeguimientoMeet(ventana_principal)

class ModuloSeguimientoMeet:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
    
        
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Seguimiento Meet")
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
        
        tk.Label(titulo_frame, text="📊 MÓDULO SEGUIMIENTO MEET", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Seguimiento de Citas con Especialistas", font=FUENTE_SUBTITULO, 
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

        # Entrada de búsqueda
        busqueda_frame = tk.Frame(frame_izq, bg=COLOR_FONDO_SECUNDARIO)
        busqueda_frame.pack(pady=(0, 10))

        tk.Label(busqueda_frame, text="🔍 Buscar:", font=FUENTE, 
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(side=tk.LEFT, padx=(5, 0))

        self.entrada_busqueda = tk.Entry(busqueda_frame, font=FUENTE, width=20,
                                        bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                        insertbackground=COLOR_TEXTO)
        self.entrada_busqueda.pack(side=tk.LEFT, padx=5)

        btn_buscar = tk.Button(busqueda_frame, text="Buscar", command=self.buscar_cita,
                            font=FUENTE, bg=COLOR_BOTON_ACCION, fg="white")
        btn_buscar.pack(side=tk.LEFT, padx=(5, 10))

        btn_buscar.bind("<Enter>", lambda e: btn_buscar.config(bg=COLOR_BOTON_ACCION_HOVER))
        btn_buscar.bind("<Leave>", lambda e: btn_buscar.config(bg=COLOR_BOTON_ACCION))
        tk.Label(frame_izq, text="📅 CITAS DISPONIBLES", font=FUENTE_SUBTITULO,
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

        tk.Label(frame_der, text="📝 SEGUIMIENTO DE LA CITA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, pady=20)

        self.crear_formulario_seguimiento(frame_der)

        # Frame inferior para botones y historial
        frame_inferior = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_inferior.pack(fill=tk.X, pady=20)

        # Botones principales
        frame_botones = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        frame_botones.pack(pady=10)
        
        # NUEVO BOTÓN LLAMAR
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

    def buscar_cita(self):
        texto = self.entrada_busqueda.get().strip().lower()
        if not texto:
            self.refrescar_lista()
            return

        self.lista_seguimientos.delete(0, tk.END) 

        coincidencias = []
        for i in self.obtener_seguimientos_disponibles():
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = i[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".lower()
            display_text = f"{fecha} {hora} - {celular} - {nombres} {ap_pat} {ap_mat} - {marca}"

            if texto in celular.lower() or texto in nombre_completo or texto in marca.lower():
                coincidencias.append(display_text)

        if not coincidencias:
            self.lista_seguimientos.insert(tk.END, "❌ No se encontraron coincidencias")
        else:
            for item in coincidencias:
                self.lista_seguimientos.insert(tk.END, item)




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

        # RESUMEN CON SCROLL (MEJORADO)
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

        # Agregar esto justo después del widget RESUMEN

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

        self.campos["RESÚMENES ANTERIORES (MEET)"] = resumenes_anteriores_widget

        row += 1


        # SECCIÓN 2: CAMPOS EDITABLES (SEGUIMIENTO)
        tk.Label(form_frame, text="✏️ SEGUIMIENTO CON ESPECIALISTA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=row, column=0, columnspan=2, pady=(20, 10))
        row += 1
        campos_editables = [
            ("PRECIO", "entero"),
            ("SOFTWARE", "entry"),
            ("¿CUÁNDO LLAMAR?", "fecha"),
            ("NOMBRE DE DATA FINAL", "text"),
            ("OBSERVACIONES DE LA COTIZACIÓN", "area"),
            ("FECHA DE LA CITA CON ESPECIALISTA", "fecha"),
            ("HORA DE LA CITA CON ESPECIALISTA", "combo"),
            ("ENTRÓ A LA CITA CON ESPECIALISTA?", "combo")
        ]

        for campo, tipo in campos_editables:
            tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO,
                    fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw" if tipo in ["text", "area"] else "w",
                                                    padx=(10, 20), pady=6)
            
            if tipo in ["text", "area"]:
                # Usar tk.Text para estos campos
                widget = tk.Text(form_frame, font=FUENTE, height=4 if tipo == "text" else 6, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO, wrap=tk.WORD)
            else:
                # Usar campo adaptativo para los demás
                widget = crear_campo_adaptativo(form_frame, campo, tipo)
            
            widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            self.campos[campo] = widget
            row += 1


        # Ahora agregar el widget "ARCHIVOS SUBIDOS" y botón, fuera de la lista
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

            # --- Aquí guardamos inmediatamente en la base de datos ---
            if not self.current_celular or not self.current_marca:
                messagebox.showwarning("Advertencia", "Debe seleccionar un seguimiento para guardar archivos.")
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

            # --------------------------------------------------------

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


    def obtener_seguimientos_disponibles(self):
        """Obtener citas donde validacion_cita_meet = 'SI' y entro_cita_especialista != 'SI'"""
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
                SELECT dl.celular, dl.marca, dl.fecha_meet, dl.hora_meet, dl.nombres, 
                       dl.apellido_paterno, dl.apellido_materno, dl.carrera, dl.posgrado, dl.universidad,
                       COALESCE(se.entro_cita_especialista, 'PENDIENTE') as entro_especialista
                FROM datos_llamadas dl
                LEFT JOIN seguimiento_especialista se ON dl.celular = se.celular AND dl.marca = se.marca
                WHERE dl.validacion_cita_meet = 'SI' 
                AND (se.entro_cita_especialista IS NULL OR se.entro_cita_especialista != 'SI')
                ORDER BY dl.fecha_meet ASC, dl.hora_meet ASC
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
                       carrera, posgrado, universidad
                FROM datos_llamadas 
                WHERE celular = %s AND marca = %s AND validacion_cita_meet = 'SI'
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

            # Generar resumen desde cita_meet
            self.generar_resumen_desde_cita_meet(celular, marca)
            self.generar_resumenes_anteriores(celular)

            
            # Cargar datos editables desde cita_meet y seguimiento_especialista
            self.cargar_datos_editables(celular, marca)
            
            # Cargar historial de llamadas de seguimiento
            self.cargar_historial_seguimiento(celular, marca)

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
                self.cargando_datos = False
        self.cargar_archivos_subidos(celular, marca)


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
                        avance, data, nombre_data, servicio, precio, software, cuando_inicia,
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
                        f"☑ NOMBRE DE LA DATA: {r[7] or '—'}\n"
                        f"☑ SERVICIO: {r[8] or '—'}\n"
                        f"☑ PRECIO: S/ {r[9] or '—'}\n"
                        f"☑ SOFTWARE: {r[10] or '—'}\n"
                        f"☑ ¿CUÁNDO CREES QUE INICIA?: {r[11] or '—'}\n"
                        f"☑ PERCEPCIÓN DEL DOCENTE: {r[12] or '—'}\n"
                        f"☑ OBJECIONES DEL CLIENTE TEMA: {r[13] or '—'}\n"
                        f"☑ ¿CUÁNDO LLAMAR?: {r[14] or '—'}\n"
                        f"☑ CUÁNDO PROGRAMAR CITA CON ESPECIALISTA: {r[15] or '—'}\n"
                        f"☑ OBSERVACIONES DEL MEET: {r[16] or '—'}\n"
                        f"☑ ESTADO DEL ARTE: {r[17] or '—'}\n"
                        f"☑ ANTECEDENTES: {r[18] or '—'}\n"
                        f"☑ TIPO DE FORMATO: {r[19] or '—'}\n"
                        f"☑ NIVEL DE TURNITING: {r[20] or '—'}\n"
                        f"☑ ENFOQUE DE LA INVESTIGACION: {r[21] or '—'}\n"
                        f"☑ NOMBRE DE LA DATA: {r[22] or '—'}\n"
                        f"☑ LIMITACIONES DEL CLIENTE: {r[23] or '—'}\n"
                        f"☑ CALIDAD DE ESTUDIO: {r[24] or '—'}\n"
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

    
    def cargar_datos_editables(self, celular, marca):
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
            
            # Obtener datos de cita_meet
            cursor.execute("""
                SELECT precio, software, cuando_llamar
                FROM cita_meet 
                WHERE celular = %s AND marca = %s
            """, (celular, marca))
            
            datos_meet = cursor.fetchone()
            
            # Obtener datos de seguimiento_especialista
            cursor.execute("""
                SELECT nombre_data_final, observaciones_cotizacion, fecha_cita_especialista,
                       hora_cita_especialista, entro_cita_especialista
                FROM seguimiento_especialista 
                WHERE celular = %s AND marca = %s
            """, (celular, marca))
            
            datos_seguimiento = cursor.fetchone()
            
            # Cargar datos de cita_meet
            if datos_meet:
                precio, software, cuando_llamar = datos_meet
                
                if precio and "PRECIO" in self.campos:
                    self.campos["PRECIO"].delete(0, tk.END)
                    self.campos["PRECIO"].insert(0, str(precio))
                    
                if software and "SOFTWARE" in self.campos:
                    self.campos["SOFTWARE"].delete(0, tk.END)
                    self.campos["SOFTWARE"].insert(0, str(software))
                    
                if cuando_llamar and "¿CUÁNDO LLAMAR?" in self.campos:
                    self.campos["¿CUÁNDO LLAMAR?"].delete(0, tk.END)
                    self.campos["¿CUÁNDO LLAMAR?"].insert(0, str(cuando_llamar))
            
            # Cargar datos de seguimiento_especialista
            if datos_seguimiento:
                nombre_data, obs_cotizacion, fecha_cita, hora_cita, entro_especialista = datos_seguimiento
                
                if nombre_data and "NOMBRE DE DATA FINAL" in self.campos:
                    self.campos["NOMBRE DE DATA FINAL"].delete("1.0", tk.END)
                    self.campos["NOMBRE DE DATA FINAL"].insert("1.0", str(nombre_data))

                if obs_cotizacion and "OBSERVACIONES DE LA COTIZACIÓN" in self.campos:
                    self.campos["OBSERVACIONES DE LA COTIZACIÓN"].delete("1.0", tk.END)
                    self.campos["OBSERVACIONES DE LA COTIZACIÓN"].insert("1.0", str(obs_cotizacion))

                if fecha_cita and "FECHA DE LA CITA CON ESPECIALISTA" in self.campos:
                    self.campos["FECHA DE LA CITA CON ESPECIALISTA"].delete(0, tk.END)
                    self.campos["FECHA DE LA CITA CON ESPECIALISTA"].insert(0, str(fecha_cita))

                if hora_cita and "HORA DE LA CITA CON ESPECIALISTA" in self.campos:
                    self.campos["HORA DE LA CITA CON ESPECIALISTA"].set(str(hora_cita))

                if entro_especialista and "ENTRÓ A LA CITA CON ESPECIALISTA?" in self.campos:
                    self.campos["ENTRÓ A LA CITA CON ESPECIALISTA?"].set(str(entro_especialista))

        except Error as e:
            print(f"Error cargando datos editables: {e}")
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
                FROM historial_seguimiento_especialista 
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
        
        VentanaLlamadaSeguimiento(self.ventana, self.current_celular, self.current_marca, self.actualizar_historial_tras_llamada)

    def actualizar_historial_tras_llamada(self):
        """Actualizar historial después de registrar una llamada"""
        if self.current_celular and self.current_marca:
            self.cargar_historial_seguimiento(self.current_celular, self.current_marca)

    def limpiar_campos_formulario(self):
        for campo_key, widget in self.campos.items():
            try:
                if campo_key in ["CELULAR", "MARCA", "NOMBRES", "APELLIDO PATERNO", "APELLIDO MATERNO",
                               "CARRERA", "MAESTRÍA / DOCTORADO", "UNIVERSIDAD", "RESUMEN"]:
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
                    elif isinstance(widget, tk.Text):
                        widget.delete("1.0", tk.END)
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
                'nombre_data_final': self.campos["NOMBRE DE DATA FINAL"].get("1.0", tk.END).strip(),
                'observaciones_cotizacion': self.campos["OBSERVACIONES DE LA COTIZACIÓN"].get("1.0", tk.END).strip(),
                'fecha_cita_especialista': self.campos["FECHA DE LA CITA CON ESPECIALISTA"].get().strip(),
                'hora_cita_especialista': self.campos["HORA DE LA CITA CON ESPECIALISTA"].get().strip(),
                'entro_cita_especialista': self.campos["ENTRÓ A LA CITA CON ESPECIALISTA?"].get()
            }

            # Actualizar datos en cita_meet
            cursor.execute("""
                UPDATE cita_meet SET precio = %s, software = %s, cuando_llamar = %s
                WHERE celular = %s AND marca = %s
            """, (
                self.campos["PRECIO"].get().strip(),
                self.campos["SOFTWARE"].get().strip(),
                self.campos["¿CUÁNDO LLAMAR?"].get().strip(),
                self.current_celular,
                self.current_marca
            ))

            # Verificar si existe registro en seguimiento_especialista
            cursor.execute("SELECT COUNT(*) FROM seguimiento_especialista WHERE celular = %s AND marca = %s", 
                          (self.current_celular, self.current_marca))
            existe = cursor.fetchone()[0] > 0

            if existe:
                # Actualizar registro existente
                cursor.execute("""
                    UPDATE seguimiento_especialista SET 
                        nombre_data_final = %s, observaciones_cotizacion = %s, 
                        fecha_cita_especialista = %s, hora_cita_especialista = %s,
                        entro_cita_especialista = %s
                    WHERE celular = %s AND marca = %s
                """, (
                    datos_seguimiento['nombre_data_final'],
                    datos_seguimiento['observaciones_cotizacion'],
                    datos_seguimiento['fecha_cita_especialista'],
                    datos_seguimiento['hora_cita_especialista'],
                    datos_seguimiento['entro_cita_especialista'],
                    self.current_celular,
                    self.current_marca
                ))
            else:
                # Crear nuevo registro
                cursor.execute("""
                    INSERT INTO seguimiento_especialista 
                    (celular, marca, nombre_data_final, observaciones_cotizacion,
                     fecha_cita_especialista, hora_cita_especialista, entro_cita_especialista)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    self.current_celular,
                    self.current_marca,
                    datos_seguimiento['nombre_data_final'],
                    datos_seguimiento['observaciones_cotizacion'],
                    datos_seguimiento['fecha_cita_especialista'],
                    datos_seguimiento['hora_cita_especialista'],
                    datos_seguimiento['entro_cita_especialista']
                ))

            conn.commit()

            if datos_seguimiento['entro_cita_especialista'] == "SI":
                messagebox.showinfo("✅ Seguimiento Completado", 
                                  "Seguimiento guardado exitosamente. La cita con especialista se ha completado y removido de la lista.")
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


class VentanaLlamadaSeguimiento:
    """Ventana para registrar llamadas de seguimiento"""
    def __init__(self, parent, celular, marca, callback_actualizacion):
        self.celular = celular
        self.marca = marca
        self.callback_actualizacion = callback_actualizacion
        
        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Registrar Llamada de Seguimiento")
        self.ventana.geometry("1000x1000")
        self.ventana.configure(bg=COLOR_FONDO)
        self.ventana.transient(parent)
        self.ventana.grab_set()
        
        # Centrar ventana
        self.ventana.update_idletasks()
        x = (self.ventana.winfo_screenwidth() // 2) - (1000 // 2)
        y = (self.ventana.winfo_screenheight() // 2) - (1000 // 2)
        self.ventana.geometry(f"1000x1000+{x}+{y}")
        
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
        
        campos = [
            ("ESTADO DE LA LLAMADA", "combo"),
            ("ASESOR", "combo")
        ]
        self.campos = {}

        for campo, tipo in campos:
            tk.Label(campos_frame, text=f"📋 {campo}:", font=FUENTE, 
                    bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))
            
            widget = crear_campo_adaptativo(campos_frame, campo, tipo)
            widget.pack(fill=tk.X if tipo != "area" else None, pady=(0, 15))
            self.campos[campo] = widget


        # Acuerdos de seguimiento
        tk.Label(campos_frame, text="📝 ACUERDOS DE SEGUIMIENTO:", font=FUENTE, 
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))
        
        self.acuerdos_text = tk.Text(campos_frame, font=FUENTE, height=8, 
                                    bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                    insertbackground=COLOR_TEXTO, wrap=tk.WORD)
        self.acuerdos_text.pack(fill=tk.BOTH, expand=True, pady=(0, 15))

     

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
            estado = self.campos["ESTADO DE LA LLAMADA"].get().strip()
            asesor = self.campos["ASESOR"].get().strip()
            acuerdos = self.acuerdos_text.get("1.0", tk.END).strip()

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
                INSERT INTO historial_seguimiento_especialista 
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
