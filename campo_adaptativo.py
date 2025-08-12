import tkinter as tk
from tkinter import ttk
import mysql.connector
from config import MARIADB_HOST, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE
from db import obtener_valores_combobox
from tkcalendar import DateEntry
from tema import FUENTE
import re

def crear_campo_adaptativo(parent, nombre_campo, tipo):
    if tipo == "combo":
        valores = obtener_valores_combobox(nombre_campo.upper())
        combo = ttk.Combobox(parent, values=valores, font=FUENTE, width=37, state="readonly")
        combo.set("")
        return combo

    elif tipo == "fecha":
        date_entry = DateEntry(parent, font=FUENTE, width=37, background='darkblue',
                               foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        return date_entry

    elif tipo == "entero":
        vcmd = parent.register(lambda P: str.isdigit(P) or P == "")
        return tk.Entry(parent, font=FUENTE, width=40, validate="key", validatecommand=(vcmd, '%P'))

    elif tipo == "hora":
        # Solo permite ingresar texto tipo HH:MM (formato 24 horas)
        def validar_hora(P):
            if P == "":
                return True
            patron = r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$'
            return re.match(patron, P) is not None

        vcmd_hora = parent.register(validar_hora)
        return tk.Entry(parent, font=FUENTE, width=40, validate="focusout", validatecommand=(vcmd_hora, '%P'))

    else:
        return tk.Entry(parent, font=FUENTE, width=40)


def obtener_valores_combobox(nombre_campo):
    try:
        conn = mysql.connector.connect(
            host=MARIADB_HOST,
            user=MARIADB_USER,
            password=MARIADB_PASSWORD,
            database=MARIADB_DATABASE
        )
        cursor = conn.cursor()
        cursor.execute("SELECT valor FROM opciones_combobox WHERE nombre_campo = %s", (nombre_campo,))
        resultados = [fila[0] for fila in cursor.fetchall()]
        return resultados
    except Exception as e:
        print(f"Error al obtener valores para {nombre_campo}: {e}")
        return []
    finally:
        if conn and conn.is_connected():
            conn.close()
