import sys
import json
import os
import tempfile
from flask import Flask, request, jsonify, send_file
from faster_whisper import WhisperModel
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from peft import PeftModel
from gtts import gTTS

app = Flask(__name__)

NLLB_TO_GTTS = {
    "eng_Latn": "en",
    "spa_Latn": "es",
    "amh_Ethi": "am",
    "uzb_Latn": "uz",
}

print("Loading transcription model...", file=sys.stderr)
whisper_model = WhisperModel("distil-large-v3", device="cpu", compute_type="int8")
print("Loading translation model...", file=sys.stderr)
tokenizer = AutoTokenizer.from_pretrained("facebook/nllb-200-distilled-600M")
base_model = AutoModelForSeq2SeqLM.from_pretrained("facebook/nllb-200-distilled-600M")
lora_model = PeftModel.from_pretrained(base_model, "rob-wav/nllb-multi-lora-adapter-v2")
lora_model.eval()
print("Pipeline ready", file=sys.stderr)

def translate(text, source_lang, target_lang):
    inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=512)
    target_lang_id = tokenizer.convert_tokens_to_ids(target_lang)
    outputs = lora_model.generate(
        **inputs,
        forced_bos_token_id=target_lang_id,
        max_length=512
    )
    return tokenizer.batch_decode(outputs, skip_special_tokens=True)[0]

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

@app.route("/translate", methods=["POST"])
def translate_audio():
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400

    source_lang = request.form.get("source_lang", "eng_Latn")
    target_lang = request.form.get("target_lang", "spa_Latn")

    audio_file = request.files["audio"]
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        audio_file.save(tmp.name)
        tmp_path = tmp.name

    try:
        segments, info = whisper_model.transcribe(
            tmp_path, beam_size=5, condition_on_previous_text=False
        )
        full_text = " ".join([s.text.strip() for s in segments])
        translated_text = translate(full_text, source_lang, target_lang)
        gtts_lang = NLLB_TO_GTTS.get(target_lang, "en")
        tts = gTTS(text=translated_text, lang=gtts_lang)
        out_path = tmp_path.replace(".wav", ".mp3")
        tts.save(out_path)
        return send_file(out_path, mimetype="audio/mpeg",
                        as_attachment=True, download_name="translated.mp3",
                        max_age=0)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        os.unlink(tmp_path)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)