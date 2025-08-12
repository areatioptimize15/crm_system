import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime
from tema import * # Importar todas las constantes de tema.py

def validar_seleccion_listbox(listbox):
    """Valida si hay un elemento seleccionado en un listbox."""
    if not listbox.curselection():
        return False
    return True

def obtener_fecha_actual():
    """Retorna la fecha actual en formato DD-MM-YYYY."""
    return datetime.now().strftime("%d-%m-%Y")

def obtener_hora_actual():
    """Retorna la hora actual en formato HH:MM:SS."""
    return datetime.now().strftime("%H:%M:%S")

def cerrar_todas_ventanas_secundarias(ventana_principal):
    """Cierra todas las ventanas Toplevel abiertas."""
    for widget in ventana_principal.winfo_children():
        if isinstance(widget, tk.Toplevel):
            try:
                widget.destroy()
            except tk.TclError:
                # La ventana ya pudo haber sido destruida
                pass

def crear_listbox_con_scroll(parent, **kwargs):
    """
    Crea un Listbox con su propia barra de desplazamiento.
    Retorna el frame que contiene el listbox y el listbox mismo.
    """
    frame = tk.Frame(parent)
    listbox = tk.Listbox(frame, **kwargs)
    scrollbar = tk.Scrollbar(frame, orient="vertical", command=listbox.yview)
    listbox.config(yscrollcommand=scrollbar.set)

    listbox.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    return frame, listbox

def configurar_estilo_arbol(treeview):
    """Configura el estilo de un Treeview de ttk."""
    style = ttk.Style()
    
    # Configurar el tema para Treeview
    style.theme_use("default") # O "clam", "alt", "default", "classic"

    # Estilo general del Treeview
    style.configure("Treeview",
                    background=COLOR_FONDO_SECUNDARIO,
                    foreground=COLOR_TEXTO,
                    rowheight=25,
                    fieldbackground=COLOR_FONDO_SECUNDARIO,
                    font=FUENTE_ARBOL_FILA,
                    bd=0,
                    relief="flat")
    
    # Estilo de los encabezados
    style.configure("Treeview.Heading",
                    background=COLOR_BOTON_PRINCIPAL,
                    foreground="white",
                    font=FUENTE_ARBOL_ENCABEZADO,
                    relief="flat",
                    padding=(5, 5, 5, 5)) # Añadir padding para hacerlos más grandes
    
    # Cambiar el color de fondo del encabezado al pasar el ratón
    style.map("Treeview.Heading",
              background=[('active', COLOR_BOTON_PRINCIPAL_HOVER)])

    # Estilo de la fila seleccionada
    style.map("Treeview",
              background=[('selected', COLOR_SELECCION)],
              foreground=[('selected', 'white')])
    
    # Eliminar el borde del Treeview
    treeview.config(bd=0, relief="flat")

def configurar_estilo_botones(root):
    """Configura el estilo de los botones de Tkinter."""
    # No es necesario para ttk.Button si ya se maneja en la creación del botón
    # Pero se puede usar para tk.Button si se desea un estilo uniforme
    pass

def configurar_estilo_labels(root):
    """Configura el estilo de las etiquetas (Labels) de Tkinter."""
    # No es necesario para tk.Label si ya se maneja en la creación de la etiqueta
    pass

def configurar_estilo_entradas(root):
    """Configura el estilo de las entradas (Entry) de ttk."""
    style = ttk.Style()
    style.configure("TEntry",
                    fieldbackground=COLOR_ENTRADA,
                    foreground=COLOR_TEXTO_ENTRADA,
                    insertbackground=COLOR_TEXTO_ENTRADA, # Color del cursor
                    bordercolor=COLOR_BORDE_ENTRADA,
                    lightcolor=COLOR_BORDE_ENTRADA,
                    darkcolor=COLOR_BORDE_ENTRADA,
                    selectbackground=COLOR_SELECCION,
                    selectforeground="white",
                    padding=5, # Añadir padding interno
                    relief="solid", # Borde sólido
                    borderwidth=1) # Ancho del borde

    style.map("TEntry",
              fieldbackground=[('readonly', COLOR_ENTRADA)], # Mismo color para readonly
              foreground=[('readonly', COLOR_TEXTO_ENTRADA)])

def configurar_estilo_textos(root):
    """Configura el estilo de los widgets de texto (Text) de Tkinter."""
    # Los widgets Text no son ttk, así que se configuran directamente en su creación
    pass

def configurar_estilo_frames(root):
    """Configura el estilo de los Frames de Tkinter."""
    # Los Frames no son ttk, así que se configuran directamente en su creación
    pass

def configurar_estilo_combobox(root):
    """Configura el estilo de los Combobox de ttk."""
    style = ttk.Style()
    style.configure("TCombobox",
                    fieldbackground=COLOR_ENTRADA,
                    foreground=COLOR_TEXTO_ENTRADA,
                    selectbackground=COLOR_SELECCION,
                    selectforeground="white",
                    background=COLOR_ENTRADA, # Color del botón desplegable
                    arrowcolor=COLOR_TEXTO, # Color de la flecha
                    bordercolor=COLOR_BORDE_ENTRADA,
                    lightcolor=COLOR_BORDE_ENTRADA,
                    darkcolor=COLOR_BORDE_ENTRADA,
                    relief="solid",
                    borderwidth=1)
    
    # Estilo para la lista desplegable del Combobox
    root.option_add('*TCombobox*Listbox.background', COLOR_ENTRADA)
    root.option_add('*TCombobox*Listbox.foreground', COLOR_TEXTO_ENTRADA)
    root.option_add('*TCombobox*Listbox.selectBackground', COLOR_SELECCION)
    root.option_add('*TCombobox*Listbox.selectForeground', 'white')
    root.option_add('*TCombobox*Listbox.font', FUENTE_ENTRADA)
