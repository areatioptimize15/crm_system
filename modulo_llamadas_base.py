from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import messagebox
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll
from campo_adaptativo import crear_campo_adaptativo
from tkinter import filedialog
import shutil
import os 

class ModuloLlamadasBase:
    def __init__(self, ventana_principal, marca, titulo):
        self.marca = marca
        self.titulo = titulo
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
        
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title(f"Módulo de Llamadas - {titulo}")
        self.ventana.attributes('-fullscreen', True)
        self.ventana.configure(bg=COLOR_FONDO)
        
        self.ventana.transient(ventana_principal)
        self.ventana.grab_set()
        
        canvas = tk.Canvas(self.ventana, bg=COLOR_FONDO, highlightthickness=0)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(self.ventana, orient="vertical", command=canvas.yview,
                                 bg=COLOR_FONDO, troughcolor=COLOR_FONDO,
                                 activebackground=COLOR_BOTON_HOVER)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        canvas.configure(yscrollcommand=scrollbar.set)
        def resize_scrollable_frame(event):
            canvas.itemconfig(self.window_canvas, width=event.width)

        canvas.bind('<Configure>', resize_scrollable_frame)


        self.scrollable_frame = tk.Frame(canvas, bg=COLOR_FONDO)
        self.window_canvas = canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        self.scrollable_frame.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_mousewheel))
        self.scrollable_frame.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))


        self.campos = {}
        self.lista_numeros = None
        self.historial_listbox = None
        
        self.crear_interfaz()
        self.cargar_numeros()

    def crear_interfaz(self):
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15)
        
        tk.Label(titulo_frame, text=f"📞 MÓDULO DE LLAMADAS", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text=self.titulo, font=FUENTE_SUBTITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        frame_principal = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_principal.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        frame_izq = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_izq.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10), pady=10)

        tk.Label(frame_izq, text="📋 NÚMEROS DISPONIBLES", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=15)

        lista_frame, self.lista_numeros = crear_listbox_con_scroll(
            frame_izq, 
            font=FUENTE_LISTA, 
            width=45, 
            height=28,
            bg=COLOR_LISTA, 
            fg=COLOR_TEXTO, 
            selectbackground=COLOR_SELECCION,
            selectforeground="white",
            activestyle="dotbox"
        )
        lista_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        
        self.lista_numeros.bind("<<ListboxSelect>>", self.on_select_numero)

        frame_der = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_der.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=10)

        tk.Label(frame_der, text="👤 INFORMACIÓN DEL CONTACTO", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, columnspan=2, pady=20)

        self.crear_campos_formulario(frame_der)

        self.crear_botones_accion(frame_der)

        self.crear_historial_llamadas(frame_der)

        btn_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        btn_frame.pack(pady=20)
        
        btn_regresar = tk.Button(btn_frame, text="🔙 Regresar al Menú Principal", 
                                command=self.cerrar_ventana, bg=COLOR_BOTON_SALIR, fg="white", 
                                font=FUENTE_BOTON, width=30, height=2, relief=tk.RAISED, bd=3,
                                activebackground=COLOR_BOTON_SALIR_HOVER)
        btn_regresar.pack()
        
        btn_regresar.bind("<Enter>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_regresar.bind("<Leave>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR))

    def on_select_numero(self, event):
        if self.cargando_datos:
            return
            
        try:
            seleccion = self.lista_numeros.curselection()
            if not seleccion:
                return
                
            indice_actual = seleccion[0]
            numero_actual = self.lista_numeros.get(indice_actual)
            
            if self.ultimo_seleccionado == numero_actual:
                return
                
            self.ultimo_seleccionado = numero_actual
            self.cargar_datos_numero(numero_actual)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error en selección: {e}")

    def crear_campos_formulario(self, parent):
        
        etiquetas = [
            "HISTORIAL OTRAS MARCAS","OBSERVACIÓN DE SUBIDA", "CELULAR", "MARCA", "ASESOR", "NOMBRES",
            "APELLIDO PATERNO", "APELLIDO MATERNO", "CARRERA", "POSGRADO",
            "UNIVERSIDAD", "REGIÓN", "FECHA MEET", "HORA MEET","ARCHIVO ADJUNTO" , "EMPRESA CIERRE",
            "ESTADO LLAMADA", "ACUERDOS LLAMADA"
        ]
        tipos_campo = {
            "HISTORIAL OTRAS MARCAS": "texto",
            "CELULAR": "entero",
            "MARCA": "texto",
            "ASESOR": "combo",
            "NOMBRES": "texto",
            "APELLIDO PATERNO": "texto",
            "APELLIDO MATERNO": "texto",
            "CARRERA": "combo",
            "POSGRADO": "combo",
            "UNIVERSIDAD": "combo",
            "REGIÓN": "combo",
            "FECHA MEET": "fecha",
            "HORA MEET": "combo",
            "ARCHIVO ADJUNTO": "archivo",
            "EMPRESA CIERRE": "texto",
            "ESTADO LLAMADA": "combo",
            "ACUERDOS LLAMADA": "texto",
            "OBSERVACIÓN DE SUBIDA": "texto"

        }
        
        campos_no_editables = ["HISTORIAL OTRAS MARCAS","OBSERVACIÓN DE SUBIDA",  "CELULAR", "MARCA"]
        campos_llamada_deshabilitados_inicio = ["ESTADO LLAMADA", "ACUERDOS LLAMADA"]
        
        form_grid_frame = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        form_grid_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=10)
        
        for i, campo in enumerate(etiquetas):
            tk.Label(form_grid_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                    fg=COLOR_TEXTO).grid(row=i, column=0, sticky="e", padx=10, pady=5)

            tipo = tipos_campo.get(campo, "texto")

            if campo == "ACUERDOS LLAMADA":
                ent = tk.Text(form_grid_frame, height=4, width=50, wrap=tk.WORD, font=FUENTE)
                ent.grid(row=i, column=1, padx=10, pady=5, sticky="w")
                self.campos[campo] = ent 
            elif campo == "HISTORIAL OTRAS MARCAS":
                frame_text = tk.Frame(form_grid_frame, bg=COLOR_FONDO_SECUNDARIO)
                frame_text.grid(row=i, column=1, padx=10, pady=5, sticky="w")

                scrollbar = tk.Scrollbar(frame_text)
                scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

                texto_historial = tk.Text(
                    frame_text, height=5, width=60, wrap=tk.WORD, font=FUENTE,
                    yscrollcommand=scrollbar.set
                )
                texto_historial.pack(side=tk.LEFT, fill=tk.BOTH)

                scrollbar.config(command=texto_historial.yview)

                texto_historial.config(state="disabled")

                self.campos[campo] = texto_historial

            elif campo == "OBSERVACIÓN DE SUBIDA":
                frame_text = tk.Frame(form_grid_frame, bg=COLOR_FONDO_SECUNDARIO)
                frame_text.grid(row=i, column=1, padx=10, pady=5, sticky="w")

                scrollbar = tk.Scrollbar(frame_text)
                scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

                texto_obs = tk.Text(
                    frame_text, height=4, width=60, wrap=tk.WORD, font=FUENTE,
                    yscrollcommand=scrollbar.set
                )
                texto_obs.pack(side=tk.LEFT, fill=tk.BOTH)

                scrollbar.config(command=texto_obs.yview)

                texto_obs.config(state="disabled")
                self.campos[campo] = texto_obs

            
            elif campo == "ARCHIVO ADJUNTO":
                listbox_archivos = tk.Listbox(form_grid_frame, height=3, width=50, font=FUENTE)
                listbox_archivos.grid(row=i, column=1, padx=10, pady=5, sticky="w")

                btn_archivo = tk.Button(form_grid_frame, text="📎 Adjuntar archivo", font=FUENTE, bg=COLOR_BOTON,
                                        command=self.adjuntar_archivo)
                btn_archivo.grid(row=i, column=2, padx=5)

                listbox_archivos.bind("<Double-Button-1>", self.abrir_archivo_adjunto)
                self.campos[campo] = listbox_archivos


            else:
                ent = crear_campo_adaptativo(form_grid_frame, campo, tipo)
                ent.grid(row=i, column=1, padx=10, pady=5, sticky="w")

                if campo in campos_no_editables:
                    try:
                        ent.configure(state="disabled")
                    except:
                        pass
                elif campo in campos_llamada_deshabilitados_inicio:
                    try:
                        ent.configure(state="disabled")
                    except:
                        pass
                self.campos[campo] = ent

        parent.grid_rowconfigure(1, weight=1)
        parent.grid_columnconfigure(0, weight=1)



    def abrir_archivo_adjunto(self, event):
        lista = self.campos["ARCHIVO ADJUNTO"]
        seleccion = lista.curselection()
        if not seleccion:
            return
        nombre = lista.get(seleccion[0])
        ruta = f"\\\\192.168.1.150\\archivos_subidos\\{nombre}"
        try:
            os.startfile(ruta)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el archivo:\n{e}")

    def adjuntar_archivo(self):
        ruta_archivo = filedialog.askopenfilename(title="Selecciona un archivo a subir")
        if not ruta_archivo:
            return

        nombre_archivo = os.path.basename(ruta_archivo)
        destino = f"\\\\192.168.1.150\\archivos_subidos\\{nombre_archivo}"

        try:
            shutil.copy2(ruta_archivo, destino)

            # Agregar a la lista visual
            lista = self.campos["ARCHIVO ADJUNTO"]
            if nombre_archivo not in lista.get(0, tk.END):  # evitar duplicados visuales
                lista.insert(tk.END, nombre_archivo)

            # 🔐 Guardar en base de datos
            celular = self.current_celular
            marca = self.campos["MARCA"].get().strip()

            if not celular or not marca:
                messagebox.showerror("❌ Error", "Debe seleccionar un número antes de adjuntar archivos.")
                return

            # Obtener archivos anteriores
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()
            cursor.execute("SELECT archivo_subidos FROM subida_numeros WHERE celular = %s AND marca = %s", (celular, marca))
            resultado = cursor.fetchone()

            archivos_previos = resultado[0] if resultado and resultado[0] else ""
            archivos_lista = [a.strip() for a in archivos_previos.split(",") if a.strip()]

            if nombre_archivo not in archivos_lista:
                archivos_lista.append(nombre_archivo)
                nuevo_valor = ", ".join(archivos_lista)

                cursor.execute("UPDATE subida_numeros SET archivo_subidos = %s WHERE celular = %s AND marca = %s", (nuevo_valor, celular, marca))
                conn.commit()

            cursor.close()
            conn.close()

            messagebox.showinfo("✅ Archivo subido", f"Archivo copiado y registrado:\n{nombre_archivo}")

        except Exception as e:
            messagebox.showerror("❌ Error", f"No se pudo copiar el archivo:\n{e}")

   
    

    def crear_botones_accion(self, parent):
      

        frame_botones = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        frame_botones.grid(row=2, column=0, columnspan=2, pady=20)
        
        btn_llamar = tk.Button(frame_botones, text="📞 LLAMAR", command=self.habilitar_llamada,
                              bg=COLOR_BOTON_LLAMAR, fg="white", font=FUENTE_BOTON, 
                              width=15, height=2, relief=tk.RAISED, bd=3,
                              activebackground=COLOR_BOTON_LLAMAR_HOVER)
        btn_llamar.pack(side=tk.LEFT, padx=10)
        
        btn_guardar = tk.Button(frame_botones, text="💾 GUARDAR", command=self.guardar_llamada,
                               bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON, 
                               width=15, height=2, relief=tk.RAISED, bd=3,
                               activebackground=COLOR_BOTON_GUARDAR_HOVER)
        btn_guardar.pack(side=tk.LEFT, padx=10)

        btn_refrescar = tk.Button(frame_botones, text="🔄 REFRESCAR LISTA", command=self.refrescar_lista,
                             bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON,
                             width=20, height=2, relief=tk.RAISED, bd=3,
                             activebackground=COLOR_BOTON_REFRESCAR_HOVER)
        btn_refrescar.pack(side=tk.LEFT, padx=10)
        
        btn_llamar.bind("<Enter>", lambda e: btn_llamar.config(bg=COLOR_BOTON_LLAMAR_HOVER))
        btn_llamar.bind("<Leave>", lambda e: btn_llamar.config(bg=COLOR_BOTON_LLAMAR))
        btn_guardar.bind("<Enter>", lambda e: btn_guardar.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        btn_guardar.bind("<Leave>", lambda e: btn_guardar.config(bg=COLOR_BOTON_GUARDAR))
        btn_refrescar.bind("<Enter>", lambda e: btn_refrescar.config(bg=COLOR_BOTON_REFRESCAR_HOVER))
        btn_refrescar.bind("<Leave>", lambda e: btn_refrescar.config(bg=COLOR_BOTON_REFRESCAR))

    def crear_historial_llamadas(self, parent):
        tk.Label(parent, text="📚 HISTORIAL DE LLAMADAS", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=3, column=0, columnspan=2, pady=(30, 10))
        
        historial_frame, self.historial_listbox = crear_listbox_con_scroll(
            parent,
            height=8, 
            font=FUENTE_LISTA,
            bg=COLOR_LISTA, 
            fg=COLOR_TEXTO,
            selectbackground=COLOR_SELECCION
        )
        historial_frame.grid(row=4, column=0, columnspan=2, pady=10, sticky="ew", padx=10)

    def obtener_numeros(self):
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
                cursor.execute("SELECT celular, fecha_subida FROM subida_numeros WHERE marca = %s", (self.marca,))
                numeros_base = cursor.fetchall()
                cursor.close()

                numeros_disponibles = []
                for celular, fecha_subida in numeros_base:
                    cursor2 = conn.cursor(buffered=True)
                    cursor2.execute("SELECT fecha_meet, hora_meet FROM datos_llamadas WHERE celular = %s AND marca = %s", (celular, self.marca))
                    datos_llamada = cursor2.fetchone()
                    cursor2.close()

                    if not datos_llamada or not (datos_llamada[0] and datos_llamada[1]):
                        numeros_disponibles.append((celular, fecha_subida))

                return sorted(numeros_disponibles, key=lambda x: x[1], reverse=True)
        except Error as e:
            messagebox.showerror("Error", f"Error al obtener números: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_numeros(self):
        self.lista_numeros.delete(0, tk.END)
        numeros = self.obtener_numeros()
        
        if not numeros:
            self.lista_numeros.insert(tk.END, "No hay números disponibles")
            return
            
        for cel, fecha in numeros:
            self.lista_numeros.insert(tk.END, f"{cel} - {fecha}")

    def limpiar_campos_formulario(self):
        for campo_key in ["CELULAR", "MARCA", "HISTORIAL OTRAS MARCAS"]:
            if campo_key in self.campos:
                widget = self.campos[campo_key]
                widget.config(state="normal")
                if isinstance(widget, tk.Text):
                    widget.delete("1.0", tk.END)
                else:
                    widget.delete(0, tk.END)
                widget.config(state="disabled")


        for campo_key in ["ESTADO LLAMADA", "ACUERDOS LLAMADA"]:
            if campo_key in self.campos:
                widget = self.campos[campo_key]
                widget.config(state="normal")
                try:
                    if isinstance(widget, tk.Text):
                        widget.delete("1.0", tk.END)
                    else:
                        widget.delete(0, tk.END)
                except:
                    pass
                widget.config(state="disabled")

    
        campos_persistentes = [
            "ASESOR", "NOMBRES", "APELLIDO PATERNO", "APELLIDO MATERNO",
            "CARRERA", "POSGRADO", "UNIVERSIDAD", "REGIÓN",
            "FECHA MEET", "HORA MEET","ARCHIVO ADJUNTO" , "EMPRESA CIERRE"
        ]
        for campo_key in campos_persistentes:
            if campo_key in self.campos:
                self.campos[campo_key].delete(0, tk.END)
        
        self.historial_listbox.delete(0, tk.END)
        self.historial_listbox.insert(tk.END, "No hay llamadas registradas")
        
        self.ultimo_seleccionado = None
        self.current_celular = None

    def cargar_datos_numero(self, numero_seleccionado):
        if self.cargando_datos:
            return

        self.cargando_datos = True
        self.limpiar_campos_formulario()

        conn = None
        try:
            if "No hay números" in numero_seleccionado:
                return

            celular = numero_seleccionado.split(" - ")[0]
            self.current_celular = celular

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor(buffered=True)

                cursor.execute("""
                    SELECT celular, marca, procedencia, fecha_subida, nombres, apellido_paterno, 
                        apellido_materno, carrera, posgrado, universidad, observaciones_subida, archivo_subidos
                    FROM subida_numeros 
                    WHERE celular = %s AND marca = %s
                """, (celular, self.marca))

                datos_subida = cursor.fetchone()

                if not datos_subida:
                    messagebox.showerror("Error", "No se encontraron datos de subida para este número.")
                    self.limpiar_campos_formulario()
                    return

                cel, marca, proc, fecha, nombres, ap_pat, ap_mat, carrera, posgrado, universidad, observacion, archivo = datos_subida

                self.campos["CELULAR"].config(state="normal")
                self.campos["CELULAR"].insert(0, cel)
                self.campos["CELULAR"].config(state="disabled")

                self.campos["MARCA"].config(state="normal")
                self.campos["MARCA"].insert(0, marca)
                self.campos["MARCA"].config(state="disabled")

                self.campos["OBSERVACIÓN DE SUBIDA"].config(state="normal")
                self.campos["OBSERVACIÓN DE SUBIDA"].delete("1.0", tk.END)
                self.campos["OBSERVACIÓN DE SUBIDA"].insert("1.0", observacion or "")
                self.campos["OBSERVACIÓN DE SUBIDA"].config(state="disabled")

                lista_archivos = self.campos["ARCHIVO ADJUNTO"]
                if isinstance(lista_archivos, tk.Listbox):
                    lista_archivos.delete(0, tk.END)
                    if archivo:
                        for nombre in archivo.split(","):
                            lista_archivos.insert(tk.END, nombre.strip())

                cursor.execute("""
                    SELECT celular, marca, asesor, nombres, apellido_paterno, apellido_materno, carrera, posgrado, universidad, region, fecha_meet, hora_meet, empresa_cierre 
                    FROM datos_llamadas 
                    WHERE celular = %s AND marca = %s
                """, (celular, self.marca))
                datos_llamada = cursor.fetchone()

                if datos_llamada:
                    cel_dl, marca_dl, asesor_dl, nombres_dl, ap_pat_dl, ap_mat_dl, carrera_dl, posgrado_dl, universidad_dl, region_dl, fecha_meet_dl, hora_meet_dl, empresa_cierre_dl = datos_llamada

                    campos_a_cargar = {
                        "ASESOR": asesor_dl,
                        "NOMBRES": nombres_dl,
                        "APELLIDO PATERNO": ap_pat_dl,
                        "APELLIDO MATERNO": ap_mat_dl,
                        "CARRERA": carrera_dl,
                        "POSGRADO": posgrado_dl,
                        "UNIVERSIDAD": universidad_dl,
                        "REGIÓN": region_dl,
                        "FECHA MEET": fecha_meet_dl,
                        "HORA MEET": hora_meet_dl,
                        "EMPRESA CIERRE": empresa_cierre_dl
                    }
                else:
                    campos_a_cargar = {
                        "ASESOR": "",
                        "NOMBRES": nombres,
                        "APELLIDO PATERNO": ap_pat,
                        "APELLIDO MATERNO": ap_mat,
                        "CARRERA": carrera,
                        "POSGRADO": posgrado,
                        "UNIVERSIDAD": universidad,
                        "REGIÓN": "",
                        "FECHA MEET": "",
                        "HORA MEET": "",
                        "EMPRESA CIERRE": ""
                    }

                for etiqueta, valor in campos_a_cargar.items():
                    if etiqueta in self.campos:
                        widget = self.campos[etiqueta]
                        if isinstance(widget, tk.Text):
                            widget.delete("1.0", tk.END)
                            widget.insert("1.0", valor)
                        elif hasattr(widget, 'set'):  # para Combobox
                            widget.set(valor)
                        else:
                            widget.delete(0, tk.END)
                            widget.insert(0, valor)


                
                cursor.execute("SELECT marca, fecha_subida FROM subida_numeros WHERE celular = %s AND marca != %s", (celular, self.marca))
                otras_marcas = cursor.fetchall()

                historial_otras = "Nunca contactado por otras marcas"
                historial_list = []

                for marca_otra, fecha_subida in otras_marcas:
                    # Buscar si hay datos en datos_llamadas para esa marca
                    cursor.execute("""
                        SELECT fecha_meet, hora_meet, entro_meet 
                        FROM datos_llamadas 
                        WHERE celular = %s AND marca = %s
                    """, (celular, marca_otra))
                    datos_extra = cursor.fetchone()

                    if datos_extra:
                        fecha_meet, hora_meet, ingreso = datos_extra
                        ingreso_txt = "Sí ingresó" if ingreso and ingreso.upper() in ("SI", "SÍ") else "No ingresó"
                        historial_list.append(f"{marca_otra} ({fecha_subida}) - MEET: {fecha_meet or 'N/A'} {hora_meet or 'N/A'} - {ingreso_txt}")
                    else:
                        historial_list.append(f"{marca_otra} ({fecha_subida}) - Sin datos Meet")

                if historial_list:
                    historial_otras = "\n".join(historial_list)


                self.campos["HISTORIAL OTRAS MARCAS"].config(state="normal")
                self.campos["HISTORIAL OTRAS MARCAS"].delete("1.0", tk.END)
                self.campos["HISTORIAL OTRAS MARCAS"].insert("1.0", historial_otras)
                self.campos["HISTORIAL OTRAS MARCAS"].config(state="disabled")

                self.cargar_historial_llamadas(celular)

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
            self.limpiar_campos_formulario()
        finally:
            if conn and conn.is_connected():
                conn.close()
            self.cargando_datos = False


    def cargar_historial_llamadas(self, celular):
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
                cursor.execute("SELECT fecha_llamada, hora_llamada, estado, acuerdos, asesor FROM historial_llamadas WHERE celular = %s AND marca = %s ORDER BY fecha_llamada DESC, hora_llamada DESC", (celular, self.marca))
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

    def habilitar_llamada(self):
        if not self.current_celular:
            messagebox.showwarning("Advertencia", "Debe seleccionar un número de la lista para iniciar una llamada.")
            return

        # Habilitar "ESTADO LLAMADA"
        estado_widget = self.campos["ESTADO LLAMADA"]
        try:
            estado_widget.configure(state="normal")
        except:
            pass  # Para Combobox si no acepta 'configure'

        # Habilitar "ACUERDOS LLAMADA"
        acuerdos_widget = self.campos["ACUERDOS LLAMADA"]
        if isinstance(acuerdos_widget, tk.Text):
            acuerdos_widget.configure(state="normal")
        else:
            try:
                acuerdos_widget.configure(state="normal")
            except:
                pass

        messagebox.showinfo("📞 Llamada", "Ahora puede completar el estado y acuerdos de la llamada.")

   
    def guardar_llamada(self):
        conn = None
        try:
            if not self.current_celular:
                messagebox.showwarning("Advertencia", "Debe seleccionar un número de la lista para guardar la llamada.")
                return
                
            celular = self.current_celular
            marca = self.campos["MARCA"].get()

            estado = self.campos["ESTADO LLAMADA"].get().strip()
            acuerdos = self.campos["ACUERDOS LLAMADA"].get("1.0", tk.END).strip()
            asesor = self.campos["ASESOR"].get().strip()

            if not estado or not acuerdos:
                messagebox.showerror("❌ Error", "Debe ingresar el estado y acuerdos de la llamada.")
                return

            fecha_llamada = obtener_fecha_actual()
            hora_llamada = obtener_hora_actual()

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor(buffered=True)

                cursor.execute("INSERT INTO historial_llamadas (celular, marca, fecha_llamada, hora_llamada, estado, acuerdos, asesor) VALUES (%s, %s, %s, %s, %s, %s, %s)", (celular, marca, fecha_llamada, hora_llamada, estado, acuerdos, asesor))

                params_for_datos_llamadas = (
                    self.campos["ASESOR"].get().strip(),
                    self.campos["NOMBRES"].get().strip(),
                    self.campos["APELLIDO PATERNO"].get().strip(),
                    self.campos["APELLIDO MATERNO"].get().strip(),
                    self.campos["CARRERA"].get().strip(),
                    self.campos["POSGRADO"].get().strip(),
                    self.campos["UNIVERSIDAD"].get().strip(),
                    self.campos["REGIÓN"].get().strip(), 
                    self.campos["FECHA MEET"].get().strip(),
                    self.campos["HORA MEET"].get().strip(),
                    self.campos["EMPRESA CIERRE"].get().strip(),
                    celular,
                    marca
                )
                
                cursor.execute("""UPDATE datos_llamadas SET 
                                    asesor = %s, 
                                    nombres = %s, 
                                    apellido_paterno = %s, 
                                    apellido_materno = %s, 
                                    carrera = %s, 
                                    posgrado = %s, 
                                    universidad = %s, 
                                    region = %s, 
                                    fecha_meet = %s, 
                                    hora_meet = %s, 
                                    empresa_cierre = %s
                                WHERE celular = %s AND marca = %s""",
                                params_for_datos_llamadas)
                
                if cursor.rowcount == 0:
                    insert_params = (
                        celular, marca, 
                        self.campos["ASESOR"].get().strip(),
                        self.campos["NOMBRES"].get().strip(),
                        self.campos["APELLIDO PATERNO"].get().strip(),
                        self.campos["APELLIDO MATERNO"].get().strip(),
                        self.campos["CARRERA"].get().strip(),
                        self.campos["POSGRADO"].get().strip(),
                        self.campos["UNIVERSIDAD"].get().strip(),
                        self.campos["REGIÓN"].get().strip(), 
                        self.campos["FECHA MEET"].get().strip(),
                        self.campos["HORA MEET"].get().strip(),
                        self.campos["EMPRESA CIERRE"].get().strip()
                    )
                    cursor.execute("SELECT COUNT(*) FROM datos_llamadas WHERE celular = %s AND marca = %s", (celular, marca))
                    existe = cursor.fetchone()[0]

                    if existe == 0:
                        cursor.execute("""INSERT INTO datos_llamadas 
                            (celular, marca, asesor, nombres, apellido_paterno, apellido_materno, 
                            carrera, posgrado, universidad, region, fecha_meet, hora_meet, empresa_cierre) 
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""", insert_params)


                conn.commit()

                if self.campos["FECHA MEET"].get().strip() and self.campos["HORA MEET"].get().strip():
                    for i in range(self.lista_numeros.size()):
                        item = self.lista_numeros.get(i)
                        if item.startswith(celular):
                            self.lista_numeros.delete(i)
                            break
                    messagebox.showinfo("✅ Guardado", "Llamada registrada exitosamente. El número ha sido removido de la lista activa.")
                    self.limpiar_campos_formulario()
                else:
                    messagebox.showinfo("✅ Guardado", "Llamada registrada exitosamente.")
                    for campo in ["ESTADO LLAMADA", "ACUERDOS LLAMADA"]:
                        widget = self.campos[campo]
                        widget.config(state="normal")
                        try:
                            if isinstance(widget, tk.Text):
                                widget.delete("1.0", tk.END)
                            else:
                                widget.delete(0, tk.END)
                        except:
                            pass
                        widget.config(state="disabled")

                    

                self.cargar_historial_llamadas(celular)

        except Error as e:
            messagebox.showerror("❌ Error", f"Error al guardar llamada: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def refrescar_lista(self):
        self.limpiar_campos_formulario()
        self.cargar_numeros()
        messagebox.showinfo("🔄 Refrescar", "Lista de números actualizada y formulario limpiado.")

    def cerrar_ventana(self):
        self.ventana.grab_release()
        self.ventana.destroy()
