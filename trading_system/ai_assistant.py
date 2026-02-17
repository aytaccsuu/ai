import requests
import json
import logging
import os
import time
from typing import Optional
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

# Logger yapılandırması
logger = logging.getLogger("AIAssistant")

class AIAssistant:
    def __init__(self):
        """AI Asistanı Başlat (Hybrid: Cloud -> Local)"""
        # API Keys
        # API Keys - Disabled for Local Mode
        self.anthropic_key = None
        self.openai_key = None
        self.gemini_key = None
        # Groq API Key Rotation - Disabled
        self.groq_keys = []
        
        self.current_groq_key_index = 0
        self.groq_key = None
        self._groq_key_cooldowns = {}
        self.ollama_url = "http://localhost:11434"
        
        # Models
        self.local_model_primary = "deepseek-r1:8b"
        self.local_model_fallback = "tinyllama"
        
        self.available_providers = []
        
        # Smart Fallback State
        self.force_local_mode = True # Enforce local mode
        self.local_mode_start_time = 0
        self.LOCAL_MODE_DURATION = 999999 # Forever
        
        self._check_providers()

    def _check_providers(self):
        """Hangi servislerin aktif olduğunu kontrol et"""
        # Local Check (Primary)
        try:
            requests.get(f"{self.ollama_url}/api/tags", timeout=2)
            self.available_providers.append('local')
            logger.info("✅ Lokal AI (Ollama) aktif.")
        except:
            logger.warning("⚠️ Lokal AI (Ollama) bulunamadı.")
            
    def _test_groq_keys(self):
        """Disabled for Local Mode"""
        pass


    def generate(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.5) -> str:
        """
        AI Yanıt Üretimi - SADECE LOCAL (DeepSeek-R1)
        Kullanıcı isteği üzerine tüm Cloud API'ler devre dışı bırakıldı.
        """
        
        # Sadece DeepSeek-R1 kullan
        try:
            logger.info(f"🧠 DeepSeek-R1 ({self.local_model_primary}) çalışıyor...")
            return self._call_ollama(self.local_model_primary, prompt, system_prompt, temperature, timeout=120)
        except Exception as e:
            logger.error(f"❌ DeepSeek-R1 Hatası: {e}")
            # Fallback to TinyLlama if DeepSeek fails
            try:
                logger.warning(f"⚠️ DeepSeek başarısız, TinyLlama deneniyor...")
                return self._call_ollama(self.local_model_fallback, prompt, system_prompt, temperature, timeout=60)
            except Exception as e2:
                return f"[KARAR: WAIT] | [REASON: Local AI Failed: {e}]"

    # Cloud API methods removed for FORCE LOCAL mode

    def _call_ollama(self, model, prompt, system_prompt, temperature, timeout):
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,  # Daha deterministik yanıtlar için düşürüldü
                "num_ctx": 2048,     # Context window artırıldı
                "num_predict": 200   # Daha uzun yanıtlar için artırıldı
            }
        }
        if system_prompt: payload["system"] = system_prompt
        
        resp = requests.post(f"{self.ollama_url}/api/generate", json=payload, timeout=timeout)
        if resp.status_code == 200:
            response_text = resp.json()['response']
            
            # DeepSeek-R1 "Deep Research" (Thinking) Handling
            if "<think>" in response_text:
                import re
                # Extract and log thoughts
                thoughts = re.findall(r'<think>(.*?)</think>', response_text, flags=re.DOTALL)
                for thought in thoughts:
                    logger.info(f"🧠 DeepSeek Düşünüyor:\n{thought.strip()}")
                
                # Remove thoughts from final response to ensure valid JSON
                response_text = re.sub(r'<think>.*?</think>', '', response_text, flags=re.DOTALL).strip()
                
            return response_text
        raise Exception(f"Ollama Status {resp.status_code}")

    # Groq methods removed for FORCE LOCAL mode
