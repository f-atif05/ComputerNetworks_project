import socket
import sys
import time

PORT = 9000


def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <server_ip> [message]")
        sys.exit(1)
    ip = sys.argv[1]
    msg = sys.argv[2] if len(sys.argv) > 2 else "hello"

    try:
        with socket.create_connection((ip, PORT), timeout=5) as s:
            print(f"Connected from {s.getsockname()} to {s.getpeername()}")
            s.sendall(msg.encode())
            
            print("Server replied:", s.recv(1024).decode())
            time.sleep(30)
    except ConnectionRefusedError:
        print("Connection refused.")
    except OSError as e:
        print("Error:", e)


if __name__ == "__main__":
    main()