"""
TEST STANDALONE — Genera audio desde corte_*.txt. Flexible, cualquier ruta.
Lee llaves desde config/.env (nunca en args).

Uso:
    python 7_audio_custom.py --carpeta "/ruta/completa/a/carpeta"
"""
import argparse
import os
from pathlib import Path
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

env_path = Path(__file__).resolve().parent / "config" / ".env"
load_dotenv(env_path)

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")

if not ELEVENLABS_API_KEY or not ELEVENLABS_VOICE_ID:
    print("❌ Faltan ELEVENLABS_API_KEY o ELEVENLABS_VOICE_ID en config/.env")
    exit(1)

def main(carpeta_path, modelo="eleven_multilingual_v2"):
    carpeta = Path(carpeta_path)
    if not carpeta.exists():
        print(f"❌ Carpeta no existe: {carpeta}")
        return

    archivos = sorted(carpeta.glob("*.txt"))
    if not archivos:
        print(f"❌ No se encontraron archivos .txt en {carpeta}")
        return

    print(f"📂 Carpeta: {carpeta}")
    print(f"📄 Encontrados: {len(archivos)} archivos\n")

    caracteres_totales = 0
    cortes_data = []

    for archivo in archivos:
        texto = archivo.read_text(encoding="utf-8").strip()
        if texto:
            caracteres_totales += len(texto)
            try:
                partes = archivo.stem.split("_")
                num = int(partes[-1])
            except (ValueError, IndexError):
                print(f"⚠️ No se pudo extraer número de {archivo.name}")
                continue
            cortes_data.append({"num": num, "texto": texto})

    print(f"🔢 Caracteres: {caracteres_totales}")
    print(f"💰 Consumirá {caracteres_totales} caracteres de ElevenLabs\n")

    respuesta = input("¿Proceder? (s/n): ").strip().lower()
    if respuesta != "s":
        print("Cancelado.")
        return

    cliente = ElevenLabs(api_key=ELEVENLABS_API_KEY)
    generados = 0
    fallos = 0

    for corte in cortes_data:
        num = corte["num"]
        texto = corte["texto"]
        try:
            audio = cliente.text_to_speech.convert(
                voice_id=ELEVENLABS_VOICE_ID,
                model_id=modelo,
                text=texto,
                output_format="mp3_44100_192",
                voice_settings={
                    "stability": 0.30,
                    "similarity_boost": 0.75,
                    "style": 0.04,
                    "use_speaker_boost": True,
                    "speed": 1.0,
                },
            )
            ruta_mp3 = carpeta / f"corte_{num:02d}.mp3"
            with open(ruta_mp3, "wb") as f:
                for chunk in audio:
                    f.write(chunk)
            print(f"✅ Corte {num:02d}")
            generados += 1
        except Exception as e:
            print(f"❌ Corte {num:02d}: {e}")
            fallos += 1

    print(f"\n✅ {generados}/{len(cortes_data)} generados en {carpeta}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--carpeta", type=str, required=True)
    p.add_argument("--modelo", type=str, default="eleven_multilingual_v2")
    args = p.parse_args()
    main(args.carpeta, args.modelo)