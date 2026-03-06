import whisper
import torch
from gtts import gTTS
from googletrans import Translator
from django.core.files.base import ContentFile
from django.utils import timezone
import os
import tempfile

class AudioTranslationService:
    def __init__(self):
        self.whisper_model = whisper.load_model("base")
        self.translator = Translator()
        
    def transcribe_audio(self, audio_file_path):
        try:
            result = self.whisper_model.transcribe(audio_file_path)
            return result['text'], result.get('language', 'en')
        except Exception as e:
            print(f"Transcription error: {e}")
            return None, None
    
    def translate_text(self, text, target_language):
        try:
            result = self.translator.translate(text, dest=target_language)
            return result.text
        except Exception as e:
            print(f"Translation error: {e}")
            return None
    
    def text_to_speech(self, text, language_code):
        try:
            tts = gTTS(text=text, lang=language_code, slow=False)
            
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as tmp_file:
                tts.save(tmp_file.name)
                
                with open(tmp_file.name, 'rb') as f:
                    audio_content = f.read()
                
                os.unlink(tmp_file.name)
                
                return audio_content
        except Exception as e:
            print(f"TTS error: {e}")
            return None
    
    def process_audio_message(self, audio_message):
        if not audio_message.original_audio:
            return False
        
        try:
            audio_path = audio_message.original_audio.path
            
            transcribed_text, detected_language = self.transcribe_audio(audio_path)
            
            if not transcribed_text:
                return False
            
            audio_message.transcribed_text = transcribed_text
            audio_message.source_language = detected_language
            
            if audio_message.target_language != detected_language:
                translated_text = self.translate_text(transcribed_text, audio_message.target_language)
                if translated_text:
                    audio_message.translated_text = translated_text
                    
                    translated_audio_content = self.text_to_speech(
                        translated_text, 
                        audio_message.target_language
                    )
                    
                    if translated_audio_content:
                        filename = f"translated_{audio_message.id}.mp3"
                        audio_message.translated_audio.save(
                            filename, 
                            ContentFile(translated_audio_content)
                        )
            
            audio_message.is_processed = True
            audio_message.processed_at = timezone.now()
            audio_message.save()
            
            return True
            
        except Exception as e:
            print(f"Processing error: {e}")
            return False

audio_service = AudioTranslationService()
