from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import obtener_fecha_actual, obtener_hora_actual, cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll


def abrir_modulo_venta_cerrada(ventana_principal):
    ModuloVentaCerrada(ventana_principal)
    
class ModuloVentaCerrada:
    def __init__(self, ventana_principal):
        self.ultimo_seleccionado = None
        self.cargando_datos = False
        self.current_celular = None
        self.current_marca = None

        cerrar_todas_ventanas_secundarias(ventana_principal)

        # VERIFICAR Y CREAR/ACTUALIZAR TABLAS NECESARIAS
        self.verificar_tabla_datos_llamadas()

        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Venta Cerrada")
        self.ventana.attributes('-fullscreen', True)
        self.ventana.configure(bg=COLOR_FONDO)

        self.ventana.transient(ventana_principal)
        self.ventana.grab_set()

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
        def _on_mousewheel(event):
            try:
                if self.canvas.winfo_exists() and self.ventana.winfo_exists():
                    self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except (tk.TclError, AttributeError):
                pass
        self.canvas.bind_all("<MouseWheel>", _on_mousewheel)
        self._mousewheel_handler = _on_mousewheel
        self.campos = {}
        self.lista_numeros = None

        self.crear_interfaz()
        self.cargar_numeros()

    def verificar_tabla_datos_llamadas(self):
        """Verificar que la tabla datos_llamadas tenga las columnas necesarias para el módulo de Venta Cerrada."""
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

                # Obtener información de columnas existentes
                cursor.execute("""
                    SELECT COLUMN_NAME 
                    FROM INFORMATION_SCHEMA.COLUMNS 
                    WHERE TABLE_SCHEMA = 'crm' AND TABLE_NAME = 'datos_llamadas'
                """)
                columnas_existentes = [col[0] for col in cursor.fetchall()]

                # Define all columns expected in datos_llamadas for this module
                columnas_requeridas = [
                    'celular', 'marca', 'nombres', 'apellido_paterno', 'apellido_materno',
                    'carrera', 'posgrado', 'universidad',
                    'fecha_venta_cerrada', 'link_contrato_con_firma',
                    'servicio_final', 'tema_final', 'observaciones_finales', 'precio_final',
                    'dni', 'grabacion_cita_especialista', 'direccion'
                ]

                missing_columns = [col for col in columnas_requeridas if col not in columnas_existentes]

                if missing_columns:
                    print(f"🔧 Añadiendo columnas faltantes a datos_llamadas: {', '.join(missing_columns)}...")
                    for col in missing_columns:
                        # All new columns are TEXT type
                        cursor.execute(f"ALTER TABLE datos_llamadas ADD COLUMN {col} TEXT")
                    conn.commit()
                    print("✅ Columnas añadidas a datos_llamadas correctamente.")
                else:
                    print("✅ TABLA datos_llamadas YA EXISTE CON ESTRUCTURA CORRECTA para venta cerrada.")

        except Error as e:
            print(f"⚠️ Advertencia: Error de conexión a MariaDB: {e}. Por favor, asegúrese de que MariaDB esté funcionando y las credenciales sean correctas.")
        except Exception as e:
            print(f"❌ ERROR AL VERIFICAR TABLA datos_llamadas: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def crear_interfaz(self):
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)

        tk.Label(titulo_frame, text="🎉 MÓDULO VENTA CERRADA", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Gestión de Clientes con Venta Exitosa", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))
        frame_principal = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_principal.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        frame_principal.grid_rowconfigure(0, weight=1)
        frame_principal.grid_columnconfigure(0, weight=0, minsize=400)
        frame_principal.grid_columnconfigure(1, weight=1)
        frame_izq = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=10, ipadx=10)
        tk.Label(frame_izq, text="📋 CLIENTES CON VENTA CERRADA", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=15)
        lista_frame, self.lista_numeros = crear_listbox_con_scroll(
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

        self.lista_numeros.bind("<<ListboxSelect>>", self.on_select_numero)
        frame_der = tk.Frame(frame_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        frame_der.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=10)
        frame_der.grid_rowconfigure(1, weight=1)
        frame_der.grid_columnconfigure(0, weight=1)
        tk.Label(frame_der, text="📝 DETALLES DE VENTA CERRADA", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, pady=20)
        self.crear_formulario_venta(frame_der)
        frame_inferior = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        frame_inferior.pack(fill=tk.X, pady=20)
        frame_botones = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        frame_botones.pack(pady=10)

        btn_guardar = tk.Button(frame_botones, text="💾 GUARDAR CAMBIOS", command=self.guardar_venta,
                                 bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON,
                                 width=25, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_GUARDAR_HOVER)
        btn_guardar.pack(side=tk.LEFT, padx=15)
        btn_refrescar = tk.Button(frame_botones, text="🔄 REFRESCAR LISTA", command=self.refrescar_lista,
                                     bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON,
                                     width=20, height=2, relief=tk.RAISED, bd=3,
                                     activebackground=COLOR_BOTON_REFRESCAR_HOVER)
        btn_refrescar.pack(side=tk.LEFT, padx=15)

        for btn, color, hover_color in [
            (btn_guardar, COLOR_BOTON_GUARDAR, COLOR_BOTON_GUARDAR_HOVER),
            (btn_refrescar, COLOR_BOTON_REFRESCAR, COLOR_BOTON_REFRESCAR_HOVER)
        ]:
            btn.bind("<Enter>", lambda e, b=btn, hc=hover_color: b.config(bg=hc))
            btn.bind("<Leave>", lambda e, b=btn, nc=color: b.config(bg=nc))

        btn_frame_regresar = tk.Frame(frame_inferior, bg=COLOR_FONDO)
        btn_frame_regresar.pack(pady=15)

        btn_regresar = tk.Button(btn_frame_regresar, text="🔙 Regresar al Menú Principal",
                                 command=self.cerrar_ventana, bg=COLOR_BOTON_SALIR, fg="white",
                                 font=FUENTE_BOTON, width=30, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_SALIR_HOVER)
        btn_regresar.pack()

        btn_regresar.bind("<Enter>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_regresar.bind("<Leave>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR))

    def crear_formulario_venta(self, parent):
        form_frame = tk.Frame(parent, bg=COLOR_FONDO_SECUNDARIO)
        form_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)

        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)
        form_frame.grid_columnconfigure(1, weight=1)

        tk.Label(form_frame, text="📋 INFORMACIÓN DE VENTA CERRADA", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, columnspan=2, pady=(0, 10))

        # Todos los campos son editables
        campos_venta = [
            ("FECHA DE VENTA CERRADA", "entry"),
            ("LINK DE CONTRATO CON FIRMA", "entry"),
            ("CELULAR", "entry"),
            ("MARCA", "entry"),
            ("NOMBRES", "entry"),
            ("APELLIDO PATERNO", "entry"),
            ("APELLIDO MATERNO", "entry"),
            ("CARRERA", "entry"),
            ("MAESTRIA // DOCTORADO", "entry"), # Mapea a 'posgrado'
            ("UNIVERSIDAD", "entry"),
            ("SERVICIO", "entry"), # Nuevo campo
            ("TEMA FINAL", "entry"), # Nuevo campo
            ("OBSERVACIONES FINALES", "text"), # Nuevo campo
            ("PRECIO FINAL", "entry"), # Nuevo campo
            ("DNI", "entry"), # Nuevo campo
            ("GRABACIÓN CITA CON ESPECIALISTA", "entry"), # Nuevo campo
            ("DIRECCION", "entry") # Nuevo campo
        ]

        row = 1
        for campo, tipo in campos_venta:
            tk.Label(form_frame, text=campo, font=FUENTE, bg=COLOR_FONDO_SECUNDARIO,
                     fg=COLOR_TEXTO, anchor="w").grid(row=row, column=0, sticky="nw" if tipo == "text" else "w",
                                                         padx=(10, 20), pady=6)

            if tipo == "text":
                widget = tk.Text(form_frame, font=FUENTE, height=4, bg=COLOR_ENTRADA_NORMAL,
                                 fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO, wrap=tk.WORD)
            else: # entry
                widget = tk.Entry(form_frame, font=FUENTE, bg=COLOR_ENTRADA_NORMAL,
                                 fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)

            widget.grid(row=row, column=1, sticky="ew", padx=(20, 10), pady=6)
            self.campos[campo] = widget
            row += 1

    def obtener_numeros_pendientes(self):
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

                query = """
                    SELECT sn.celular, sn.marca, sn.nombres, sn.apellido_paterno, sn.apellido_materno,
                           dl.fecha_venta_cerrada
                    FROM subida_numeros sn
                    JOIN datos_llamadas dl ON sn.celular = dl.celular AND sn.marca = dl.marca
                    WHERE dl.fecha_venta_cerrada IS NOT NULL AND dl.fecha_venta_cerrada != ''
                    ORDER BY dl.fecha_venta_cerrada DESC, sn.fecha_subida DESC
                """
                cursor.execute(query)
                return cursor.fetchall()

        except Error as e:
            messagebox.showerror("Error", f"Error al obtener números: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cargar_numeros(self):
        self.lista_numeros.delete(0, tk.END)
        numeros = self.obtener_numeros_pendientes()

        if not numeros:
            self.lista_numeros.insert(tk.END, "No hay clientes con venta cerrada")
            return

        for numero in numeros:
            celular, marca, nombres, ap_pat, ap_mat, fecha_venta = numero
            nombre_completo = f"{nombres} {ap_pat} {ap_mat}".strip()
            display_text = f"{celular} - {nombre_completo} - {marca} (Venta: {fecha_venta or 'N/A'})"
            self.lista_numeros.insert(tk.END, display_text)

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

    def cargar_datos_numero(self, numero_seleccionado):
        if self.cargando_datos:
            return

        self.cargando_datos = True
        self.limpiar_campos_formulario()

        conn = None
        try:
            if "No hay clientes" in numero_seleccionado:
                return

            partes = numero_seleccionado.split(" - ")
            celular = partes[0]
            # FIX: Corrected variable name from marca_estado to partes[2]
            marca = partes[2].split(" (")[0].strip() # Extract marca before (Venta: ...)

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
                cursor.execute("""
                    SELECT sn.celular, sn.marca, sn.nombres, sn.apellido_paterno, sn.apellido_materno,
                           sn.carrera, sn.posgrado, sn.universidad,
                           dl.fecha_venta_cerrada, dl.link_contrato_con_firma,
                           dl.servicio_final, dl.tema_final, dl.observaciones_finales, dl.precio_final,
                           dl.dni, dl.grabacion_cita_especialista, dl.direccion
                    FROM subida_numeros sn
                    JOIN datos_llamadas dl ON sn.celular = dl.celular AND sn.marca = dl.marca
                    WHERE sn.celular=%s AND sn.marca=%s
                """, (celular, marca))
                datos_cliente = cursor.fetchone()

                if not datos_cliente:
                    messagebox.showerror("Error", "No se encontraron datos para este cliente.")
                    return

                # Mapeo de los datos obtenidos a los campos del formulario
                # Asegúrate de que el orden de los campos en la consulta SQL coincida con este mapeo
                campos_valores = {
                    "CELULAR": datos_cliente[0],
                    "MARCA": datos_cliente[1],
                    "NOMBRES": datos_cliente[2],
                    "APELLIDO PATERNO": datos_cliente[3],
                    "APELLIDO MATERNO": datos_cliente[4],
                    "CARRERA": datos_cliente[5],
                    "MAESTRIA // DOCTORADO": datos_cliente[6], # posgrado
                    "UNIVERSIDAD": datos_cliente[7],
                    "FECHA DE VENTA CERRADA": datos_cliente[8],
                    "LINK DE CONTRATO CON FIRMA": datos_cliente[9],
                    "SERVICIO": datos_cliente[10],
                    "TEMA FINAL": datos_cliente[11],
                    "OBSERVACIONES FINALES": datos_cliente[12],
                    "PRECIO FINAL": datos_cliente[13],
                    "DNI": datos_cliente[14],
                    "GRABACIÓN CITA CON ESPECIALISTA": datos_cliente[15],
                    "DIRECCION": datos_cliente[16]
                }

                for campo_key, valor in campos_valores.items():
                    if campo_key in self.campos:
                        widget = self.campos[campo_key]
                        if isinstance(widget, tk.Text):
                            widget.delete("1.0", tk.END)
                            if valor:
                                widget.insert("1.0", str(valor))
                        else:
                            widget.delete(0, tk.END)
                            if valor:
                                widget.insert(0, str(valor))

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
            self.cargando_datos = False

    def limpiar_campos_formulario(self):
        for campo_key, widget in self.campos.items():
            try:
                if isinstance(widget, tk.Text):
                    widget.delete("1.0", tk.END)
                else:
                    widget.delete(0, tk.END)
            except Exception as e:
                print(f"Error limpiando campo {campo_key}: {e}")
                continue

        self.ultimo_seleccionado = None
        self.current_celular = None
        self.current_marca = None

    def guardar_venta(self):
        conn = None
        try:
            if not self.current_celular or not self.current_marca:
                messagebox.showwarning("Advertencia", "Debe seleccionar un cliente de la lista.")
                return
                
            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            
            if conn.is_connected():
                cursor = conn.cursor()

                # Obtener todos los valores de los campos
                fecha_venta_cerrada = self.campos["FECHA DE VENTA CERRADA"].get().strip()
                link_contrato_con_firma = self.campos["LINK DE CONTRATO CON FIRMA"].get().strip()
                celular = self.campos["CELULAR"].get().strip()
                marca = self.campos["MARCA"].get().strip()
                nombres = self.campos["NOMBRES"].get().strip()
                apellido_paterno = self.campos["APELLIDO PATERNO"].get().strip()
                apellido_materno = self.campos["APELLIDO MATERNO"].get().strip()
                carrera = self.campos["CARRERA"].get().strip()
                posgrado = self.campos["MAESTRIA // DOCTORADO"].get().strip()
                universidad = self.campos["UNIVERSIDAD"].get().strip()
                servicio_final = self.campos["SERVICIO"].get().strip()
                tema_final = self.campos["TEMA FINAL"].get().strip()
                observaciones_finales = self.campos["OBSERVACIONES FINALES"].get("1.0", tk.END).strip()
                precio_final = self.campos["PRECIO FINAL"].get().strip()
                dni = self.campos["DNI"].get().strip()
                grabacion_cita_especialista = self.campos["GRABACIÓN CITA CON ESPECIALISTA"].get().strip()
                direccion = self.campos["DIRECCION"].get().strip()

                # Validar campos obligatorios
                if not fecha_venta_cerrada or not servicio_final or not precio_final:
                    messagebox.showwarning("Advertencia", "Los campos 'Fecha de Venta Cerrada', 'Servicio' y 'Precio Final' son obligatorios.")
                    return

                # Actualizar datos_llamadas
                cursor.execute("""
                    UPDATE datos_llamadas SET
                        fecha_venta_cerrada = %s,
                        link_contrato_con_firma = %s,
                        nombres = %s,
                        apellido_paterno = %s,
                        apellido_materno = %s,
                        carrera = %s,
                        posgrado = %s,
                        universidad = %s,
                        servicio_final = %s,
                        tema_final = %s,
                        observaciones_finales = %s,
                        precio_final = %s,
                        dni = %s,
                        grabacion_cita_especialista = %s,
                        direccion = %s
                    WHERE celular = %s AND marca = %s
                """, (
                    fecha_venta_cerrada, link_contrato_con_firma, nombres, apellido_paterno, apellido_materno,
                    carrera, posgrado, universidad, servicio_final, tema_final, observaciones_finales,
                    precio_final, dni, grabacion_cita_especialista, direccion,
                    celular, marca # Use celular and marca from the form, not self.current_celular/marca
                ))

                # Actualizar subida_numeros para nombres, apellidos, carrera, posgrado, universidad
                cursor.execute("""
                    UPDATE subida_numeros SET
                        nombres = %s,
                        apellido_paterno = %s,
                        apellido_materno = %s,
                        carrera = %s,
                        posgrado = %s,
                        universidad = %s
                    WHERE celular = %s AND marca = %s
                """, (
                    nombres, apellido_paterno, apellido_materno, carrera, posgrado, universidad,
                    celular, marca
                ))

                conn.commit()
                messagebox.showinfo("✅ Guardado", "Información de venta cerrada guardada exitosamente.")
                self.refrescar_lista()

        except Error as e:
            messagebox.showerror("❌ Error", f"Error al guardar venta: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def refrescar_lista(self):
        self.limpiar_campos_formulario()
        self.cargar_numeros()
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

