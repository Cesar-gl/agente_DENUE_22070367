import os
from dotenv import load_dotenv
from app.agente import AgenteDENUE

load_dotenv()


def main() -> None:
    max_raw = os.getenv("MAX_MENSAJES", "6")
    try:
        max_mensajes = int(max_raw)
    except ValueError:
        max_mensajes = 6

    agente = AgenteDENUE()
    enviados = 0

    print("Agente DENUE (Tampico y Ciudad Madero). Escribe 'salir' para terminar.")
    if max_mensajes > 0:
        print(f"Límite de mensajes en esta sesión: {max_mensajes}")

    while True:
        if max_mensajes > 0 and enviados >= max_mensajes:
            print(f"Has alcanzado el límite de {max_mensajes} mensajes.")
            break

        try:
            mensaje = input("\nTú: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nSaliendo...")
            break

        if not mensaje:
            continue
        if mensaje.lower() in {"salir", "exit", "quit"}:
            print("Hasta luego.")
            break

        enviados += 1
        try:
            respuesta = agente.preguntar(mensaje)
            print(f"\nAgente: {respuesta}")
        except Exception as exc:
            print(f"\nError al consultar el agente: {type(exc).__name__}")


if __name__ == "__main__":
    main()
