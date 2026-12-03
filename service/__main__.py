import argparse
from http.server import ThreadingHTTPServer

from .server import HealthHandler


def main():
    parser = argparse.ArgumentParser(description="Run the local health-check service.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), HealthHandler) as server:
        print(f"GET http://127.0.0.1:{server.server_port}/healthz", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
