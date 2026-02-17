#!/usr/bin/env python3
"""
AI Destekli Trading Dashboard API
Ollama entegrasyonu ile gerçek zamanlı AI önerileri
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict
import logging

try:
    from ai_assistant import LocalAIAssistant
except ImportError:
    LocalAIAssistant = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Trading API")

# CORS ayarları
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global AI instance
ai_assistant = None

def get_ai():
    """AI asistanı al veya oluştur"""
    global ai_assistant
    if ai_assistant is None and LocalAIAssistant:
        try:
            ai_assistant = LocalAIAssistant()
            if ai_assistant.available:
                logger.info("✅ AI asistan başlatıldı")
            else:
                logger.warning("⚠️ AI servisi kullanılamıyor")
        except Exception as e:
            logger.error(f"❌ AI başlatma hatası: {e}")
    return ai_assistant


class MarketAnalysisRequest(BaseModel):
    """Piyasa analizi isteği"""
    coin_data: Dict
    

class ChatRequest(BaseModel):
    """Sohbet isteği"""
    message: str


class SignalAnalysisRequest(BaseModel):
    """Sinyal analizi isteği"""
    signal_data: Dict


@app.get("/")
async def root():
    """API ana sayfa"""
    return {
        "service": "AI Trading API",
        "version": "1.0.0",
        "ai_status": "available" if (get_ai() and get_ai().available) else "unavailable",
        "endpoints": {
            "/ai/status": "AI servis durumu",
            "/ai/chat": "AI ile sohbet",
            "/ai/analyze/market": "Piyasa analizi",
            "/ai/analyze/signal": "Sinyal analizi",
            "/ai/summary": "Piyasa özeti"
        }
    }


@app.get("/ai/status")
async def ai_status():
    """AI servis durumunu kontrol et"""
    ai = get_ai()
    
    if ai is None:
        return {
            "available": False,
            "message": "AI modülü yüklenmedi",
            "models": []
        }
    
    return {
        "available": ai.available,
        "model": ai.model,
        "models": ai.list_models() if ai.available else [],
        "message": "AI servisi çalışıyor" if ai.available else "Ollama servisi çalışmıyor"
    }


@app.post("/ai/chat")
async def chat(request: ChatRequest):
    """AI ile sohbet et"""
    ai = get_ai()
    
    if not ai or not ai.available:
        raise HTTPException(
            status_code=503,
            detail="AI servisi kullanılamıyor. Lütfen Ollama'yı başlatın."
        )
    
    try:
        response = ai.chat(request.message)
        return {
            "success": True,
            "response": response,
            "model": ai.model
        }
    except Exception as e:
        logger.error(f"Chat hatası: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ai/analyze/market")
async def analyze_market(request: MarketAnalysisRequest):
    """Piyasa verilerini AI ile analiz et"""
    ai = get_ai()
    
    if not ai or not ai.available:
        return {
            "success": False,
            "analysis": "AI servisi kullanılamıyor",
            "recommendation": "BEKLE"
        }
    
    try:
        analysis = ai.analyze_market_data(request.coin_data)
        
        # Öneriyi çıkar (basit parsing)
        recommendation = "BEKLE"
        if "AL" in analysis.upper() or "BUY" in analysis.upper():
            recommendation = "AL"
        elif "SAT" in analysis.upper() or "SELL" in analysis.upper():
            recommendation = "SAT"
        
        return {
            "success": True,
            "analysis": analysis,
            "recommendation": recommendation,
            "model": ai.model
        }
    except Exception as e:
        logger.error(f"Market analiz hatası: {e}")
        return {
            "success": False,
            "analysis": f"Analiz hatası: {str(e)}",
            "recommendation": "BEKLE"
        }


@app.post("/ai/analyze/signal")
async def analyze_signal(request: SignalAnalysisRequest):
    """Trading sinyalini AI ile analiz et"""
    ai = get_ai()
    
    if not ai or not ai.available:
        return {
            "success": False,
            "analysis": "AI servisi kullanılamıyor"
        }
    
    try:
        analysis = ai.analyze_trading_signal(request.signal_data)
        return {
            "success": True,
            "analysis": analysis,
            "model": ai.model
        }
    except Exception as e:
        logger.error(f"Signal analiz hatası: {e}")
        return {
            "success": False,
            "analysis": f"Analiz hatası: {str(e)}"
        }


@app.get("/ai/summary")
async def market_summary(
    btc: Optional[float] = None,
    eth: Optional[float] = None,
    bnb: Optional[float] = None,
    sol: Optional[float] = None,
    xrp: Optional[float] = None
):
    """Piyasa özeti oluştur"""
    ai = get_ai()
    
    if not ai or not ai.available:
        return {
            "success": False,
            "summary": "AI servisi kullanılamıyor"
        }
    
    # Fiyatları topla
    prices = {}
    if btc: prices["BTC"] = btc
    if eth: prices["ETH"] = eth
    if bnb: prices["BNB"] = bnb
    if sol: prices["SOL"] = sol
    if xrp: prices["XRP"] = xrp
    
    if not prices:
        return {
            "success": False,
            "summary": "Fiyat bilgisi bulunamadı"
        }
    
    try:
        summary = ai.get_market_summary(prices)
        return {
            "success": True,
            "summary": summary,
            "prices": prices,
            "model": ai.model
        }
    except Exception as e:
        logger.error(f"Summary hatası: {e}")
        return {
            "success": False,
            "summary": f"Özet oluşturulamadı: {str(e)}"
        }


@app.on_event("startup")
async def startup_event():
    """Uygulama başlangıcında AI'ı başlat"""
    logger.info("🚀 AI Trading API başlatılıyor...")
    ai = get_ai()
    if ai and ai.available:
        logger.info(f"✅ AI hazır: {ai.model}")
    else:
        logger.warning("⚠️ AI servisi kullanılamıyor - Ollama'yı başlatın")


if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("🤖 AI TRADING API")
    print("=" * 60)
    print("📡 API: http://localhost:8001")
    print("📚 Docs: http://localhost:8001/docs")
    print("=" * 60)
    print()
    
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
