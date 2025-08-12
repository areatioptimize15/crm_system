from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import validar_seleccion_listbox, obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll
from campo_adaptativo import crear_campo_adaptativo

def abrir_modulo_confirmar_meets(ventana_principal):
    ModuloConfirmarMeets(ventana_principal)

class ModuloConfirmarMeets:
    
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None
        
        cerrar_todas_ventanas_secundarias(ventana_principal)
        
        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Confirmar Meets")
        self.ventana.attributes('-fullscreen', True)
        self.ventana.configure(bg=COLOR_FONDO)
        
        self.ventana.transient(ventana_principal)
        self.ventana.grab_set()
        
        self.canvas = tk.Canvas(self.ventana, bg=COLOR_FONDO, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        
        scrollbar = tk.Scrollbar(self.ventana, orient="vertical", command=self.canvas.yview,
                                bg=COLOR_FONDO, troughcolor=COLOR_FONDO,
                                activebackground=COLOR_BOTON_HOVER)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.scrollable_frame = tk.Frame(self.canvas, bg=COLOR_FONDO)
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")

        self.campos = {}
        self.lista_registros = None
        self.historial_listbox = None
        
        self.crear_interfaz()
        self.cargar_registros()
        def _on_mousewheel(event):
            if self.canvas.winfo_exists():
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self.scrollable_frame.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", _on_mousewheel))
        self.scrollable_frame.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def buscar_por_numero(self):
        texto = self.entry_busqueda.get().strip().lower()

        self.lista_registros.delete(0, tk.END)
        registros = self.obtener_registros_pendientes()

        if not texto:
            # Si no se escribió nada, recarga todo
            for registro in registros:
                celular, marca, fecha, hora, nombres, ap_pat, ap_mat = registro[:7]
                nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
                display_text = f"{celular} - {nombre_completo} - {fecha} {hora} - {marca}"
                self.lista_registros.insert(tk.END, display_text)
            return

        # Filtra registros que contengan el texto en algún campo relevante
        encontrados = []
        for registro in registros:
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = registro[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".lower()
            if (texto in str(celular).lower() or
                texto in nombres.lower() or
                texto in ap_pat.lower() or
                texto in ap_mat.lower() or
                texto in nombre_completo):
                encontrados.append(registro)

        if not encontrados:
            self.lista_registros.insert(tk.END, f"No se encontró: {texto}")
            return

        for registro in encontrados:
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = registro[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{celular} - {nombre_completo} - {fecha} {hora} - {marca}"
            self.lista_registros.insert(tk.END, display_text)



    def crear_interfaz(self):
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15)
        
        tk.Label(titulo_frame, text="🔗 MÓDULO CONFIRMAR MEETS", font=FUENTE_TITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Envío de Links y Confirmación de Reuniones", font=FUENTE_SUBTITULO, 
                bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        frame_principal = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_principal.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Frame izquierdo - Lista de registros
        frame_izq = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_izq.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10), pady=10)

        tk.Label(frame_izq, text="📅 MEETS PROGRAMADOS", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=15)
        # Campo de búsqueda por número
        busqueda_frame = tk.Frame(frame_izq, bg=COLOR_FONDO_SECUNDARIO)
        busqueda_frame.pack(pady=(0, 10))

        self.entry_busqueda = tk.Entry(busqueda_frame, font=FUENTE, width=25)
        self.entry_busqueda.pack(side=tk.LEFT, padx=(10, 5))

        btn_buscar = tk.Button(busqueda_frame, text="🔍 Buscar", font=FUENTE,
                            bg=COLOR_BOTON_GUARDAR, fg="white", relief=tk.RAISED, bd=2,
                            command=self.buscar_por_numero)
        btn_buscar.pack(side=tk.LEFT)


        lista_frame, self.lista_registros = crear_listbox_con_scroll(
            frame_izq, 
            font=FUENTE_LISTA, 
            width=50, 
            height=28,
            bg=COLOR_LISTA, 
            fg=COLOR_TEXTO, 
            selectbackground=COLOR_SELECCION,
            selectforeground="white",
            activestyle="dotbox"
        )
        lista_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        
        self.lista_registros.bind("<<ListboxSelect>>", self.on_select_registro)

        # Frame derecho - Formulario
        frame_der = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_der.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=10)

        tk.Label(frame_der, text="📝 INFORMACIÓN DEL MEET", font=FUENTE_SUBTITULO,
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, columnspan=2, pady=20)

        self.crear_campos_formulario(frame_der)
        self.crear_botones_accion(frame_der)
        self.crear_historial_llamadas(frame_der)

        # Botón regresar
        btn_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        btn_frame.pack(pady=20)
        
        btn_regresar = tk.Button(btn_frame, text="🔙 Regresar al Menú Principal", 
                                command=self.cerrar_ventana, bg=COLOR_BOTON_SALIR, fg="white", 
                                font=FUENTE_BOTON, width=30, height=2, relief=tk.RAISED, bd=3,
                                activebackground=COLOR_BOTON_SALIR_HOVER)
        btn_regresar.pack()
        
        btn_regresar.bind("<Enter>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_regresar.bind("<Leave>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR))

    def crear_campos_formulario(self, parent):
        etiquetas = [
            "CELULAR", "MARCA", "FECHA MEET", "HORA MEET", "NOMBRES",
            "APELLIDO PATERNO", "APELLIDO MATERNO", "CARRERA", "POSGRADO",
            "UNIVERSIDAD", "LINK DEL MEET", "ENTRÓ AL MEET?"
        ]

        tipos = {
            "CELULAR": "entero",
            "MARCA": "fijo",
            "FECHA MEET": "fecha",
            "HORA MEET": "combo",
            "NOMBRES": "texto",
            "APELLIDO PATERNO": "texto",
            "APELLIDO MATERNO": "texto",
            "CARRERA": "combo",
            "POSGRADO": "combo",
            "UNIVERSIDAD": "combo",
            "LINK DEL MEET":"texto",
            "ENTRÓ AL MEET": "fijo"
        }

        campos_bloqueados = ["CELULAR", "MARCA"]

        form_grid_frame = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        form_grid_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=10)

        for i, campo in enumerate(etiquetas):
            tk.Label(form_grid_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, 
                    fg=COLOR_TEXTO).grid(row=i, column=0, sticky="e", padx=10, pady=5)

            if campo == "ENTRÓ AL MEET?":
                cb = ttk.Combobox(form_grid_frame, values=["PENDIENTE", "NO", "SI"], 
                                font=FUENTE, width=47, state="readonly")
                cb.set("PENDIENTE")
                cb.grid(row=i, column=1, padx=10, pady=5, sticky="w")
                self.campos[campo] = cb

            elif campo in tipos:
                tipo = tipos[campo]
                if tipo in ["combo", "fecha", "hora"]:
                    widget = crear_campo_adaptativo(form_grid_frame, campo, tipo)
                    widget.grid(row=i, column=1, padx=10, pady=5, sticky="w")
                    self.campos[campo] = widget
                else:
                    ent = tk.Entry(form_grid_frame, font=FUENTE, width=50,
                                bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO,
                                insertbackground=COLOR_TEXTO)
                    ent.grid(row=i, column=1, padx=10, pady=5, sticky="w")

                    if campo in campos_bloqueados:
                        ent.config(state="disabled", disabledbackground=COLOR_ENTRADA_DESHABILITADA,
                                disabledforeground=COLOR_TEXTO_SECUNDARIO)

                    self.campos[campo] = ent

        parent.grid_rowconfigure(1, weight=1)
        parent.grid_columnconfigure(0, weight=1)

    def crear_botones_accion(self, parent):
        frame_botones = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        frame_botones.grid(row=2, column=0, columnspan=2, pady=20)
        
        btn_guardar = tk.Button(frame_botones, text="💾 GUARDAR CAMBIOS", command=self.guardar_cambios,
                               bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON, 
                               width=20, height=2, relief=tk.RAISED, bd=3,
                               activebackground=COLOR_BOTON_GUARDAR_HOVER)
        btn_guardar.pack(side=tk.LEFT, padx=10)

        btn_refrescar = tk.Button(frame_botones, text="🔄 REFRESCAR LISTA", command=self.refrescar_lista,
                                 bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON,
                                 width=20, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_REFRESCAR_HOVER)
        btn_refrescar.pack(side=tk.LEFT, padx=10)
        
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

    def obtener_registros_pendientes(self):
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
                
                # Obtener registros con fecha y hora de meet programados
                cursor.execute("""
                    SELECT celular, marca, fecha_meet, hora_meet, nombres, apellido_paterno, apellido_materno,
                           carrera, posgrado, universidad, 
                           COALESCE(link_meet, '') as link_meet,
                           COALESCE(entro_meet, 'PENDIENTE') as entro_meet
                    FROM datos_llamadas 
                    WHERE fecha_meet IS NOT NULL AND fecha_meet != '' 
                    AND hora_meet IS NOT NULL AND hora_meet != ''
                    AND (entro_meet IS NULL OR entro_meet != 'SI')
                    ORDER BY fecha_meet ASC, hora_meet ASC
                """)
                
                return cursor.fetchall()
                
        except Error as e:
            messagebox.showerror("Error", f"Error al obtener registros: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_registros(self):
        self.lista_registros.delete(0, tk.END)
        registros = self.obtener_registros_pendientes()
        
        if not registros:
            self.lista_registros.insert(tk.END, "No hay meets programados pendientes")
            return
            
        for registro in registros:
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = registro[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{celular} - {nombre_completo} - {fecha} {hora} - {marca}"
            self.lista_registros.insert(tk.END, display_text)

    def on_select_registro(self, event):
        if self.cargando_datos:
            return
            
        try:
            seleccion = self.lista_registros.curselection()
            if not seleccion:
                return
                
            indice_actual = seleccion[0]
            registro_actual = self.lista_registros.get(indice_actual)
            
            if self.ultimo_seleccionado == registro_actual:
                return
                
            self.ultimo_seleccionado = registro_actual
            self.cargar_datos_registro(registro_actual)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error en selección: {e}")

    def limpiar_campos_formulario(self):
        for campo_key, campo_widget in self.campos.items():
            if campo_key in ["CELULAR", "MARCA"]:
                campo_widget.config(state="normal")
                campo_widget.delete(0, tk.END)
                campo_widget.config(state="disabled")
            elif campo_key == "ENTRÓ AL MEET?":
                campo_widget.set("PENDIENTE")
            else:
                campo_widget.delete(0, tk.END)
        
        self.historial_listbox.delete(0, tk.END)
        self.historial_listbox.insert(tk.END, "No hay llamadas registradas")
        
        self.ultimo_seleccionado = None
        self.current_celular = None
        self.current_marca = None

    def cargar_datos_registro(self, registro_seleccionado):
        if self.cargando_datos:
            return
            
        self.cargando_datos = True
        self.limpiar_campos_formulario()
        
        conn = None
        try:
            if "No hay meets" in registro_seleccionado:
                return
                
            # Extraer celular del registro seleccionado
            partes = registro_seleccionado.split(" - ")
            if len(partes) >= 4:
                celular = partes[0].strip()
                marca = partes[-1].strip()
                self.current_celular = celular
                self.current_marca = marca
            else:
                messagebox.showerror("Error", "No se pudo extraer correctamente celular y marca.")
                return

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor(buffered=True)

                # Obtener datos completos del registro
                cursor.execute("""
                    SELECT celular, marca, fecha_meet, hora_meet, nombres, apellido_paterno, apellido_materno,
                           carrera, posgrado, universidad,
                           COALESCE(link_meet, '') as link_meet,
                           COALESCE(entro_meet, 'PENDIENTE') as entro_meet
                    FROM datos_llamadas 
                        WHERE celular = %s AND marca = %s AND fecha_meet IS NOT NULL AND fecha_meet != '' 
                    AND hora_meet IS NOT NULL AND hora_meet != ''
                """, (celular,marca))
                
                datos = cursor.fetchone()
                
                if not datos:
                    messagebox.showerror("Error", "No se encontraron datos para este registro.")
                    self.limpiar_campos_formulario()
                    return

                celular, marca, fecha_meet, hora_meet, nombres, ap_pat, ap_mat, carrera, posgrado, universidad, link_meet, entro_meet = datos
                self.current_marca = marca

                # Cargar datos en los campos
                campos_datos = {
                    "CELULAR": celular,
                    "MARCA": marca,
                    "FECHA MEET": fecha_meet,
                    "HORA MEET": hora_meet,
                    "NOMBRES": nombres,
                    "APELLIDO PATERNO": ap_pat,
                    "APELLIDO MATERNO": ap_mat,
                    "CARRERA": carrera,
                    "POSGRADO": posgrado,
                    "UNIVERSIDAD": universidad,
                    "LINK DEL MEET": link_meet,
                    "ENTRÓ AL MEET?": entro_meet
                }
                for campo_key, valor in campos_datos.items():
                    if campo_key in self.campos:
                        if campo_key == "ENTRÓ AL MEET?":
                            self.campos[campo_key].set(valor if valor else "PENDIENTE")
                        
                        elif isinstance(self.campos[campo_key], ttk.Combobox):
                            widget = self.campos[campo_key]
                            opciones = list(widget["values"])
                            if valor not in opciones and valor:
                                opciones.append(valor)
                                widget["values"] = opciones
                            widget.set(valor)
                        
                        elif campo_key in ["CELULAR", "MARCA"]:  # 🔧 Este bloque era el que faltaba
                            entry = self.campos[campo_key]
                            entry.config(state="normal")
                            entry.delete(0, tk.END)
                            if valor:
                                entry.insert(0, valor.strip())
                            entry.config(state="disabled")

                        else:
                            self.campos[campo_key].delete(0, tk.END)
                            if valor:
                                self.campos[campo_key].insert(0, valor)


                    
                # Cargar historial de llamadas
                self.cargar_historial_llamadas(celular, marca)

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
            self.limpiar_campos_formulario()
        finally:
            if conn and conn.is_connected():
                conn.close()
            self.cargando_datos = False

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

    def guardar_cambios(self):
        conn = None
        try:
            if not self.current_celular or not self.current_marca:
                messagebox.showwarning("Advertencia", "Debe seleccionar un registro de la lista.")
                return

            # Obtener valores de los campos
            datos_actualizados = {}
            for campo_key, campo_widget in self.campos.items():
                if campo_key not in ["CELULAR", "MARCA"]:
                    if campo_key == "ENTRÓ AL MEET?":
                        datos_actualizados[campo_key] = campo_widget.get()
                    else:
                        datos_actualizados[campo_key] = campo_widget.get().strip()

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            if conn.is_connected():
                cursor = conn.cursor(buffered=True)

                # Actualizar datos_llamadas
                cursor.execute("""
                    UPDATE datos_llamadas SET 
                        fecha_meet = %s, hora_meet = %s, nombres = %s, apellido_paterno = %s, 
                        apellido_materno = %s, carrera = %s, posgrado = %s, universidad = %s,
                        link_meet = %s, entro_meet = %s
                    WHERE celular = %s AND marca = %s
                """, (
                    datos_actualizados["FECHA MEET"],
                    datos_actualizados["HORA MEET"],
                    datos_actualizados["NOMBRES"],
                    datos_actualizados["APELLIDO PATERNO"],
                    datos_actualizados["APELLIDO MATERNO"],
                    datos_actualizados["CARRERA"],
                    datos_actualizados["POSGRADO"],
                    datos_actualizados["UNIVERSIDAD"],
                    datos_actualizados["LINK DEL MEET"],
                    datos_actualizados["ENTRÓ AL MEET?"],
                    self.current_celular,
                    self.current_marca
                ))

                conn.commit()

                # Si marcó como "SI" en entró al meet, remover de la lista
                if datos_actualizados["ENTRÓ AL MEET?"] == "SI":
                    messagebox.showinfo("✅ Guardado", "Cambios guardados exitosamente. El registro ha sido confirmado y removido de la lista.")
                    self.refrescar_lista()
                else:
                    messagebox.showinfo("✅ Guardado", "Cambios guardados exitosamente.")

        except Error as e:
            messagebox.showerror("❌ Error", f"Error al guardar cambios: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
    def refrescar_lista(self):
        # Limpia completamente todos los campos
        self.limpiar_campos_formulario()
        self.entry_busqueda.delete(0, tk.END)  # Limpia el campo de búsqueda también
        self.lista_registros.delete(0, tk.END)  # Limpia lista anterior

        # Recarga todos los registros desde cero
        registros = self.obtener_registros_pendientes()

        if not registros:
            self.lista_registros.insert(tk.END, "No hay meets programados pendientes")
            return

        for registro in registros:
            celular, marca, fecha, hora, nombres, ap_pat, ap_mat = registro[:7]
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{celular} - {nombre_completo} - {fecha} {hora} - {marca}"
            self.lista_registros.insert(tk.END, display_text)

        self.ultimo_seleccionado = None
        self.current_celular = None
        self.current_marca = None

        messagebox.showinfo("🔄 Refrescar", "Formulario limpiado y lista recargada correctamente.")

    

    def cerrar_ventana(self):
        self.ventana.grab_release()
        self.ventana.destroy()
