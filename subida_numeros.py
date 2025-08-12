from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
from tema import *
from utils import obtener_fecha_actual, cerrar_todas_ventanas_secundarias
from campo_adaptativo import crear_campo_adaptativo


def abrir_subida_numeros(ventana_principal):
    # Cerrar TODAS las ventanas secundarias
    cerrar_todas_ventanas_secundarias(ventana_principal)
    
    ventana = tk.Toplevel(ventana_principal)
    ventana.title("Subida de Números")
    ventana.attributes('-fullscreen', True)
    ventana.configure(bg=COLOR_FONDO)
    
    # Evitar que se creen múltiples ventanas
    ventana.transient(ventana_principal)
    ventana.grab_set()
    
    # Crear un Canvas para el scroll general
    canvas = tk.Canvas(ventana, bg=COLOR_FONDO, highlightthickness=0)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    scrollbar = tk.Scrollbar(ventana, orient="vertical", command=canvas.yview,
                             bg=COLOR_FONDO, troughcolor=COLOR_FONDO,
                             activebackground=COLOR_BOTON_HOVER)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.bind('<Configure>', lambda e: canvas.configure(scrollregion = canvas.bbox("all")))

    # Frame principal dentro del Canvas para todo el contenido
    scrollable_frame = tk.Frame(canvas, bg=COLOR_FONDO)
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

    # Título
    titulo_frame = tk.Frame(scrollable_frame, bg=COLOR_FONDO)
    titulo_frame.pack(pady=20)
    
    tk.Label(titulo_frame, text="📤 SUBIDA DE NÚMEROS", font=FUENTE_TITULO, 
             bg=COLOR_FONDO, fg=COLOR_TEXTO).pack()
    
    tk.Label(titulo_frame, text="Registro de nuevos números telefónicos", 
             font=FUENTE_SUBTITULO, bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO).pack(pady=(5, 0))

    # Lista de campos sin "REGIÓN" para subida_numeros
    campos = [
        "CELULAR", "MARCA", "PROCEDENCIA", "FECHA DE SUBIDA",
        "NOMBRES", "APELLIDO PATERNO", "APELLIDO MATERNO",
        "CARRERA", "POSGRADO", "UNIVERSIDAD","OBSERVACIONES DE LA SUBIDA  DE NÚMERO", "ARCHIVOS"
    ]
    tipos = {
        "CELULAR": "entero",
        "MARCA": "fijo",
        "PROCEDENCIA": "combo",
        "FECHA DE SUBIDA": "fecha",
        "NOMBRES": "texto",
        "APELLIDO PATERNO": "texto",
        "APELLIDO MATERNO": "texto",
        "CARRERA": "combo",
        "POSGRADO": "combo",
        "UNIVERSIDAD": "combo",
        "OBSERVACIONES DE LA SUBIDA  DE NÚMERO":"area",
        "ARCHIVOS": "archivo"

    }

    
    entradas = {}

    def registrar():
        conn = None
        try:
            celular = entradas["CELULAR"].get().strip()
            marca = entradas["MARCA"].get().strip()
            procedencia = entradas["PROCEDENCIA"].get().strip()
            fecha = entradas["FECHA DE SUBIDA"].get().strip()

            if not celular or not marca:
                messagebox.showerror("Error", "Los campos CELULAR y MARCA son obligatorios.")
                return
            
            if not procedencia:
                procedencia = "Manual"
            
            if not fecha:
                fecha = obtener_fecha_actual()

            conn = mysql.connector.connect(
                host=MARIADB_HOST,
                database=MARIADB_DATABASE,
                user=MARIADB_USER,
                password=MARIADB_PASSWORD
            )
            cursor = conn.cursor()

            # Verificar si ya existe
            cursor.execute("SELECT * FROM subida_numeros WHERE celular=%s AND marca=%s", (celular, marca))
            if cursor.fetchone():
                messagebox.showerror("Error", "Este número ya fue registrado para esta marca.")
                return

            # Insertar nuevo registro
            cursor.execute(
                """INSERT INTO subida_numeros 
                   (celular, marca, procedencia, fecha_subida, nombres, apellido_paterno, 
                    apellido_materno, carrera, posgrado, universidad, observaciones_subida, archivo_subidos) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (
                    celular, marca, procedencia, fecha,
                    entradas["NOMBRES"].get().strip(),
                    entradas["APELLIDO PATERNO"].get().strip(),
                    entradas["APELLIDO MATERNO"].get().strip(),
                    entradas["CARRERA"].get().strip(),
                    entradas["POSGRADO"].get().strip(),
                    entradas["UNIVERSIDAD"].get().strip(),
                    entradas["OBSERVACIONES DE LA SUBIDA  DE NÚMERO"].get("1.0", tk.END).strip(),
                    entradas["ARCHIVOS"].get().strip()

                )
            )

            conn.commit()
            messagebox.showinfo("✅ Éxito", "Número registrado correctamente.")
            
            # Limpiar campos
            for campo in entradas.values():
                try:
                    if isinstance(campo, tk.Text):
                        campo.delete("1.0", tk.END)  # <-- para campos tipo área
                    elif hasattr(campo, 'delete'):
                        campo.delete(0, tk.END)     # <-- para Entry o Combobox
                    elif hasattr(campo, 'set'):
                        campo.set('')               # <-- para StringVar
                except Exception as e:
                    print(f"⚠️ Error al limpiar campo: {e}")

                        # Asegurarse de que la fecha de subida se reinicie correctamente
            entradas["FECHA DE SUBIDA"].insert(0, obtener_fecha_actual())
                
        except Exception as e:
            messagebox.showerror("❌ Error", f"Ocurrió un error: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cerrar_ventana():
        ventana.grab_release()
        ventana.destroy()

    # Crear formulario con mejor diseño
    marco_principal = tk.Frame(scrollable_frame, bg=COLOR_FONDO)
    marco_principal.pack(pady=30, padx=50, fill=tk.BOTH, expand=True)
    
    # Frame del formulario con borde
    marco_formulario = tk.Frame(marco_principal, bg=COLOR_FONDO_SECUNDARIO, relief=tk.RAISED, bd=2)
    marco_formulario.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)
    
    # Título del formulario
    tk.Label(marco_formulario, text="Información del Contacto", font=FUENTE_SUBTITULO,
             bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).pack(pady=15)

    # Grid del formulario
    form_frame = tk.Frame(marco_formulario, bg=COLOR_FONDO_SECUNDARIO)
    form_frame.pack(pady=20, padx=40)

    
    for i, campo in enumerate(campos):
        tipo = tipos.get(campo, "texto")

        # Etiqueta
        tk.Label(form_frame, text=campo, font=FUENTE, 
                bg=COLOR_FONDO_SECUNDARIO, fg=COLOR_TEXTO).grid(row=i, column=0, sticky="e", padx=15, pady=8)

        if tipo == "fijo":  # Caso especial para MARCA
            cb = ttk.Combobox(form_frame, values=[
                "TESIS INGENIERÍAS", "TESIS MINAS", "TESIS CIVIL",
                "TESIS MEC-ELECT", "TESIS INSTITUTE", "TESIS OPTIMIZE"
            ], font=FUENTE, width=37, state="readonly")
            cb.grid(row=i, column=1, padx=15, pady=8)
            entradas[campo] = cb
        elif tipo == "archivo":
            from tkinter import filedialog
            import os, shutil, uuid

            def seleccionar_archivos():
                rutas = filedialog.askopenfilenames(title="Seleccionar archivos")
                rutas_guardadas = []
                if rutas:
                    try:
                        for ruta in rutas:
                            nombre_original = os.path.basename(ruta)
                            nombre_unico = f"{uuid.uuid4()}_{nombre_original}"
                            ruta_red = f"\\\\192.168.1.150\\archivos_subidos\\{nombre_unico}"
                            shutil.copy(ruta, ruta_red)
                            rutas_guardadas.append(nombre_unico)
                        var_archivos.set(", ".join(rutas_guardadas))
                    except Exception as e:
                        messagebox.showerror("Error", f"No se pudieron copiar los archivos:\n{e}")

            var_archivos = tk.StringVar()
            frame_archivo = tk.Frame(form_frame, bg=COLOR_FONDO_SECUNDARIO)
            frame_archivo.grid(row=i, column=1, padx=15, pady=8)

            boton = tk.Button(frame_archivo, text="Seleccionar archivos", command=seleccionar_archivos)
            boton.pack(side=tk.LEFT)

            etiqueta = tk.Label(frame_archivo, textvariable=var_archivos, bg=COLOR_FONDO_SECUNDARIO, fg="gray", font=("Arial", 8), wraplength=500, justify="left")
            etiqueta.pack(side=tk.LEFT, padx=10)

            entradas[campo] = var_archivos
        elif tipo == "area":
            cuadro_texto = tk.Text(form_frame, height=6, width=50, wrap=tk.WORD, font=FUENTE)
            cuadro_texto.grid(row=i, column=1, padx=15, pady=8)
            entradas[campo] = cuadro_texto


   
        else:
            nombre_campo_bd = campo.upper().strip()  # Asegura coincidencia con la base de datos
            widget = crear_campo_adaptativo(form_frame, nombre_campo_bd, tipo)
            widget.grid(row=i, column=1, padx=15, pady=8)
            entradas[campo] = widget

    # Botones con mejor diseño
    frame_botones = tk.Frame(scrollable_frame, bg=COLOR_FONDO)
    frame_botones.pack(pady=30)

    btn_registrar = tk.Button(frame_botones, text="✅ Registrar Número", command=registrar,
                             font=FUENTE_BOTON, bg=COLOR_BOTON_GUARDAR, fg="white", 
                             width=20, height=2, relief=tk.RAISED, bd=3,
                             activebackground=COLOR_BOTON_GUARDAR_HOVER)
    btn_registrar.pack(side=tk.LEFT, padx=15)

    btn_regresar = tk.Button(frame_botones, text="🔙 Regresar al Menú", command=cerrar_ventana,
                            font=FUENTE_BOTON, bg=COLOR_BOTON_SALIR, fg="white", 
                            width=20, height=2, relief=tk.RAISED, bd=3,
                            activebackground=COLOR_BOTON_SALIR_HOVER)
    btn_regresar.pack(side=tk.LEFT, padx=15)
    
    # Efectos hover
    def on_enter_registrar(e):
        btn_registrar.config(bg=COLOR_BOTON_GUARDAR_HOVER)
    def on_leave_registrar(e):
        btn_registrar.config(bg=COLOR_BOTON_GUARDAR)
    
    def on_enter_regresar(e):
        btn_regresar.config(bg=COLOR_BOTON_SALIR_HOVER)
    def on_leave_regresar(e):
        btn_regresar.config(bg=COLOR_BOTON_SALIR)
    
    btn_registrar.bind("<Enter>", on_enter_registrar)
    btn_registrar.bind("<Leave>", on_leave_registrar)

    btn_regresar.bind("<Enter>", on_enter_regresar)
    btn_regresar.bind("<Leave>", on_leave_regresar)
