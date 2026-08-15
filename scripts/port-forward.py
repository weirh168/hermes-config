#!/usr/bin/env python3
"""WSL端口转发守护：让 Windows 能通过 localhost:8648 访问 Hermes Studio"""
import socket, threading, sys, time, os, signal

TARGET_PORT = 8648
LISTEN_PORT = 8648
PID_FILE = os.path.expanduser("~/.hermes/port-forward.pid")

def forward(src, dst):
    try:
        while True:
            data = src.recv(4096)
            if not data:
                break
            dst.sendall(data)
    except:
        pass
    finally:
        src.close()
        dst.close()

def handle_client(client_sock):
    try:
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.settimeout(5)
        server_sock.connect(('0.0.0.0', TARGET_PORT))
        threading.Thread(target=forward, args=(client_sock, server_sock), daemon=True).start()
        threading.Thread(target=forward, args=(server_sock, client_sock), daemon=True).start()
    except Exception as e:
        client_sock.close()

def main():
    # 写PID
    with open(PID_FILE, 'w') as f:
        f.write(str(os.getpid()))

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('127.0.0.1', LISTEN_PORT))
    server.listen(50)
    print(f"✅ 端口转发: 127.0.0.1:{LISTEN_PORT} → 0.0.0.0:{TARGET_PORT}")
    print(f"   从Windows浏览器访问: http://localhost:{LISTEN_PORT}")

    while True:
        try:
            client, addr = server.accept()
            threading.Thread(target=handle_client, args=(client,), daemon=True).start()
        except:
            break

if __name__ == '__main__':
    main()
