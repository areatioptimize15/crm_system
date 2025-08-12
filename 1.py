import socket

HOST = '192.168.1.54'
PORT = 5038
USERNAME = 'amiuser'
PASSWORD = 'test123'

try:
    s = socket.socket()
    s.connect((HOST, PORT))
    banner = s.recv(1024).decode()
    print("✅ Conectado a:", banner.strip())

    login = (
        f'Action: Login\r\n'
        f'Username: {USERNAME}\r\n'
        f'Secret: {PASSWORD}\r\n\r\n'
    )
    s.send(login.encode())
    response = s.recv(1024).decode()
    print("📥 Respuesta del login:")
    print(response.strip())

    s.close()
except Exception as e:
    print("❌ Error:", e)
