from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll
from campo_adaptativo import crear_campo_adaptativo
import os
import subprocess
from tkinter import messagebox
from tkinter import filedialog
import shutil




def abrir_modulo_cita_meet(ventana_principal):
    ModuloCitaMeet(ventana_principal)

class ModuloCitaMeet:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
        
        # VERIFICAR Y CREAR TABLA cita_meet
        
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Cita Meet")
        self.ventana.attributes('-fullscreen', True)
        self.ventana.configure(bg=COLOR_FONDO)
        
        self.ventana.transient(ventana_principal)
        self.ventana.grab_set()
        
        # CANVAS PRINCIPAL CON SCROLL GENERAL
        canvas = tk.Canvas(self.ventana, bg=COLOR_FONDO, highlightthickness=0)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(self.ventana, orient="vertical", command=canvas.yview,
                                 bg=COLOR_FONDO, troughcolor=COLOR_FONDO,
                                 activebackground=COLOR_BOTON_HOVER)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        canvas.configure(yscrollcommand=scrollbar.set)

        self.scrollable_frame = tk.Frame(canvas, bg=COLOR_FONDO)
        canvas_window = canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")

        def configure_scroll_region(event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas_width = canvas.winfo_width()
            canvas.itemconfig(canvas_window, width=canvas_width)

        self.scrollable_frame.bind('<Configure>', configure_scroll_region)
        canvas.bind('<Configure>', configure_scroll_region)

        self.campos = {}
        self.lista_citas = None
        self.historial_listbox = None

        self.crear_interfaz_mejorada()
        self.cargar_citas()

        # Habilitar scroll con rueda del mouse
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

    def subir_archivo(self, widget_destino):

        try:
            # Seleccionar archivo
            archivo_local = filedialog.askopenfilename()
            if not archivo_local:
                return

            # Ruta compartida de red (ajusta según tu sistema si cambia)
            carpeta_destino = r"\\192.168.1.150\archivos_subidos"

            if not os.path.exists(carpeta_destino):
                os.makedirs(carpeta_destino)

            # Obtener solo nombre del archivo
            nombre_archivo = os.path.basename(archivo_local)

            # Ruta destino completa
            ruta_final = os.path.join(carpeta_destino, nombre_archivo)

            # Copiar el archivo al destino
            shutil.copy(archivo_local, ruta_final)

            # Insertar en el campo de texto
            widget_destino.config(state="normal")
            texto_actual = widget_destino.get("1.0", "end-1c").strip()
            nueva_ruta = ruta_final.replace("/", "\\")

            if texto_actual:
                texto_actual += f"\n{nueva_ruta}"
            else:
                texto_actual = nueva_ruta

            widget_destino.delete("1.0", tk.END)
            widget_destino.insert("1.0", texto_actual)
            widget_destino.config(state="disabled")

            messagebox.showinfo("Éxito", f"Archivo agregado:\n{nombre_archivo}")

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo subir el archivo:\n{e}")

    def abrir_archivo(self, widget, event=None):
        try:
            index = widget.index(f"@{event.x},{event.y}")
            linea = widget.get(f"{index} linestart", f"{index} lineend").strip()

            if not linea:
                messagebox.showwarning("Advertencia", "No se seleccionó ninguna ruta.")
                return

            # Armar ruta completa si solo viene el nombre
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

  

    def crear_interfaz_mejorada(self):
        # Título principal
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        
        tk.Label(titulo_frame, text="🎯 MÓDULO CITA MEET", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Gestión y Seguimiento de Reuniones Programadas", font=FUENTE_SUBTITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        # FRAME PRINCIPAL
        frame_principal = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_principal.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        frame_principal.grid_rowconfigure(0, weight=1)
        frame_principal.grid_columnconfigure(0, weight=0, minsize=400)
        frame_principal.grid_columnconfigure(1, weight=1)

        # PANEL IZQUIERDO - Lista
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

        lista_frame, self.lista_citas = crear_listbox_con_scroll(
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
        
        self.lista_citas.bind("<<ListboxSelect>>", self.on_select_cita)
        


        # PANEL DERECHO - Formulario
        frame_der = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_der.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=10)

        frame_der.grid_rowconfigure(1, weight=1)
        frame_der.grid_columnconfigure(0, weight=1)

        tk.Label(frame_der, text="📝 INFORMACIÓN DE LA CITA", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, pady=20)

        self.crear_formulario_expandible(frame_der)

        # FRAME INFERIOR PARA BOTONES Y HISTORIAL
        frame_inferior = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_inferior.pack(fill=tk.X, pady=20)

        # Botones
        frame_botones = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        frame_botones.pack(pady=10)
        
        btn_guardar = tk.Button(frame_botones, text="💾 GUARDAR INFORMACIÓN", command=self.guardar_cita,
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
        btn_guardar.bind("<Enter>", lambda e: btn_guardar.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        btn_guardar.bind("<Leave>", lambda e: btn_guardar.config(bg=COLOR_BOTON_GUARDAR))
        btn_refrescar.bind("<Enter>", lambda e: btn_refrescar.config(bg=COLOR_BOTON_REFRESCAR_HOVER))
        btn_refrescar.bind("<Leave>", lambda e: btn_refrescar.config(bg=COLOR_BOTON_REFRESCAR))

        # Historial
        frame_historial = tk.Frame(frame_inferior, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_historial.pack(fill=tk.X, padx=50, pady=10)

        tk.Label(frame_historial, text="📚 HISTORIAL DE LLAMADAS", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=10)
        
        historial_frame, self.historial_listbox = crear_listbox_con_scroll(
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

    def crear_formulario_expandible(self, parent):
        form_frame = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        form_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)
        form_frame.grid_columnconfigure(1, weight=1)
        
        # Lista de campos
        campos_info = [
            ("TIPO DE MEET", "automatico", True),
            ("RESUMEN CON OTRAS MARCAS", "area", True),
            ("CELULAR", "entry", True),
            ("MARCA", "entry", True),
            ("LINK DEL MEET", "entry", True),
            ("FECHA DE MEET", "fecha", True),
            ("HORA DE MEET", "entry", True),
            ("ENTRÓ AL MEET?", "combo1", False),
            ("ARCHIVOS SUBIDOS", "area", False),
            ("NOMBRES", "entry", False),
            ("APELLIDO PATERNO", "entry", False),
            ("APELLIDO MATERNO", "entry", False),
            ("CARRERA", "combo", False),
            ("POSGRADO", "combo", False),
            ("UNIVERSIDAD", "combo", False),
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
            ("¿CUÁNDO LLAMAR?", "fecha", False),
            ("CUÁNDO PROGRAMAR CITA CON ESPECIALISTA", "fecha", False),
            ("OBJECIONES DEL CLIENTE TEMA", "area", False),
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
            lbl = tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO,
                        fg=COLOR_TEXTO, anchor="w")
            lbl.grid(row=i, column=0, sticky="w", padx=(10, 20), pady=8)

            widget = None

            if tipo == "combo":
                widget = crear_campo_adaptativo(form_frame, campo, "combo")

            elif tipo == "fecha":
                widget = crear_campo_adaptativo(form_frame, campo, "fecha")

            elif tipo == "entero":
                widget = crear_campo_adaptativo(form_frame, campo, "entero")

            elif tipo == "combo1":
                widget = ttk.Combobox(form_frame, values=["PENDIENTE", "NO", "SI"], font=FUENTE, state="readonly")
                widget.set("PENDIENTE")

            elif tipo == "area":
                if campo == "RESUMEN CON OTRAS MARCAS":
                    area_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
                    area_frame.grid(row=i, column=1, sticky="nsew", padx=(20, 10), pady=8)

                    text_widget = tk.Text(area_frame, font=FUENTE, height=10, wrap=tk.WORD,
                                        bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                        insertbackground=COLOR_TEXTO)
                    scrollbar = tk.Scrollbar(area_frame, command=text_widget.yview)
                    text_widget.configure(yscrollcommand=scrollbar.set)

                    text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

                    widget = text_widget

                elif campo == "ARCHIVOS SUBIDOS":
                    # Text con botón para subir archivo y doble clic para abrir
                    widget = tk.Text(form_frame, font=FUENTE, height=4,
                                    bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                    insertbackground=COLOR_TEXTO, wrap=tk.WORD)
                    widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)

                    # Doble clic para abrir archivo específico por línea
                    widget.bind("<Double-Button-1>", lambda e, w=widget: self.abrir_archivo(w, e))

                    # Botón para subir archivo
                    btn_subir = tk.Button(form_frame, text="📎 Agregar archivo",
                                        font=FUENTE, bg=COLOR_BOTON_ACCION, fg="white",
                                        command=lambda w=widget: self.subir_archivo(w))
                    btn_subir.grid(row=i, column=2, padx=(5, 0))

                else:
                    # Text común para otras áreas
                    widget = tk.Text(form_frame, font=FUENTE, height=4,
                                    bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                    insertbackground=COLOR_TEXTO, wrap=tk.WORD)
                    widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)

                        
                        
          

            elif tipo == "automatico":
                widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_DESHABILITADA,
                                fg=COLOR_TEXTO_SECUNDARIO, state="disabled", width=40)

            else:
                widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL,
                                fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
                if bloqueado:
                    widget.config(state="disabled", disabledbackground=COLOR_ENTRADA_DESHABILITADA,
                                disabledforeground=COLOR_TEXTO_SECUNDARIO)

            if not (tipo == "area" and campo == "RESUMEN CON OTRAS MARCAS"):
                widget.grid(row=i, column=1, sticky="ew", padx=(20, 10), pady=8)

            self.campos[campo] = widget

       
        
    def buscar_cita(self):
        texto = self.entrada_busqueda.get().strip().lower()
        if not texto:
            self.refrescar_lista()
            return

        self.lista_citas.delete(0, tk.END)

        coincidencias = []
        for i in self.obtener_citas_disponibles():
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = i[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".lower()
            display_text = f"{fecha} {hora} - {celular} - {nombres} {ap_pat} {ap_mat} - {marca}"

            if texto in celular.lower() or texto in nombre_completo or texto in marca.lower():
                coincidencias.append(display_text)

        if not coincidencias:
            self.lista_citas.insert(tk.END, "❌ No se encontraron coincidencias")
        else:
            for item in coincidencias:
                self.lista_citas.insert(tk.END, item)

    def obtener_citas_disponibles(self):
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor(buffered=True)
                
                cursor.execute("""
                    SELECT celular, marca, fecha_meet, hora_meet, nombres, 
                           apellido_paterno, apellido_materno, carrera, posgrado, universidad,
                           link_meet, COALESCE(entro_meet, 'PENDIENTE') as entro_meet
                    FROM datos_llamadas 
                    WHERE link_meet IS NOT NULL AND link_meet != ''
                    AND (entro_meet IS NULL OR entro_meet != 'SI')
                    ORDER BY fecha_meet ASC, hora_meet ASC
                """)
            
                return cursor.fetchall()
                
        except Error as e:
            messagebox.showerror("Error", f"Error al obtener citas: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    
    def cargar_citas(self):
        self.lista_citas.delete(0, tk.END)
        citas = self.obtener_citas_disponibles()
        
        if not citas:
            self.lista_citas.insert(tk.END, "No hay citas disponibles con link asignado")
            return
            
        for cita in citas:
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = cita[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{fecha} {hora} - {celular} - {nombre_completo} - {marca}"
            self.lista_citas.insert(tk.END, display_text)

    def on_select_cita(self, event):
        if self.cargando_datos:
            return
            
        try:
            seleccion = self.lista_citas.curselection()
            if not seleccion:
                return
                
            indice_actual = seleccion[0]
            cita_actual = self.lista_citas.get(indice_actual)
            
            if self.ultimo_seleccionado == cita_actual:
                return
                
            self.ultimo_seleccionado = cita_actual
            self.cargar_datos_cita(cita_actual)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error en selección: {e}")

    def limpiar_campos_formulario(self):
        campos_bloqueados = ["CELULAR", "MARCA", "LINK DEL MEET", "FECHA DE MEET", "HORA DE MEET", "ARCHIVO ADJUNTO"]

        for campo_key, widget in self.campos.items():
            try:
                if campo_key in campos_bloqueados:
                    if isinstance(widget, tk.Entry):
                        widget.config(state="normal")
                        widget.delete(0, tk.END)
                        widget.config(state="disabled")
                elif isinstance(widget, ttk.Combobox):
                    if campo_key == "ENTRÓ AL MEET?":
                        widget.set("PENDIENTE")
                    else:
                        widget.set("")
                elif isinstance(widget, tk.Text):
                    widget.config(state="normal")
                    widget.delete("1.0", tk.END)
                    if campo_key in ["RESUMEN CON OTRAS MARCAS", "ARCHIVOS SUBIDOS", "OBSERVACIÓN DE SUBIDA"]:
                        widget.config(state="disabled")
                elif isinstance(widget, tk.Entry):
                    widget.delete(0, tk.END)
            except Exception as e:
                print(f"Error limpiando campo {campo_key}: {e}")
                continue

        if self.historial_listbox:
            self.historial_listbox.delete(0, tk.END)
            self.historial_listbox.insert(tk.END, "No hay llamadas registradas")

        self.ultimo_seleccionado = None
        self.current_celular = None
        self.current_marca = None

    
    

    
    def cargar_datos_cita(self, cita_seleccionada):
        if self.cargando_datos:
            return

        self.cargando_datos = True
        self.limpiar_campos_formulario()

        conn = None
        try:
            if "No hay citas" in cita_seleccionada:
                return

            partes = cita_seleccionada.split(" - ")
            celular = partes[1].strip()
            marca = partes[-1].strip()

            self.current_celular = celular
            self.current_marca = marca

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )

            if conn.is_connected():
                cursor = conn.cursor(buffered=True)

                # Obtener datos desde datos_llamadas + subida_numeros
                cursor.execute("""
                    SELECT dl.celular, dl.marca, dl.fecha_meet, dl.hora_meet, dl.nombres,
                        dl.apellido_paterno, dl.apellido_materno, dl.carrera, dl.posgrado, dl.universidad,
                        dl.link_meet, COALESCE(dl.entro_meet, 'PENDIENTE'),
                        sn.archivo_subidos, sn.observaciones_subida, sn.archivo_subidos
                    FROM datos_llamadas dl
                    LEFT JOIN subida_numeros sn ON dl.celular = sn.celular AND dl.marca = sn.marca
                    WHERE dl.celular = %s AND dl.marca = %s AND dl.link_meet IS NOT NULL AND dl.link_meet != ''
                """, (celular, marca))

                datos = cursor.fetchone()

                if not datos:
                    messagebox.showerror("Error", "No se encontraron datos para esta cita.")
                    return

                campos_datos = {
                    "CELULAR": datos[0],
                    "MARCA": datos[1],
                    "FECHA DE MEET": datos[2],
                    "HORA DE MEET": datos[3],
                    "NOMBRES": datos[4],
                    "APELLIDO PATERNO": datos[5],
                    "APELLIDO MATERNO": datos[6],
                    "CARRERA": datos[7],
                    "POSGRADO": datos[8],
                    "UNIVERSIDAD": datos[9],
                    "LINK DEL MEET": datos[10],
                    "ENTRÓ AL MEET?": datos[11],
                    "ARCHIVOS SUBIDOS": datos[12],
                    "OBSERVACIÓN DE SUBIDA": datos[13],
                    "ARCHIVO ADJUNTO": datos[14]
                }

                for campo_key, valor in campos_datos.items():
                    if campo_key not in self.campos:
                        continue

                    widget = self.campos[campo_key]

                    if isinstance(widget, tk.Entry):
                        widget.config(state="normal")
                        widget.delete(0, tk.END)
                        if valor:
                            widget.insert(0, str(valor))
                        if campo_key in ["CELULAR", "MARCA", "LINK DEL MEET", "FECHA DE MEET", "HORA DE MEET", "ARCHIVO ADJUNTO"]:
                            widget.config(state="disabled")

                    elif isinstance(widget, ttk.Combobox):
                        widget.set(str(valor) if valor else "")

                    elif isinstance(widget, tk.Text):
                        widget.config(state="normal")
                        widget.delete("1.0", tk.END)
                        if valor:
                            widget.insert("1.0", str(valor))
                        if campo_key in ["RESUMEN CON OTRAS MARCAS", "ARCHIVOS SUBIDOS", "OBSERVACIÓN DE SUBIDA"]:
                            widget.config(state="disabled")

                # Cargar datos adicionales
                self.cargar_datos_meet_existentes(celular, marca)
                self.cargar_historial_llamadas(celular, marca)

                # TIPO DE MEET automático
                # Calcular cuántos MEET anteriores completó ese celular con marcas distintas
                cursor.execute("""
                    SELECT COUNT(*) FROM cita_meet 
                    WHERE celular = %s AND marca != %s AND 
                        EXISTS (
                            SELECT 1 FROM datos_llamadas 
                            WHERE datos_llamadas.celular = cita_meet.celular 
                            AND datos_llamadas.marca = cita_meet.marca 
                            AND entro_meet = 'SI'
                        )
                """, (celular, marca))
                conteo_confirmados = cursor.fetchone()[0]

                # Asignar el tipo de meet según la cantidad de meet anteriores confirmados
                if conteo_confirmados == 0:
                    tipo_meet_valor = "DIAPOSITIVAS"
                elif conteo_confirmados == 1:
                    tipo_meet_valor = "BROCHURE"
                else:
                    tipo_meet_valor = "YA PASÓ POR DIAPOSITIVAS Y BRROCHURE (PELIGRO)"

                tipo_widget = self.campos["TIPO DE MEET"]
                tipo_widget.config(state="normal")
                tipo_widget.delete(0, tk.END)
                tipo_widget.insert(0, tipo_meet_valor)
                tipo_widget.config(state="disabled")

                

                # NUEVO RESUMEN CON TODOS LOS CAMPOS
                cursor.execute("""
                    SELECT cm.marca, dl.fecha_meet, dl.hora_meet,
                        cm.tipo_meet, cm.docente_meet, cm.tema, cm.bachiller, cm.data, cm.nombre_data,
                        cm.servicio, cm.precio, cm.software, cm.cuando_inicia, cm.percepcion_docente,
                        cm.objeciones_cliente, cm.cuando_llamar, cm.cuando_programar_cita,
                        cm.observaciones_meet, cm.estado_arte, cm.antecedentes, cm.tipo_formato,
                        cm.nivel_turniting, cm.enfoque_investigacion, cm.limitaciones_cliente, cm.calidad_estudio,
                        cm.es_individual
                    FROM cita_meet cm
                    INNER JOIN datos_llamadas dl ON dl.celular = cm.celular AND dl.marca = cm.marca
                    WHERE cm.celular = %s AND cm.marca != %s AND dl.entro_meet = 'SI'
                """, (celular, marca))

                otros = cursor.fetchall()
                resumen = ""

                for r in otros:
                    resumen += (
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

                campo_resumen = self.campos["RESUMEN CON OTRAS MARCAS"]
                campo_resumen.config(state="normal")
                campo_resumen.delete("1.0", tk.END)
                campo_resumen.insert("1.0", resumen if resumen else "No hay MEETs anteriores confirmados.")
                campo_resumen.config(state="disabled")

                
                
                cursor.close()

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
            self.cargando_datos = False

 

    def cargar_datos_meet_existentes(self, celular, marca):
        """Cargar datos del meet si ya existen en cita_meet"""
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor(buffered=True)
                
                cursor.execute("""
                    SELECT tipo_meet, docente_meet, tema, bachiller, es_individual,
                        avance, data, nombre_data, servicio, precio, software, cuando_inicia,
                        percepcion_docente, objeciones_cliente, cuando_llamar,
                        cuando_programar_cita, observaciones_meet,
                        estado_arte, antecedentes, tipo_formato, nivel_turniting,
                        enfoque_investigacion, limitaciones_cliente, calidad_estudio
                    FROM cita_meet
                    WHERE celular = %s AND marca = %s

                """, (celular, marca))
                
                datos_meet = cursor.fetchone()
                
                if datos_meet:
                    campos_meet = [
                        "TIPO DE MEET", "DOCENTE MEET", "TEMA", "BACHILLER", "¿ES INDIVIDUAL?",
                        "AVANCE", "DATA", "NOMBRE DE LA DATA", "SERVICIO", "PRECIO", "SOFTWARE", "¿CUÁNDO CREES QUE INICIA?",
                        "PERCEPCIÓN DEL DOCENTE", "OBJECIONES DEL CLIENTE TEMA", "¿CUÁNDO LLAMAR?",
                        "CUÁNDO PROGRAMAR CITA CON ESPECIALISTA", "OBSERVACIONES DEL MEET",
                        "ESTADO DEL ARTE", "ANTECEDENTES", "TIPO DE FORMATO", "NIVEL DE TURNITING",
                        "ENFOQUE DE LA INVESTIGACION", "LIMITACIONES DEL CLIENTE", "CALIDAD DE ESTUDIO"
                    ]

                    
                    
                    for i, valor in enumerate(datos_meet):
                        if i < len(campos_meet):
                            campo_key = campos_meet[i]
                            if campo_key in self.campos:
                                widget = self.campos[campo_key]
                                
                                if isinstance(widget, ttk.Combobox):
                                    widget.set(str(valor) if valor is not None else "")
                                elif isinstance(widget, tk.Text):
                                    widget.delete("1.0", tk.END)
                                    widget.insert("1.0", str(valor) if valor is not None else "")
                                else:
                                    widget.delete(0, tk.END)
                                    widget.insert(0, str(valor) if valor is not None else "")
                    
                                    
        except Error as e:
            print(f"Error cargando datos meet existentes: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_historial_llamadas(self, celular, marca):
        self.historial_listbox.delete(0, tk.END)
        
        conn = None
        try:
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor(buffered=True)
                cursor.execute("""
                    SELECT fecha_llamada, hora_llamada, estado, acuerdos, asesor 
                    FROM historial_llamadas 
                    WHERE celular = %s AND marca = %s 
                    ORDER BY fecha_llamada DESC, hora_llamada DESC
                """, (celular, marca))
                llamadas = cursor.fetchall()
                
                if llamadas:
                    for llamada in llamadas:
                        fecha, hora, estado, acuerdos, asesor = llamada
                        asesor_info = f" - {asesor}" if asesor else ""
                        resumen = f"{fecha} {hora}{asesor_info} - {estado}: {acuerdos}"
                        self.historial_listbox.insert(tk.END, resumen)
                else:
                    self.historial_listbox.insert(tk.END, "No hay llamadas registradas")
        except Error as e:
            messagebox.showerror("Error", f"Error al cargar historial: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def guardar_cita(self):
        """MÉTODO CORREGIDO - AHORA GUARDA TODOS LOS DATOS DEL MEET"""
        conn = None
        try:
            if not self.current_celular or not self.current_marca:
                messagebox.showwarning("Advertencia", "Debe seleccionar una cita de la lista.")
                return

            # OBTENER TODOS LOS DATOS DEL FORMULARIO
            datos_actualizados = {}
            for campo_key, widget in self.campos.items():
                if campo_key in ["CELULAR", "MARCA", "LINK DEL MEET", "FECHA DE MEET", "HORA DE MEET"]:
                    continue  # estos no se actualizan

                try:
                    if isinstance(widget, tk.Text):
                        datos_actualizados[campo_key] = widget.get("1.0", tk.END).strip()
                    else:
                        datos_actualizados[campo_key] = widget.get().strip()
                except Exception as e:
                    print(f"⚠️ Error obteniendo campo {campo_key}: {e}")

            
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor(buffered=True)

                # 1. ACTUALIZAR datos_llamadas (como antes)
                cursor.execute("""
                    UPDATE datos_llamadas SET 
                        nombres = %s, apellido_paterno = %s, apellido_materno = %s, 
                        carrera = %s, posgrado = %s, universidad = %s, entro_meet = %s
                    WHERE celular = %s AND marca = %s
                """, (
                    datos_actualizados["NOMBRES"],
                    datos_actualizados["APELLIDO PATERNO"],
                    datos_actualizados["APELLIDO MATERNO"],
                    datos_actualizados["CARRERA"],
                    datos_actualizados["POSGRADO"],
                    datos_actualizados["UNIVERSIDAD"],
                    datos_actualizados["ENTRÓ AL MEET?"],
                    self.current_celular,
                    self.current_marca
                ))

                # 2. GUARDAR DATOS DEL MEET EN cita_meet (NUEVO)
                datos_meet = {
                    'tipo_meet': datos_actualizados.get("TIPO DE MEET", ""),
                    'docente_meet': datos_actualizados.get("DOCENTE MEET", ""),
                    'tema': datos_actualizados.get("TEMA", ""),
                    'bachiller': datos_actualizados.get("BACHILLER", ""),
                    'es_individual': datos_actualizados.get("¿ES INDIVIDUAL?", ""),
                    'avance': datos_actualizados.get("AVANCE", ""),
                    'data': datos_actualizados.get("DATA", ""),
                    'nombre_data': datos_actualizados.get("NOMBRE DE LA DATA", ""),
                    'servicio': datos_actualizados.get("SERVICIO", ""),
                    'precio': datos_actualizados.get("PRECIO", ""),
                    'software': datos_actualizados.get("SOFTWARE", ""),
                    'cuando_inicia': datos_actualizados.get("¿CUÁNDO CREES QUE INICIA?", ""),
                    'percepcion_docente': datos_actualizados.get("PERCEPCIÓN DEL DOCENTE", ""),
                    'objeciones_cliente': datos_actualizados.get("OBJECIONES DEL CLIENTE TEMA", ""),
                    'cuando_llamar': datos_actualizados.get("¿CUÁNDO LLAMAR?", ""),
                    'cuando_programar_cita': datos_actualizados.get("CUÁNDO PROGRAMAR CITA CON ESPECIALISTA", ""),
                    'observaciones_meet': datos_actualizados.get("OBSERVACIONES DEL MEET", ""),
                    'estado_arte': datos_actualizados.get("ESTADO DEL ARTE", ""),
                    'antecedentes': datos_actualizados.get("ANTECEDENTES", ""),
                    'tipo_formato': datos_actualizados.get("TIPO DE FORMATO", ""),
                    'nivel_turniting': datos_actualizados.get("NIVEL DE TURNITING", ""),
                    'enfoque_investigacion': datos_actualizados.get("ENFOQUE DE LA INVESTIGACION", ""),
                    'limitaciones_cliente': datos_actualizados.get("LIMITACIONES DEL CLIENTE", ""),
                    'calidad_estudio': datos_actualizados.get("CALIDAD DE ESTUDIO", "")
}

       

                # Verificar si existe el registro en cita_meet
                cursor.execute("SELECT COUNT(*) FROM cita_meet WHERE celular = %s AND marca = %s", 
                              (self.current_celular, self.current_marca))
                existe = cursor.fetchone()[0] > 0

                if existe:
                    # Actualizar registro existente
                    set_clause = ", ".join([f"{field} = %s" for field in datos_meet.keys()])
                    values = list(datos_meet.values()) + [self.current_celular, self.current_marca]
                    
                    cursor.execute(f"""
                        UPDATE cita_meet SET {set_clause}
                        WHERE celular = %s AND marca = %s
                    """, values)
                    
                    print(f"✅ DATOS DEL MEET ACTUALIZADOS en cita_meet")
                else:
                    # Crear nuevo registro
                    campos_insert = ["celular", "marca"] + list(datos_meet.keys())
                    valores_insert = [self.current_celular, self.current_marca] + list(datos_meet.values())
                    placeholders = ", ".join(["%s" for _ in campos_insert])
                    
                    cursor.execute(f"""
                        INSERT INTO cita_meet ({", ".join(campos_insert)})
                        VALUES ({placeholders})
                    """, valores_insert)
                    
                    print(f"✅ NUEVO REGISTRO CREADO en cita_meet")

                conn.commit()

                if datos_actualizados["ENTRÓ AL MEET?"] == "SI":
                    messagebox.showinfo("✅ Guardado Completo", 
                                      "Información guardada exitosamente en datos_llamadas y cita_meet. El registro se ha confirmado y removido de la lista.")
                    self.refrescar_lista()
                else:
                    messagebox.showinfo("✅ Guardado", "Información de la cita guardada exitosamente en ambas tablas.")

        except Error as e:
            messagebox.showerror("❌ Error", f"Error al guardar información: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def refrescar_lista(self):
        self.limpiar_campos_formulario()
        self.cargar_citas()
        messagebox.showinfo("🔄 Refrescar", "Lista de citas actualizada y formulario limpiado.")

    def cerrar_ventana(self):
        self.ventana.grab_release()
        self.ventana.destroy()
