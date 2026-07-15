"""
Sensor de temperatura (PUBLISHER).
Responsável: Gabriel

Publica leituras simuladas em 'sensores/sala1/temperatura' (QoS 1) e demonstra
Last Will Testament (LWT): se o sensor cair sem avisar, o broker publica
'offline' (retido) no tópico de status; ao conectar publica 'online' (retido)
para que novos subscribers vejam o estado atual na hora que assinam.
"""

import json
import random
import time

import paho.mqtt.client as mqtt

BROKER = "localhost"
PORTA = 1883
TOPICO = "sensores/sala1/temperatura"
STATUS_TOPICO = f"{TOPICO}/status"
INTERVALO_S = 2


def ao_conectar(client, userdata, flags, reason_code, properties):
    print(f"[sensor-temp] Conectado ao broker {BROKER}:{PORTA} (rc={reason_code})")
    # Anuncia presença (retido) — sobrescreve qualquer 'offline' anterior.
    client.publish(STATUS_TOPICO, "online", qos=1, retain=True)


def main():
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="sensor-temperatura-sala1",
    )
    client.on_connect = ao_conectar
    # Last Will: publicado pelo broker se a conexão cair sem disconnect().
    client.will_set(STATUS_TOPICO, payload="offline", qos=1, retain=True)
    client.connect(BROKER, PORTA, keepalive=60)
    client.loop_start()

    try:
        while True:
            leitura = {
                "sensor": "temp-sala1",
                "valor": round(random.uniform(18.0, 34.0), 1),
                "unidade": "C",
                "timestamp": time.strftime("%H:%M:%S"),
            }
            payload = json.dumps(leitura)
            # QoS 1 = o broker confirma o recebimento (PUBACK)
            info = client.publish(TOPICO, payload, qos=1)
            info.wait_for_publish()
            print(f"[sensor-temp] Publicado em '{TOPICO}': {payload}")
            time.sleep(INTERVALO_S)
    except KeyboardInterrupt:
        print("\n[sensor-temp] Encerrando...")
    finally:
        # Saída limpa: anuncia 'offline' antes de desconectar.
        client.publish(STATUS_TOPICO, "offline", qos=1, retain=True).wait_for_publish()
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
