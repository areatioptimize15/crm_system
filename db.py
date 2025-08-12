import mysql.connector
from mysql.connector import Error
import os
import time
from tkinter import messagebox
import hashlib # Para hashear contraseñas

# --- CONFIGURACIÓN DE MARIADB ---
MARIADB_HOST = "192.168.1.150"    
MARIADB_USER = "usuario"
MARIADB_PASSWORD = "1234"
MARIADB_DATABASE = "crm"

def inicializar_db():
    """
    Inicializa la base de datos CRM, creando las tablas si no existen.
    Asegura que todas las columnas necesarias estén presentes.
    """
    conn = None
    try:
        conn = mysql.connector.connect(
            host=MARIADB_HOST,
            user=MARIADB_USER,
            password=MARIADB_PASSWORD,
            database=MARIADB_DATABASE
        )
        cursor = conn.cursor()

        # Tabla para la subida de números
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subida_numeros (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                procedencia VARCHAR(255),
                fecha_subida VARCHAR(255),
                nombres VARCHAR(255),
                apellido_paterno VARCHAR(255),
                apellido_materno VARCHAR(255),
                carrera VARCHAR(255),
                posgrado VARCHAR(255),
                universidad VARCHAR(255),
                UNIQUE (celular, marca)
            )
        """)

        # Tabla principal de datos de llamadas (datos_llamadas)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS datos_llamadas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                procedencia VARCHAR(255),
                fecha_subida VARCHAR(255),
                nombres VARCHAR(255),
                apellido_paterno VARCHAR(255),
                apellido_materno VARCHAR(255),
                carrera VARCHAR(255),
                posgrado VARCHAR(255),
                universidad VARCHAR(255),
                
                -- Campos de Llamada Base
                fecha_llamada_base VARCHAR(255),
                hora_llamada_base VARCHAR(255),
                estado_llamada_base VARCHAR(255),
                observaciones_llamada_base TEXT,
                asesor_llamada_base VARCHAR(255),
                
                -- Campos de Cita Meet
                fecha_meet VARCHAR(255),
                hora_meet VARCHAR(255),
                link_meet VARCHAR(255),
                entro_meet VARCHAR(255) DEFAULT 'PENDIENTE',
                
                -- Campos de Seguimiento Meet (para cita con especialista)
                fecha_cita_especialista VARCHAR(255),
                hora_cita_especialista VARCHAR(255),
                link_cita_especialista VARCHAR(255),
                entro_cita_especialista VARCHAR(255) DEFAULT 'PENDIENTE',
                
                -- Campos de Seguimiento Contrato Sin Firma (para explicación de contrato)
                fecha_explicacion_contrato VARCHAR(255),
                hora_explicacion_contrato VARCHAR(255),
                link_explicacion_contrato VARCHAR(255),
                entro_explicacion_contrato VARCHAR(255) DEFAULT 'PENDIENTE',
                
                -- Campos de Confirmar Meets (para registro de pago)
                estado_contrato_sin_firma VARCHAR(255),
                observaciones_contrato_sin_firma TEXT,
                asesor_contrato_sin_firma VARCHAR(255),
                fecha_seguimiento_contrato_con_firma VARCHAR(255),
                hora_seguimiento_contrato_con_firma VARCHAR(255),
                estado_seguimiento_contrato_con_firma VARCHAR(255),
                observaciones_seguimiento_contrato_con_firma TEXT,
                asesor_seguimiento_contrato_con_firma VARCHAR(255),
                fecha_venta_cerrada VARCHAR(255),
                observaciones_venta_cerrada TEXT,
                asesor_venta_cerrada VARCHAR(255),
                UNIQUE (celular, marca)
            )
        """)

        # Tabla para citas de Meet (detalle del meet)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cita_meet (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                tipo_meet VARCHAR(255),
                docente_meet VARCHAR(255),
                tema VARCHAR(255),
                bachiller VARCHAR(255),
                es_individual VARCHAR(255),
                avance VARCHAR(255),
                data VARCHAR(255),
                servicio VARCHAR(255),
                precio VARCHAR(255),
                software VARCHAR(255),
                cuando_inicia VARCHAR(255),
                percepcion_docente TEXT,
                objeciones_cliente TEXT,
                cuando_llamar VARCHAR(255),
                cuando_programar_cita VARCHAR(255),
                observaciones_meet TEXT,
                UNIQUE (celular, marca)
            )
        """)

        # Tabla para citas con Especialista (detalle de la cita con especialista)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cita_especialista (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                entro_cita_especialista VARCHAR(255),
                docente_cita_especialista VARCHAR(255),
                nombre_especialista VARCHAR(255),
                dominio_tema VARCHAR(255),
                cuando_llamar VARCHAR(255),
                envio_contrato_especialista VARCHAR(255),
                servicio VARCHAR(255),
                observacion_especialista TEXT,
                UNIQUE (celular, marca)
            )
        """)

        # Tablas de historial de llamadas para cada módulo de seguimiento
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial_llamadas_base (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                fecha_llamada VARCHAR(255) NOT NULL,
                hora_llamada VARCHAR(255) NOT NULL,
                estado_llamada VARCHAR(255),
                observaciones TEXT,
                asesor VARCHAR(255)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial_seguimiento_meet (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                fecha_llamada VARCHAR(255) NOT NULL,
                hora_llamada VARCHAR(255) NOT NULL,
                estado_llamada VARCHAR(255),
                acuerdos_seguimiento TEXT,
                asesor VARCHAR(255)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial_seguimiento_especialista (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                fecha_llamada VARCHAR(255) NOT NULL,
                hora_llamada VARCHAR(255) NOT NULL,
                estado_llamada VARCHAR(255),
                acuerdos_seguimiento TEXT,
                asesor VARCHAR(255)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial_seguimiento_citas_especialista (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                fecha_llamada VARCHAR(255) NOT NULL,
                hora_llamada VARCHAR(255) NOT NULL,
                estado_llamada VARCHAR(255),
                acuerdos_seguimiento TEXT,
                asesor VARCHAR(255)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial_seguimiento_contrato_sin_firma (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                fecha_llamada VARCHAR(255) NOT NULL,
                hora_llamada VARCHAR(255) NOT NULL,
                estado_llamada VARCHAR(255),
                acuerdos_seguimiento TEXT,
                asesor VARCHAR(255)
            )
        """)

        # Tabla historial_explicacion_contrato (para el registro de cada explicación de contrato)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial_explicacion_contrato (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                fecha_explicacion VARCHAR(255),
                hora_explicacion VARCHAR(255),
                estado_explicacion VARCHAR(255),
                observaciones TEXT,
                asesor VARCHAR(255)
            )
        """)

        # Tabla historial_confirmar_meets (para el registro de cada llamada individual)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial_confirmar_meets (
                id INT AUTO_INCREMENT PRIMARY KEY,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                fecha_llamada VARCHAR(255) NOT NULL,
                hora_llamada VARCHAR(255) NOT NULL,
                estado_llamada VARCHAR(255),
                acuerdos_seguimiento TEXT,
                asesor VARCHAR(255)
            )
        """)

        # --- NUEVAS TABLAS PARA GESTIÓN DE USUARIOS Y PERMISOS ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(255) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                is_admin INT DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS permisos_modulos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                module_name VARCHAR(255) NOT NULL,
                UNIQUE (user_id, module_name)
            )
        """)

        # --- NUEVA TABLA PARA AUDITORÍA DE LLAMADAS ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS auditoria_llamadas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                historial_id INT NOT NULL,
                historial_table VARCHAR(255) NOT NULL,
                celular VARCHAR(255) NOT NULL,
                marca VARCHAR(255) NOT NULL,
                grabacion_path VARCHAR(255),
                estado_auditoria VARCHAR(255) DEFAULT 'PENDIENTE',
                observaciones_auditoria TEXT,
                auditor_user VARCHAR(255),
                fecha_auditoria VARCHAR(255),
                UNIQUE (historial_id, historial_table)
            )
        """)
        print("✅ Tabla 'auditoria_llamadas' verificada/creada correctamente.")

        # --- TABLA PARA METADATA DE CAMPOS
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS campo_metadata (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre_tabla VARCHAR(255) NOT NULL,
                nombre_columna VARCHAR(255) NOT NULL,
                tipo_campo VARCHAR(255) NOT NULL,
                opciones_lista TEXT,
                UNIQUE (nombre_tabla, nombre_columna)
            )
        """)
        print("✅ Tabla 'campo_metadata' verificada/creada correctamente.")

        # Crear usuario ADMIN por defecto si no existe
        admin_username = "ADMIN"
        admin_password_plain = "ADMIN"
        admin_password_hash = hashlib.sha256(admin_password_plain.encode()).hexdigest()

        cursor.execute("SELECT id FROM usuarios WHERE username = %s", (admin_username,))
        admin_exists = cursor.fetchone()

        if not admin_exists:
            cursor.execute("INSERT INTO usuarios (username, password_hash, is_admin) VALUES (%s, %s, %s)",
                           (admin_username, admin_password_hash, 1))
            conn.commit()
            print(f"✅ Usuario '{admin_username}' creado con éxito.")
        else:
            print(f"✅ Usuario '{admin_username}' ya existe.")

        conn.commit()
        print("Base de datos y tablas verificadas/creadas correctamente.")

    except Error as e:
        print(f"Error de MySQL al inicializar la DB: {e}")
        messagebox.showerror("Error de DB", f"No se pudo inicializar la base de datos: {e}")
    except Exception as e:
        print(f"Error inesperado al inicializar la DB: {e}")
    finally:
        if conn:
            cursor.close()
            conn.close()

