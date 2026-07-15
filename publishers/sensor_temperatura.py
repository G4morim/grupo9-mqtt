"""
Sensor de temperatura (PUBLISHER).
Responsável: Gabriel

Publica leituras simuladas em 'sensores/<sala>/temperatura' (QoS 1).
Recursos MQTT demonstrados:
  * Last Will Testament (LWT): se o sensor cair sem avisar, o broker publica
    'offline' (retido) no tópico de status automaticamente.
  * Status retido: ao conectar publica 'online' (retido) para que novos
    subscribers saibam na hora se o sensor está ativo.
  * Configuração por CLI/ambiente: broker, porta, sala e intervalo.
"""

import argparse
import json
import os
import random
import time

import paho.mqtt.client as mqtt


def parse_args():
    p = argparse.ArgumentParser(description="Sensor de temperatura MQTT")
    p.add_argument("--broker", default=os.getenv("MQTT_BROKER", "localhost"))
    p.add_argument("--porta", type=int, default=int(os.getenv("MQTT_PORTA", "1883")))
    p.add_argument("--sala", default=os.getenv("SALA", "sala1"))
    p.add_argument("--intervalo", type=float, default=float(os.getenv("INTERVALO_S", "2")))
    return p.parse_args()


def ao_conectar(client, userdata, flags, reason_code, properties):
    print(f"[sensor-temp] Conectado (rc={reason_code})")
    # Anuncia presença (retido) — sobrescreve qualquer 'offline' anterior.
    client.publish(userdata["status_topic"], "online", qos=1, retain=True)


def main():
    args = parse_args()
    topico = f"sensores/{args.sala}/temperatura"
    status_topic = f"{topico}/status"

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"sensor-temperatura-{args.sala}",
        userdata={"status_topic": status_topic},
    )
    client.on_connect = ao_conectar
    # Last Will: publicado pelo broker se a conexão cair sem disconnect().
    client.will_set(status_topic, payload="offline", qos=1, retain=True)

    try:
        client.connect(args.broker, args.porta, keepalive=60)
    except OSError as e:
        print(f"[sensor-temp] Falha ao conectar em {args.broker}:{args.porta}: {e}")
        return

    client.loop_start()
    try:
        while True:
            leitura = {
                "sensor": f"temp-{args.sala}",
                "valor": round(random.uniform(18.0, 34.0), 1),
                "unidade": "C",
                "timestamp": time.strftime("%H:%M:%S"),
            }
            payload = json.dumps(leitura)
            # QoS 1 = o broker confirma o recebimento (PUBACK)
            info = client.publish(topico, payload, qos=1)
            info.wait_for_publish()
            print(f"[sensor-temp] Publicado em '{topico}': {payload}")
            time.sleep(args.intervalo)
    except KeyboardInterrupt:
        print("\n[sensor-temp] Encerrando...")
    finally:
        # Saída limpa: anuncia 'offline' antes de desconectar.
        client.publish(status_topic, "offline", qos=1, retain=True).wait_for_publish()
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
