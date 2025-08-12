from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
from mysql.connector import Error
import os
from datetime import datetime
import platform # Para detectar el sistema operativo y reproducir audio

# Importar para reproducción de audio (si es necesario)
try:
    import simpleaudio as sa
except ImportError:
    sa = None
    print("Advertencia: simpleaudio no está instalado. La reproducción de audio no funcionará. Instálalo con 'pip install simpleaudio'")

from tema import *
from utils import cerrar_todas_ventanas_secundarias, crear_listbox_con_scroll

class ModuloAuditoria:
    def __init__(self, ventana_principal, logged_in_user):
        self.logged_in_user = logged_in_user

        # Solo el administrador o usuarios con permiso pueden acceder a este módulo
        if not self.logged_in_user:
            messagebox.showerror("Acceso Denegado", "Debes iniciar sesión para acceder a este módulo.")
            return
        
        # La verificación de permisos se hace en main.py, pero aquí una doble verificación
        # Este módulo debería ser accesible solo si el usuario es admin o tiene el permiso explícito
        # No es necesario una verificación aquí si main.py ya lo filtra.

        cerrar_todas_ventanas_secundarias(ventana_principal)

        self.ventana = tk.Toplevel(ventana_principal)
        self.ventana.title("Módulo Auditoría de Llamadas")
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

        self.historial_tables = [
            "historial_llamadas_base",
            "historial_seguimiento_meet",
            "historial_seguimiento_especialista",
            "historial_seguimiento_citas_especialista",
            "historial_seguimiento_contrato_sin_firma",
            "historial_explicacion_contrato",
            "historial_confirmar_meets"
            # Agrega aquí cualquier otra tabla de historial que tengas
        ]
        self.current_selected_call = None # Almacena la información de la llamada seleccionada

        self.crear_interfaz()
        self.cargar_historial_llamadas()

    def crear_interfaz(self):
        titulo_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        titulo_frame.pack(pady=15, fill=tk.X)
        tk.Label(titulo_frame, text="🎧 MÓDULO DE AUDITORÍA DE LLAMADAS", font=FUENTE_TITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
        tk.Label(titulo_frame, text="Revisa y audita el historial de llamadas del CRM", font=FUENTE_SUBTITULO,
                 bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

        main_frame = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        main_frame.grid_columnconfigure(0, weight=2) # Más espacio para la lista de llamadas
        main_frame.grid_columnconfigure(1, weight=1) # Menos espacio para el detalle

        # Frame Izquierdo: Lista de Historial de Llamadas
        frame_izq = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        frame_izq.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        tk.Label(frame_izq, text="Historial de Llamadas:", font=FUENTE_SUBTITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=10)
        
        lista_frame, self.lista_llamadas = crear_listbox_con_scroll(
            frame_izq,
            font=FUENTE_LISTA,
            height=20,
            bg=COLOR_LISTA,
            fg=COLOR_TEXTO,
            selectbackground=COLOR_SELECCION,
            selectforeground="white",
            activestyle="dotbox"
        )
        lista_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.lista_llamadas.bind("<<ListboxSelect>>", self.on_select_llamada)

        # Frame Derecho: Detalles de Auditoría
        frame_der = tk.Frame(main_frame, bg=COLOR_FONDO_SECUNDARIO)
        frame_der.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        tk.Label(frame_der, text="Detalles de Auditoría:", font=FUENTE_SUBTITULO, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=10)

        form_frame = tk.Frame(frame_der, bg=COLOR_FONDO_SECUNDARIO)
        form_frame.pack(fill=tk.X, padx=10, pady=10)
        form_frame.grid_columnconfigure(1, weight=1)

        # Campos de detalle de la llamada seleccionada (solo lectura)
        tk.Label(form_frame, text="ID Historial:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=0, column=0, sticky="w", pady=2)
        self.historial_id_lbl = tk.Label(form_frame, text="", font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, anchor="w")
        self.historial_id_lbl.grid(row=0, column=1, sticky="ew", pady=2)

        tk.Label(form_frame, text="Tabla Historial:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=1, column=0, sticky="w", pady=2)
        self.historial_table_lbl = tk.Label(form_frame, text="", font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, anchor="w")
        self.historial_table_lbl.grid(row=1, column=1, sticky="ew", pady=2)

        tk.Label(form_frame, text="Celular:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=2, column=0, sticky="w", pady=2)
        self.celular_lbl = tk.Label(form_frame, text="", font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, anchor="w")
        self.celular_lbl.grid(row=2, column=1, sticky="ew", pady=2)

        tk.Label(form_frame, text="Marca:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=3, column=0, sticky="w", pady=2)
        self.marca_lbl = tk.Label(form_frame, text="", font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, anchor="w")
        self.marca_lbl.grid(row=3, column=1, sticky="ew", pady=2)

        tk.Label(form_frame, text="Fecha/Hora Llamada:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=4, column=0, sticky="w", pady=2)
        self.fecha_hora_lbl = tk.Label(form_frame, text="", font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, anchor="w")
        self.fecha_hora_lbl.grid(row=4, column=1, sticky="ew", pady=2)

        tk.Label(form_frame, text="Asesor:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=5, column=0, sticky="w", pady=2)
        self.asesor_lbl = tk.Label(form_frame, text="", font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, anchor="w")
        self.asesor_lbl.grid(row=5, column=1, sticky="ew", pady=2)

        tk.Label(form_frame, text="Observaciones Llamada:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=6, column=0, sticky="nw", pady=2)
        self.observaciones_lbl = tk.Label(form_frame, text="", font=FUENTE, bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, anchor="nw", wraplength=250, justify="left")
        self.observaciones_lbl.grid(row=6, column=1, sticky="ew", pady=2)


        # Sección de Grabación de Llamada
        tk.Label(form_frame, text="Grabación:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=7, column=0, sticky="w", pady=(10,2))
        self.grabacion_path_var = tk.StringVar()
        self.grabacion_entry = tk.Entry(form_frame, textvariable=self.grabacion_path_var, font=FUENTE,
                                        bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO, state="readonly")
        self.grabacion_entry.grid(row=7, column=1, sticky="ew", pady=(10,2))

        grabacion_buttons_frame = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
        grabacion_buttons_frame.grid(row=8, column=0, columnspan=2, pady=5)

        btn_adjuntar_grabacion = tk.Button(grabacion_buttons_frame, text="📎 Adjuntar Grabación", command=self.adjuntar_grabacion,
                                           bg=COLOR_BOTON, fg="white", font=FUENTE_BOTON_PEQUEÑO)
        btn_adjuntar_grabacion.pack(side=tk.LEFT, padx=5)
        btn_adjuntar_grabacion.bind("<Enter>", lambda e: btn_adjuntar_grabacion.config(bg=COLOR_BOTON_HOVER))
        btn_adjuntar_grabacion.bind("<Leave>", lambda e: btn_adjuntar_grabacion.config(bg=COLOR_BOTON))

        btn_reproducir_grabacion = tk.Button(grabacion_buttons_frame, text="▶️ Reproducir", command=self.reproducir_grabacion,
                                             bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON_PEQUEÑO)
        btn_reproducir_grabacion.pack(side=tk.LEFT, padx=5)
        btn_reproducir_grabacion.bind("<Enter>", lambda e: btn_reproducir_grabacion.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        btn_reproducir_grabacion.bind("<Leave>", lambda e: btn_reproducir_grabacion.config(bg=COLOR_BOTON_GUARDAR))

        # Sección de Auditoría
        tk.Label(form_frame, text="Estado Auditoría:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=9, column=0, sticky="w", pady=(10,2))
        self.estado_auditoria_cb = ttk.Combobox(form_frame, font=FUENTE, state="readonly",
                                                values=["PENDIENTE", "APROBADO", "RECHAZADO"])
        self.estado_auditoria_cb.grid(row=9, column=1, sticky="ew", pady=(10,2))
        self.estado_auditoria_cb.set("PENDIENTE") # Valor por defecto

        tk.Label(form_frame, text="Observaciones Auditoría:", font=FUENTE, bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=10, column=0, sticky="nw", pady=2)
        self.observaciones_auditoria_txt = tk.Text(form_frame, font=FUENTE, height=4, width=30,
                                                   bg=COLOR_ENTRADA_NORMAL, fg=COLOR_TEXTO, insertbackground=COLOR_TEXTO)
        self.observaciones_auditoria_txt.grid(row=10, column=1, sticky="ew", pady=2)

        # Botones de acción para la auditoría
        audit_buttons_frame = tk.Frame(frame_der, bg=COLOR_FONDO_SECUNDARIO)
        audit_buttons_frame.pack(pady=15)

        btn_guardar_auditoria = tk.Button(audit_buttons_frame, text="💾 Guardar Auditoría", command=self.guardar_auditoria,
                                          bg=COLOR_BOTON_GUARDAR, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=20)
        btn_guardar_auditoria.pack(side=tk.LEFT, padx=5)
        btn_guardar_auditoria.bind("<Enter>", lambda e: btn_guardar_auditoria.config(bg=COLOR_BOTON_GUARDAR_HOVER))
        btn_guardar_auditoria.bind("<Leave>", lambda e: btn_guardar_auditoria.config(bg=COLOR_BOTON_GUARDAR))

        btn_limpiar_auditoria = tk.Button(audit_buttons_frame, text="🧹 Limpiar", command=self.limpiar_formulario_auditoria,
                                          bg=COLOR_BOTON_REFRESCAR, fg="white", font=FUENTE_BOTON_PEQUEÑO, width=10)
        btn_limpiar_auditoria.pack(side=tk.LEFT, padx=5)
        btn_limpiar_auditoria.bind("<Enter>", lambda e: btn_limpiar_auditoria.config(bg=COLOR_BOTON_REFRESCAR_HOVER))
        btn_limpiar_auditoria.bind("<Leave>", lambda e: btn_limpiar_auditoria.config(bg=COLOR_BOTON_REFRESCAR))

        # Botón Regresar
        btn_frame_regresar = tk.Frame(self.scrollable_frame, bg=COLOR_FONDO)
        btn_frame_regresar.pack(pady=15)

        btn_regresar = tk.Button(btn_frame_regresar, text="🔙 Regresar al Menú Principal",
                                 command=self.cerrar_ventana, bg=COLOR_BOTON_SALIR, fg="white",
                                 font=FUENTE_BOTON, width=30, height=2, relief=tk.RAISED, bd=3,
                                 activebackground=COLOR_BOTON_SALIR_HOVER)
        btn_regresar.pack()
        btn_regresar.bind("<Enter>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR_HOVER))
        btn_regresar.bind("<Leave>", lambda e: btn_regresar.config(bg=COLOR_BOTON_SALIR))

    def cargar_historial_llamadas(self):
        self.lista_llamadas.delete(0, tk.END)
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
                
                all_calls = []
                for table_name in self.historial_tables:
                    try:
                        # Intenta seleccionar 'observaciones'
                        cursor.execute(f"""
                            SELECT id, celular, marca, fecha_llamada, hora_llamada, asesor, observaciones
                            FROM {table_name}
                            ORDER BY fecha_llamada DESC, hora_llamada DESC
                        """)
                        calls = cursor.fetchall()
                        for call in calls:
                            all_calls.append((table_name,) + call)
                    except Error as e:
                        if "doesn't exist" in str(e).lower() or "unknown column" in str(e).lower():
                            # Si 'observaciones' no existe, intenta con 'acuerdos_seguimiento'
                            try:
                                cursor.execute(f"""
                                    SELECT id, celular, marca, fecha_llamada, hora_llamada, asesor, acuerdos_seguimiento as observaciones
                                    FROM {table_name}
                                    ORDER BY fecha_llamada DESC, hora_llamada DESC
                                """)
                                calls = cursor.fetchall()
                                for call in calls:
                                    all_calls.append((table_name,) + call)
                            except Error as e_acuerdos:
                                print(f"Error: La tabla '{table_name}' no tiene 'observaciones' ni 'acuerdos_seguimiento'. No se cargará. Error: {e_acuerdos}")
                                continue # Saltar esta tabla si no tiene las columnas básicas
                        else:
                            print(f"Error inesperado al cargar de la tabla '{table_name}': {e}")
                            continue

                # Ordenar todas las llamadas por fecha y hora (la primera columna es el nombre de la tabla)
                # Asumiendo que fecha_llamada es el índice 4 y hora_llamada es el índice 5 en la tupla (table_name, id, celular, marca, fecha, hora, asesor, obs)
                all_calls.sort(key=lambda x: (x[4], x[5]), reverse=True)

                # Limpiar item_data antes de rellenar
                self.lista_llamadas.item_data = {}

                for call_data in all_calls:
                    table_name, historial_id, celular, marca, fecha, hora, asesor, observaciones = call_data
                    display_text = f"[{table_name.replace('historial_', '').replace('_', ' ').title()}] {celular} ({marca}) - {fecha} {hora} - Asesor: {asesor}"
                    self.lista_llamadas.insert(tk.END, display_text)
                    # Almacenar los datos completos en el listbox para fácil recuperación
                    self.lista_llamadas.item_data[display_text] = {
                        "historial_id": historial_id,
                        "historial_table": table_name,
                        "celular": celular,
                        "marca": marca,
                        "fecha_llamada": fecha,
                        "hora_llamada": hora,
                        "asesor": asesor,
                        "observaciones": observaciones
                    }

        except Error as e:
            messagebox.showerror("Error", f"Error al cargar historial de llamadas: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def on_select_llamada(self, event):
        try:
            seleccion = self.lista_llamadas.curselection()
            if not seleccion:
                self.limpiar_formulario_auditoria()
                return

            indice = seleccion[0]
            display_text = self.lista_llamadas.get(indice)
            self.current_selected_call = self.lista_llamadas.item_data.get(display_text)

            if self.current_selected_call:
                self.historial_id_lbl.config(text=self.current_selected_call['historial_id'])
                self.historial_table_lbl.config(text=self.current_selected_call['historial_table'])
                self.celular_lbl.config(text=self.current_selected_call['celular'])
                self.marca_lbl.config(text=self.current_selected_call['marca'])
                self.fecha_hora_lbl.config(text=f"{self.current_selected_call['fecha_llamada']} {self.current_selected_call['hora_llamada']}")
                self.asesor_lbl.config(text=self.current_selected_call['asesor'])
                self.observaciones_lbl.config(text=self.current_selected_call['observaciones'])
                
                # Cargar datos de auditoría existentes si los hay
                self.cargar_datos_auditoria_existentes(
                    self.current_selected_call['historial_id'],
                    self.current_selected_call['historial_table']
                )
            else:
                self.limpiar_formulario_auditoria()
        except Exception as e:
            messagebox.showerror("Error", f"Error al seleccionar llamada: {e}")

    def cargar_datos_auditoria_existentes(self, historial_id, historial_table):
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
                    SELECT grabacion_path, estado_auditoria, observaciones_auditoria
                    FROM auditoria_llamadas
                    WHERE historial_id = %s AND historial_table = %s
                """, (historial_id, historial_table))
                auditoria_data = cursor.fetchone()

                self.grabacion_path_var.set("")
                self.estado_auditoria_cb.set("PENDIENTE")
                self.observaciones_auditoria_txt.delete("1.0", tk.END)

                if auditoria_data:
                    grabacion_path, estado_auditoria, observaciones_auditoria = auditoria_data
                    self.grabacion_path_var.set(grabacion_path if grabacion_path else "")
                    self.estado_auditoria_cb.set(estado_auditoria if estado_auditoria else "PENDIENTE")
                    self.observaciones_auditoria_txt.insert("1.0", observaciones_auditoria if observaciones_auditoria else "")
        except Error as e:
            messagebox.showerror("Error", f"Error al cargar datos de auditoría existentes: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def limpiar_formulario_auditoria(self):
        self.lista_llamadas.selection_clear(0, tk.END)
        self.current_selected_call = None
        self.historial_id_lbl.config(text="")
        self.historial_table_lbl.config(text="")
        self.celular_lbl.config(text="")
        self.marca_lbl.config(text="")
        self.fecha_hora_lbl.config(text="")
        self.asesor_lbl.config(text="")
        self.observaciones_lbl.config(text="")
        self.grabacion_path_var.set("")
        self.estado_auditoria_cb.set("PENDIENTE")
        self.observaciones_auditoria_txt.delete("1.0", tk.END)

    def adjuntar_grabacion(self):
        if not self.current_selected_call:
            messagebox.showwarning("Advertencia", "Por favor, selecciona una llamada del historial primero.")
            return

        file_path = filedialog.askopenfilename(
            filetypes=[("Archivos de Audio", "*.mp3 *.wav *.ogg"), ("Todos los Archivos", "*.*")],
            title="Seleccionar Grabación de Llamada"
        )
        if file_path:
            self.grabacion_path_var.set(file_path)

    def reproducir_grabacion(self):
        audio_path = self.grabacion_path_var.get()
        if not audio_path:
            messagebox.showwarning("Advertencia", "No hay una grabación adjunta para reproducir.")
            return
        
        if not os.path.exists(audio_path):
            messagebox.showerror("Error", f"El archivo de grabación no se encontró en:\n{audio_path}")
            return

        if sa: # Si simpleaudio está disponible
            try:
                wave_obj = sa.WaveObject.from_wave_file(audio_path)
                play_obj = wave_obj.play()
                # play_obj.wait_done() # Esto bloquearía la UI, mejor no usarlo en Tkinter
                messagebox.showinfo("Reproduciendo", f"Reproduciendo: {os.path.basename(audio_path)}")
            except Exception as e:
                messagebox.showerror("Error de Reproducción", f"No se pudo reproducir el audio con simpleaudio: {e}\nAsegúrate de que el archivo sea WAV válido o intenta con un reproductor externo.")
                # Fallback a reproductor externo si simpleaudio falla o no está
                self._reproducir_externo(audio_path)
        else: # Si simpleaudio no está instalado, intentar con reproductor externo
            self._reproducir_externo(audio_path)

    def _reproducir_externo(self, audio_path):
        try:
            if platform.system() == "Windows":
                os.startfile(audio_path)
            elif platform.system() == "Darwin": # macOS
                os.system(f"open '{audio_path}'")
            else: # Linux
                os.system(f"xdg-open '{audio_path}'")
            messagebox.showinfo("Reproduciendo (Externo)", f"Abriendo '{os.path.basename(audio_path)}' con el reproductor predeterminado del sistema.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el archivo con el reproductor externo: {e}")


    def guardar_auditoria(self):
        if not self.current_selected_call:
            messagebox.showwarning("Advertencia", "Por favor, selecciona una llamada del historial para auditar.")
            return

        historial_id = self.current_selected_call['historial_id']
        historial_table = self.current_selected_call['historial_table']
        celular = self.current_selected_call['celular']
        marca = self.current_selected_call['marca']
        grabacion_path = self.grabacion_path_var.get().strip()
        estado_auditoria = self.estado_auditoria_cb.get()
        observaciones_auditoria = self.observaciones_auditoria_txt.get("1.0", tk.END).strip()
        auditor_user = self.logged_in_user['username']
        fecha_auditoria = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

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

                # Intentar insertar o actualizar la auditoría usando ON DUPLICATE KEY UPDATE (MariaDB)
                cursor.execute("""
                    INSERT INTO auditoria_llamadas (
                        historial_id, historial_table, celular, marca,
                        grabacion_path, estado_auditoria, observaciones_auditoria,
                        auditor_user, fecha_auditoria
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        grabacion_path = VALUES(grabacion_path),
                        estado_auditoria = VALUES(estado_auditoria),
                        observaciones_auditoria = VALUES(observaciones_auditoria),
                        auditor_user = VALUES(auditor_user),
                        fecha_auditoria = VALUES(fecha_auditoria)
                """, (historial_id, historial_table, celular, marca,
                      grabacion_path, estado_auditoria, observaciones_auditoria,
                      auditor_user, fecha_auditoria))
                
                conn.commit()
                messagebox.showinfo("Éxito", "Auditoría guardada exitosamente.")
                self.cargar_historial_llamadas() # Recargar la lista para reflejar cambios
                self.limpiar_formulario_auditoria()
        except Error as e:
            messagebox.showerror("Error", f"Error al guardar auditoría: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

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

def abrir_modulo_auditoria(ventana_principal, logged_in_user):
    ModuloAuditoria(ventana_principal, logged_in_user)