def obtener_valores_combobox(nombre_campo):
    """
    Devuelve una lista de valores únicos para un campo específico desde la tabla opciones_combobox.
    """
    conn = None
    try:
        conn = mysql.connector.connect(
            host=MARIADB_HOST,
            user=MARIADB_USER,
            password=MARIADB_PASSWORD,
            database=MARIADB_DATABASE
        )
        cursor = conn.cursor()
        cursor.execute("SELECT valor FROM opciones_combobox WHERE nombre_campo = %s", (nombre_campo,))
        resultados = cursor.fetchall()
        return [fila[0] for fila in resultados]
    except mysql.connector.Error as e:
        print(f"❌ Error al obtener valores para ComboBox '{nombre_campo}': {e}")
        return []
    finally:
        if conn and conn.is_connected():
            conn.close()


def obtener_conexion():
    """Retorna un objeto de conexión a la base de datos."""
    try:
        conn = mysql.connector.connect(
            host=MARIADB_HOST,
            user=MARIADB_USER,
            password=MARIADB_PASSWORD,
            database=MARIADB_DATABASE
        )
        return conn
    except Error as e:
        print(f"Error al conectar a la base de datos: {e}")
        return None

# Función para verificar/crear la tabla campo_metadata (añadida aquí)
def verificar_tabla_campo_metadata():
    conn = None
    try:
        conn = mysql.connector.connect(
            host=MARIADB_HOST,
            user=MARIADB_USER,
            password=MARIADB_PASSWORD,
            database=MARIADB_DATABASE
        )
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS campo_metadata (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre_tabla VARCHAR(255) NOT NULL,
                nombre_columna VARCHAR(255) NOT NULL,
                tipo_campo VARCHAR(255) NOT NULL,
                opciones_lista TEXT,
                UNIQUE (nombre_tabla, nombre_columna)
            )
        """)
        conn.commit()
        print("✅ Tabla 'campo_metadata' verificada/creada correctamente.")
    except Exception as e:
        print(f"❌ Error al verificar/crear la tabla 'campo_metadata': {e}")
    finally:
        if conn:
            cursor.close()
            conn.close()

if __name__ == "__main__":
    print("Verificando base de datos 'crm' en MariaDB...")
    inicializar_db()
    verificar_tabla_campo_metadata()
    print("Proceso de inicialización de DB completado.")
