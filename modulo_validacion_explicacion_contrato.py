from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll

def abrir_modulo_validacion_explicacion_contrato(ventana_principal):
    ModuloValidacionExplicacionContrato(ventana_principal)

class ModuloValidacionExplicacionContrato:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
        
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Validación de Explicación de Contrato")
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
        
        tk.Label(titulo_frame, text="✅ MÓDULO VALIDACIÓN DE EXPLICACIÓN DE CONTRATO", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Validación de Explicaciones de Contrato Realizadas", font=FUENTE_SUBTITULO, 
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

        tk.Label(frame_izq, text="✅ EXPLICACIONES PARA VALIDAR", font=FUENTE_SUBTITULO,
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

        tk.Label(frame_der, text="📝 VALIDACIÓN DE EXPLICACIÓN", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, pady=20)

        self.crear_formulario_validacion(frame_der)

        # Frame inferior para botones
        frame_inferior = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_inferior.pack(fill=tk.X, pady=20)

        # Botones principales
        frame_botones = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        frame_botones.pack(pady=10)
        
        # BOTÓN CORREGIR
        btn_corregir = tk.Button(frame_botones, text="🔧 CORREGIR EXPLICACIÓN", command=self.abrir_ventana_correccion,
                                bg="#FF6B35", fg="white", font=FUENTE_BOTON, 
                                width=25, height=2, relief=tk.RAISED, bd=3,
                                activebackground="#E55A2B")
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
        botones_hover = [
            (btn_corregir, "#FF6B35", "#E55A2B"),
            (btn_guardar, COLOR_BOTON_GUARDAR, COLOR_BOTON_GUARDAR_HOVER),
            (btn_refrescar, COLOR_BOTON_REFRESCAR, COLOR_BOTON_REFRESCAR_HOVER)
        ]
        
        for btn, color, hover_color in botones_hover:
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
        
        # SECCIÓN 1: CAMPOS FIJOS (NO EDITABLES)
        tk.Label(form_frame, text="📋 INFORMACIÓN BÁSICA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, columnspan=2, pady=(0, 10))
        
        campos_fijos = [
            "ENTRÓ A LA EXPLICACIÓN DE CONTRATO",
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

        # RESUMEN DE LA EXPLICACIÓN DE CONTRATO
        tk.Label(form_frame, text="RESUMEN DE LA EXPLICACIÓN DE CONTRATO", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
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
        def configure_resumen_scroll(event=None, canvas=resumen_canvas, window=canvas_window):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas_width = canvas.winfo_width()
            canvas.itemconfig(window, width=canvas_width)
        
        resumen_widget.bind('<Configure>', configure_resumen_scroll)
        resumen_canvas.bind('<Configure>', configure_resumen_scroll)
        
        self.campos["RESUMEN DE LA EXPLICACIÓN DE CONTRATO"] = resumen_widget
        row += 1

        # SECCIÓN 2: CAMPOS EDITABLES DE VALIDACIÓN
        tk.Label(form_frame, text="✏️ VALIDACIÓN DE LA EXPLICACIÓN", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=row, column=0, columnspan=2, pady=(20, 10))
        row += 1
        
        # ASISTENTE DE SUPERVISIÓN DE EXPLICACIÓN DE CONTRATO
        tk.Label(form_frame, text="ASISTENTE DE SUPERVISIÓN DE EXPLICACIÓN DE CONTRATO", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="w", padx=(10, 20), pady=6)
        
        widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                         insertbackground=COLOR_TEXTO)
        widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        self.campos["ASISTENTE DE SUPERVISIÓN DE EXPLICACIÓN DE CONTRATO"] = widget
        row += 1

        # GRABACIÓN DE LA EXPLICACIÓN DE CONTRATO
        tk.Label(form_frame, text="GRABACIÓN DE LA EXPLICACIÓN DE CONTRATO", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="w", padx=(10, 20), pady=6)
        
        widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                         insertbackground=COLOR_TEXTO)
        widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        self.campos["GRABACIÓN DE LA EXPLICACIÓN DE CONTRATO"] = widget
        row += 1

        # OBSERVACIONES DE LA GRABACIÓN DE EXPLICACIÓN DE CONTRATO
        tk.Label(form_frame, text="OBSERVACIONES DE LA GRABACIÓN DE EXPLICACIÓN DE CONTRATO", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw", padx=(10, 20), pady=6)
        
        widget = tk.Text(form_frame, font=FUENTE, height=4, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                        insertbackground=COLOR_TEXTO, wrap=tk.WORD)
        widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        self.campos["OBSERVACIONES DE LA GRABACIÓN DE EXPLICACIÓN DE CONTRATO"] = widget
        row += 1

        # VALIDACIÓN DE EXPLICACIÓN DE CONTRATO
        tk.Label(form_frame, text="VALIDACIÓN DE EXPLICACIÓN DE CONTRATO", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="w", padx=(10, 20), pady=6)
        
        widget = ttk.Combobox(form_frame, values=["PENDIENTE", "APROBADA", "RECHAZADA", "REQUIERE CORRECCIÓN"], 
                             font=FUENTE, state="readonly")
        widget.set("PENDIENTE")
        widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
        self.campos["VALIDACIÓN DE EXPLICACIÓN DE CONTRATO"] = widget
        row += 1

    def obtener_validaciones_disponibles(self):
        """Obtener registros que entraron a la explicación y necesitan validación"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()
            
            # FILTRO: Solo mostrar registros donde:
            # 1. entro_explicacion_contrato = 'SI'
            # 2. validacion_explicacion_contrato = 'PENDIENTE' o NULL
            cursor.execute("""
                SELECT dl.celular, dl.marca, dl.fecha_explicacion_contrato, dl.hora_explicacion_contrato,
                       dl.nombres, dl.apellido_paterno, dl.apellido_materno, dl.carrera, 
                       dl.posgrado, dl.universidad
                FROM datos_llamadas dl
                WHERE dl.entro_explicacion_contrato = 'SI'
                AND (dl.validacion_explicacion_contrato IS NULL OR dl.validacion_explicacion_contrato = 'PENDIENTE')
                ORDER BY dl.fecha_explicacion_contrato ASC, dl.hora_explicacion_contrato ASC
            """)
        
            return cursor.fetchall()
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al obtener validaciones: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_validaciones(self):
        self.lista_validaciones.delete(0, tk.END)
        validaciones = self.obtener_validaciones_disponibles()
        
        if not validaciones:
            self.lista_validaciones.insert(tk.END, "No hay explicaciones pendientes de validación")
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
            if "No hay explicaciones" in validacion_seleccionada:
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
            cursor = conn.cursor()

            # Obtener datos básicos de datos_llamadas
            cursor.execute("""
                SELECT celular, marca, nombres, apellido_paterno, apellido_materno, 
                       carrera, posgrado, universidad, entro_explicacion_contrato,
                       asistente_supervision_explicacion, grabacion_explicacion_contrato,
                       observaciones_grabacion_explicacion, validacion_explicacion_contrato
                FROM datos_llamadas 
                WHERE celular = %s AND marca = %s
            """, (celular, marca))
        
            datos_basicos = cursor.fetchone()
        
            if not datos_basicos:
                messagebox.showerror("Error", "No se encontraron datos para esta validación.")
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
                "ENTRÓ A LA EXPLICACIÓN DE CONTRATO": datos_basicos[8]
            }

            for campo_key, valor in campos_fijos_valores.items():
                if campo_key in self.campos:
                    widget = self.campos[campo_key]
                    widget.config(state="normal")
                    widget.delete(0, tk.END)
                    if valor:
                        widget.insert(0, str(valor))
                    widget.config(state="disabled")

            # Generar resumen de la explicación
            self.generar_resumen_explicacion(celular, marca)
            
            # Cargar campos editables de validación
            campos_editables_valores = {
                "ASISTENTE DE SUPERVISIÓN DE EXPLICACIÓN DE CONTRATO": datos_basicos[9],
                "GRABACIÓN DE LA EXPLICACIÓN DE CONTRATO": datos_basicos[10],
                "OBSERVACIONES DE LA GRABACIÓN DE EXPLICACIÓN DE CONTRATO": datos_basicos[11],
                "VALIDACIÓN DE EXPLICACIÓN DE CONTRATO": datos_basicos[12] if datos_basicos[12] else "PENDIENTE"
            }

            for campo_key, valor in campos_editables_valores.items():
                if campo_key in self.campos:
                    widget = self.campos[campo_key]
                    if isinstance(widget, tk.Text):
                        widget.delete("1.0", tk.END)
                        if valor:
                            widget.insert("1.0", str(valor))
                    elif isinstance(widget, ttk.Combobox):
                        widget.set(valor if valor else "PENDIENTE")
                    else:
                        widget.delete(0, tk.END)
                        if valor:
                            widget.insert(0, str(valor))

        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
            self.cargando_datos = False

    def generar_resumen_explicacion(self, celular, marca):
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
            
            if datos_explicacion:
                for i, valor in enumerate(datos_explicacion):
                    campo_nombre = campos_labels[i]
                    valor_mostrar = str(valor).strip() if valor and str(valor).strip() else "[VACÍO]"
                    resumen_lineas.append(f"{campo_nombre}: {valor_mostrar}")
            else:
                for campo_nombre in campos_labels:
                    resumen_lineas.append(f"{campo_nombre}: [SIN DATOS]")
            
            resumen_texto = "\n".join(resumen_lineas)
            
            widget_resumen = self.campos["RESUMEN DE LA EXPLICACIÓN DE CONTRATO"]
            widget_resumen.config(state="normal")
            widget_resumen.delete("1.0", tk.END)
            widget_resumen.insert("1.0", resumen_texto)
            widget_resumen.config(state="disabled")
            
        except Exception as e:
            print(f"❌ ERROR generando resumen explicación: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def abrir_ventana_correccion(self):
        """Abrir ventana para corregir datos de la explicación"""
        if not self.current_celular or not self.current_marca:
            messagebox.showwarning("Advertencia", "Debe seleccionar una validación de la lista.")
            return
        
        VentanaCorreccionExplicacion(self.ventana, self.current_celular, self.current_marca, self.actualizar_tras_correccion)

    def actualizar_tras_correccion(self):
        """Actualizar después de corregir explicación"""
        if self.current_celular and self.current_marca:
            # Recargar datos de la validación actual
            validacion_actual = self.ultimo_seleccionado
            if validacion_actual:
                self.cargar_datos_validacion(validacion_actual)

    def limpiar_campos_formulario(self):
        for campo_key, widget in self.campos.items():
            try:
                if isinstance(widget, tk.Text):
                    widget.config(state="normal")
                    widget.delete("1.0", tk.END)
                    if "RESUMEN" in campo_key:
                        widget.config(state="disabled")
                elif isinstance(widget, ttk.Combobox):
                    widget.set("PENDIENTE")
                else:
                    widget.config(state="normal")
                    widget.delete(0, tk.END)
                    if campo_key in ["CELULAR", "MARCA", "NOMBRES", "APELLIDO PATERNO", "APELLIDO MATERNO",
                                   "CARRERA", "MAESTRÍA / DOCTORADO", "UNIVERSIDAD", 
                                   "ENTRÓ A LA EXPLICACIÓN DE CONTRATO"]:
                        widget.config(state="disabled")
            except Exception as e:
                print(f"Error limpiando campo {campo_key}: {e}")
                continue
        
        self.ultimo_seleccionado = None
        self.current_celular = None
        self.current_marca = None

    def guardar_validacion(self):
        """Guardar datos de validación"""
        conn = None
        try:
            if not self.current_celular or not self.current_marca:
                messagebox.showwarning("Advertencia", "Debe seleccionar una validación de la lista.")
                return

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            # Obtener valores de campos editables
            asistente = self.campos["ASISTENTE DE SUPERVISIÓN DE EXPLICACIÓN DE CONTRATO"].get().strip()
            grabacion = self.campos["GRABACIÓN DE LA EXPLICACIÓN DE CONTRATO"].get().strip()
            observaciones = self.campos["OBSERVACIONES DE LA GRABACIÓN DE EXPLICACIÓN DE CONTRATO"].get("1.0", tk.END).strip()
            validacion = self.campos["VALIDACIÓN DE EXPLICACIÓN DE CONTRATO"].get()

            # Actualizar datos en datos_llamadas
            cursor.execute("""
                UPDATE datos_llamadas SET 
                    asistente_supervision_explicacion = %s,
                    grabacion_explicacion_contrato = %s,
                    observaciones_grabacion_explicacion = %s,
                    validacion_explicacion_contrato = %s
                WHERE celular = %s AND marca = %s
            """, (asistente, grabacion, observaciones, validacion, 
                  self.current_celular, self.current_marca))

            conn.commit()

            # Mensaje especial si validación fue completada
            if validacion != "PENDIENTE":
                messagebox.showinfo("✅ Guardado", 
                                  f"Validación guardada exitosamente.\n\n"
                                  f"🎉 VALIDACIÓN COMPLETADA: {validacion}\n"
                                  f"Este registro ha completado el proceso de explicación.")
                # Refrescar lista para que desaparezca
                self.refrescar_lista()
            else:
                messagebox.showinfo("✅ Guardado", "Información de validación guardada exitosamente.")

        except Exception as e:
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


class VentanaCorreccionExplicacion:
    """Ventana para corregir datos de la explicación"""
    def __init__(self, parent, celular, marca, callback_actualizacion):
        self.celular = celular
        self.marca = marca
        self.callback_actualizacion = callback_actualizacion
        
        self.ventana = tk.Toplevel(parent)
        self.ventana.title("Corregir Explicación de Contrato")
        self.ventana.geometry("600x500")
        self.ventana.configure(bg=COLOR_FONDO)
        self.ventana.transient(parent)
        self.ventana.grab_set()
        
        # Centrar ventana
        self.ventana.update_idletasks()
        x = (self.ventana.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.ventana.winfo_screenheight() // 2) - (500 // 2)
        self.ventana.geometry(f"600x500+{x}+{y}")
        
        self.crear_interfaz_correccion()
        self.cargar_datos_actuales()

    def crear_interfaz_correccion(self):
        # Título
        titulo_frame = tk.Frame(self.ventana, bg=COLOR_FONDO)
        titulo_frame.pack(pady=20, fill=tk.X)
        
        tk.Label(titulo_frame, text="🔧 CORREGIR EXPLICACIÓN DE CONTRATO", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text=f"Cliente: {self.celular} - {self.marca}", font=FUENTE_SUBTITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        # Frame principal
        main_frame = tk.Frame(self.ventana, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)

        # Campos de corrección
        campos_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        campos_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # DOCENTE DE EXPLICACIÓN DE CONTRATO
        tk.Label(campos_frame, text="DOCENTE DE EXPLICACIÓN DE CONTRATO:", font=FUENTE, 
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))
        
        self.docente_entry = tk.Entry(campos_frame, font=FUENTE, 
                                     bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                     insertbackground=COLOR_TEXTO)
        self.docente_entry.pack(fill=tk.X, pady=(0, 15))

        # AJUSTES DE CONTRATOS
        tk.Label(campos_frame, text="AJUSTES DE CONTRATOS:", font=FUENTE, 
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))
        
        self.ajustes_text = tk.Text(campos_frame, font=FUENTE, height=4, 
                                   bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                   insertbackground=COLOR_TEXTO, wrap=tk.WORD)
        self.ajustes_text.pack(fill=tk.X, pady=(0, 15))

        # CUANDO LLAMAR
        tk.Label(campos_frame, text="CUANDO LLAMAR:", font=FUENTE, 
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))
        
        self.cuando_llamar_entry = tk.Entry(campos_frame, font=FUENTE, 
                                           bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                           insertbackground=COLOR_TEXTO)
        self.cuando_llamar_entry.pack(fill=tk.X, pady=(0, 15))

        # OBSERVACIONES DE EXPLICACIÓN DE CONTRATO
        tk.Label(campos_frame, text="OBSERVACIONES DE EXPLICACIÓN DE CONTRATO:", font=FUENTE, 
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(anchor="w", pady=(0, 5))
        
        self.observaciones_text = tk.Text(campos_frame, font=FUENTE, height=4, 
                                         bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                         insertbackground=COLOR_TEXTO, wrap=tk.WORD)
        self.observaciones_text.pack(fill=tk.X, pady=(0, 15))

        # Botones
        btn_frame = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        btn_frame.pack(fill=tk.X, padx=20, pady=15)

        btn_guardar = tk.Button(btn_frame, text="💾 GUARDAR CORRECCIONES", command=self.guardar_correcciones,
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

    def cargar_datos_actuales(self):
        """Cargar los datos actuales de la explicación"""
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
            """, (self.celular, self.marca))

            datos = cursor.fetchone()

            if datos:
                # Cargar datos en los campos
                if datos[0]:
                    self.docente_entry.insert(0, datos[0])
                if datos[1]:
                    self.ajustes_text.insert("1.0", datos[1])
                if datos[2]:
                    self.cuando_llamar_entry.insert(0, datos[2])
                if datos[3]:
                    self.observaciones_text.insert("1.0", datos[3])

        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar datos actuales: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def guardar_correcciones(self):
        """Guardar las correcciones realizadas"""
        conn = None
        try:
            # Obtener valores
            docente = self.docente_entry.get().strip()
            ajustes = self.ajustes_text.get("1.0", tk.END).strip()
            cuando_llamar = self.cuando_llamar_entry.get().strip()
            observaciones = self.observaciones_text.get("1.0", tk.END).strip()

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
                    docente_explicacion_contrato = %s,
                    ajustes_contratos = %s,
                    cuando_llamar_explicacion = %s,
                    observaciones_explicacion_contrato = %s
                WHERE celular = %s AND marca = %s
            """, (docente, ajustes, cuando_llamar, observaciones, self.celular, self.marca))

            conn.commit()

            messagebox.showinfo("✅ Correcciones Guardadas", 
                              "Las correcciones han sido guardadas exitosamente.\n\n"
                              "Los datos se actualizarán en el resumen de validación.")

            # Actualizar en ventana principal
            self.callback_actualizacion()
            self.cerrar_ventana()

        except Exception as e:
            messagebox.showerror("❌ Error", f"Error al guardar correcciones: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cerrar_ventana(self):
        """Cerrar la ventana de corrección"""
        self.ventana.grab_release()
        self.ventana.destroy()
