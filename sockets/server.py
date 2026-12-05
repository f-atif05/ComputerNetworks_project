import socket
import sys
import time
PORT = 9000


def get_own_ips():
    """Return the server's own IPs (loopback + LAN)."""
    ips = {"127.0.0.1"}
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except socket.gaierror:
        pass
    # Trick: find the IP used for outgoing traffic (no packet is sent)
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return ips


def main():
    host = sys.argv[1] if len(sys.argv) > 1 else "0.0.0.0"
    own_ips = get_own_ips()
    print(f"Own IPs: {sorted(own_ips)}")

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((host, PORT))
    srv.listen()
    print(f"Listening on {host}:{PORT}  (Ctrl+C to stop)")

    try:
        while True:
            conn, (ip, port) = srv.accept()
            with conn:
                print(f"Connected: {ip}:{port}")
                data = conn.recv(1024).decode(errors="replace")
                verdict = "LOCAL" if ip in own_ips else "REMOTE"
                print(f"  message={data!r} -> {verdict}")
                conn.sendall(verdict.encode())
                time.sleep(30)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        srv.close()


if __name__ == "__main__":
    main()