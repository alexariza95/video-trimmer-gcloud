import os
import subprocess
import requests
from flask import Flask, request, jsonify
import telegram

app = Flask(__name__)

# --- CONFIGURACIÓN DE TELEGRAM ---
BOT_TOKEN = "8408851691:AAEfibPF1zosv07mGhbCJjdDRZ_7alEDwwU" 
CHAT_ID = "-1002153777626" # El ID del chat donde quieres enviar el clip

def is_valid_timestamp(ts):
    """Revisa si el timestamp es un número o un string que no esté vacío."""
    if ts is None: return False
    if isinstance(ts, (int, float)): return True
    if isinstance(ts, str) and ts.strip(): return True
    return False

@app.route('/trim-video', methods=['POST'])
def trim_video_handler():
    print("--- ¡NUEVA SOLICITUD RECIBIDA! ---", flush=True)
    
    try:
        data = request.json
        print(f"Datos Recibidos (raw): {repr(data)}", flush=True) 
    except Exception as e:
        print(f"Error al leer JSON: {e}", flush=True)
        return jsonify({"error": "Cuerpo de la solicitud no es un JSON válido."}), 400

    start_time = data.get('start_time')
    end_time = data.get('end_time')
    download_url = data.get('download_url')

    # Obtenemos el título. Si no viene, creamos uno por defecto.
    clip_title = data.get('clip_title')
    if not clip_title:
        clip_title = f"Clip de {start_time}s a {end_time}s"

    if not download_url:
        print("Error 400: Falta 'download_url'.", flush=True)
        return jsonify({"error": "Falta 'download_url'."}), 400
    if not is_valid_timestamp(start_time):
        print("Error 400: 'start_time' inválido.", flush=True)
        return jsonify({"error": "Parámetro 'start_time' inválido o vacío."}), 400
    if not is_valid_timestamp(end_time):
        print("Error 400: 'end_time' inválido.", flush=True)
        return jsonify({"error": "Parámetro 'end_time' inválido o vacío."}), 400
    
    print("Validación de datos: OK.", flush=True)
    
    input_path = '/tmp/original_video.mp4'
    output_path = f'/tmp/clip_{start_time}_{end_time}.mp4'

    try:
        print(f"Iniciando descarga desde: {download_url}", flush=True)
        with requests.get(download_url, stream=True) as r:
            r.raise_for_status()
            with open(input_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192): 
                    f.write(chunk)
        print("Video descargado con éxito.", flush=True)

        # --- RECORTAR VIDEO (SIN RE-COMPRESIÓN) ---
        print("Recortando video (sin re-compresión)...", flush=True)
        ffmpeg_command = [
            'ffmpeg',
            '-i', input_path,
            '-ss', str(start_time),
            '-to', str(end_time),
            '-c', 'copy',
            '-movflags', '+faststart',
            output_path
        ]
        
        print(f"Ejecutando FFMPEG: {' '.join(ffmpeg_command)}", flush=True)
        result = subprocess.run(ffmpeg_command, check=False, capture_output=True, text=True)

        # --- NUEVA COMPROBACIÓN DE TAMAÑO ---
        file_size = os.path.getsize(output_path)
        if file_size < 1024: # Si pesa menos de 1KB, es un error
           print(f"Error: FFMPEG generó un archivo demasiado pequeño ({file_size} bytes).", flush=True)
           raise Exception(f"FFMPEG generó un archivo inválido.")
      
        print(f"FFMPEG completado. Tamaño del clip: {file_size} bytes.", flush=True)
        # --- FIN DE LA COMPROBACIÓN ---
        
        if result.returncode != 0:
            print(f"¡ERROR DE FFMPEG! {result.stderr}", flush=True)
            raise Exception(f"FFMPEG falló: {result.stderr}")
            
        print("FFMPEG (compresión) completado.", flush=True)
        # --- FIN DE RE-COMPRESIÓN ---

        # 4. Subir el clip a Telegram
        print("Subiendo a Telegram...", flush=True)

        bot = telegram.Bot(token=BOT_TOKEN)

        with open(output_path, 'rb') as video_file:
            bot.send_video(
                chat_id=CHAT_ID,
                video=video_file,
                filename=f"clip-{start_time}-{end_time}.mp4",
                caption=clip_title,
                supports_streaming=True
            )
        print("Subida a Telegram completa. v3", flush=True)

        # 5. Limpieza
        os.remove(input_path)
        os.remove(output_path)

        # 6. Devolver éxito a Make.com
        return jsonify({
            "status": "success", 
            "message": f"Clip enviado a Telegram (Chat ID: {CHAT_ID})"
        }), 200

    except Exception as e:
        if os.path.exists(input_path): os.remove(input_path)
        if os.path.exists(output_path): os.remove(output_path)
        print(f"--- ERROR 500: {str(e)} ---", flush=True)
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=False, host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))