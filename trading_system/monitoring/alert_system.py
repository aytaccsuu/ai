"""
Telegram Notification System
Sends real-time alerts about trading signals, positions, and system status
"""

import asyncio
import aiohttp
import logging
from datetime import datetime
from typing import Dict, Optional, List
from dataclasses import dataclass
from enum import Enum
import json

logger = logging.getLogger(__name__)


class AlertType(Enum):
    """Alert types"""
    SIGNAL = "📊 Signal"
    TRADE = "💹 Trade"
    RISK = "⚠️ Risk"
    ERROR = "❌ Error"
    INFO = "ℹ️ Info"
    PROFIT = "🎉 Profit"
    LOSS = "📉 Loss"


@dataclass
class TelegramAlert:
    """Alert message structure"""
    type: AlertType
    title: str
    message: str
    details: Optional[Dict] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

    def format_message(self) -> str:
        """Format alert message for Telegram"""
        msg = f"{self.type.value}\n"
        msg += f"<b>{self.title}</b>\n"
        msg += f"{self.message}\n\n"

        if self.details:
            for key, value in self.details.items():
                key_display = key.replace('_', ' ').title()
                msg += f"• {key_display}: <code>{value}</code>\n"

        msg += f"\n<i>{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</i>"
        return msg


class TelegramNotifier:
    """Sends alerts to Telegram"""

    def __init__(self, bot_token: str, chat_id: str):
        """
        Initialize Telegram notifier

        Args:
            bot_token: Telegram bot API token
            chat_id: Chat/Channel ID to send messages to
        """
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{bot_token}"
        self.session = None
        self.message_queue = []

        logger.info(f"✅ Telegram Notifier initialized for chat {chat_id[:5]}***")

    async def init(self):
        """Initialize async session"""
        if self.session is None:
            self.session = aiohttp.ClientSession()
            
            # Test connection
            try:
                await self.send_message("🚀 AI Trading System Started")
                logger.info("✅ Telegram connection verified")
            except Exception as e:
                logger.warning(f"⚠️ Telegram connection test failed: {e}")

    async def close(self):
        """Close session"""
        if self.session:
            await self.session.close()

    async def send_message(self, text: str, parse_mode: str = "HTML") -> bool:
        """
        Send text message to Telegram

        Args:
            text: Message text
            parse_mode: HTML or Markdown

        Returns:
            True if sent successfully
        """
        if self.session is None:
            await self.init()

        try:
            payload = {
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": parse_mode,
                "disable_web_page_preview": True
            }

            async with self.session.post(
                f"{self.api_url}/sendMessage",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                if resp.status == 200:
                    logger.debug(f"✅ Telegram message sent")
                    return True
                else:
                    logger.error(f"❌ Telegram API error: {resp.status}")
                    return False

        except asyncio.TimeoutError:
            logger.warning("⚠️ Telegram API timeout")
            return False
        except Exception as e:
            logger.error(f"❌ Failed to send Telegram message: {e}")
            return False

    async def send_alert(self, alert: TelegramAlert) -> bool:
        """Send formatted alert"""
        message = alert.format_message()
        return await self.send_message(message)

    async def send_signal_alert(
        self,
        symbol: str,
        signal: str,
        confidence: float,
        price: float,
        reasoning: str
    ) -> bool:
        """Send trading signal alert"""
        emoji = "🟢" if signal == "BUY" else "🔴" if signal == "SELL" else "⚪"

        alert = TelegramAlert(
            type=AlertType.SIGNAL,
            title=f"{emoji} {signal} Signal - {symbol}",
            message=f"New {signal} signal at ${price:,.2f}",
            details={
                "symbol": symbol,
                "signal": signal,
                "confidence": f"{confidence:.1%}",
                "price": f"${price:,.2f}",
                "reasoning": reasoning[:100]
            }
        )
        return await self.send_alert(alert)

    async def send_trade_alert(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        order_id: str,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> bool:
        """Send trade execution alert"""
        emoji = "📈" if side.upper() == "BUY" else "📉"

        details = {
            "symbol": symbol,
            "side": side,
            "quantity": f"{quantity:.4f}",
            "price": f"${price:,.2f}",
            "order_id": order_id
        }

        if stop_loss:
            details["stop_loss"] = f"${stop_loss:,.2f}"
        if take_profit:
            details["take_profit"] = f"${take_profit:,.2f}"

        alert = TelegramAlert(
            type=AlertType.TRADE,
            title=f"{emoji} {side.upper()} Order Executed",
            message=f"{quantity:.4f} {symbol.split('/')[0]} @ ${price:,.2f}",
            details=details
        )
        return await self.send_alert(alert)

    async def send_risk_alert(
        self,
        symbol: str,
        risk_type: str,
        message: str,
        risk_score: float,
        action_taken: str
    ) -> bool:
        """Send risk warning alert"""
        alert = TelegramAlert(
            type=AlertType.RISK,
            title=f"🛑 Risk Alert - {risk_type}",
            message=message,
            details={
                "symbol": symbol,
                "risk_type": risk_type,
                "risk_score": f"{risk_score:.2f}/1.00",
                "action": action_taken
            }
        )
        return await self.send_alert(alert)

    async def send_pnl_alert(
        self,
        symbol: str,
        pnl: float,
        pnl_pct: float,
        position_size: float
    ) -> bool:
        """Send PnL update alert"""
        is_profit = pnl >= 0
        alert_type = AlertType.PROFIT if is_profit else AlertType.LOSS
        emoji = "✅" if is_profit else "⚠️"

        alert = TelegramAlert(
            type=alert_type,
            title=f"{emoji} PnL Update - {symbol}",
            message=f"Position P&L: ${abs(pnl):,.2f} ({pnl_pct:+.2f}%)",
            details={
                "symbol": symbol,
                "pnl": f"${pnl:+,.2f}",
                "pnl_percent": f"{pnl_pct:+.2f}%",
                "position_size": f"{position_size:.4f}"
            }
        )
        return await self.send_alert(alert)

    async def send_emergency_shutdown(self, reason: str) -> bool:
        """Send emergency shutdown alert"""
        alert = TelegramAlert(
            type=AlertType.ERROR,
            title="🚨 EMERGENCY SHUTDOWN",
            message=f"System automatically stopped trading!\n{reason}",
            details={
                "timestamp": datetime.now().isoformat(),
                "action": "Manual restart required"
            }
        )
        return await self.send_alert(alert)

    async def send_system_status(
        self,
        status: str,
        balance: float,
        total_pnl: float,
        open_positions: int,
        total_trades: int,
        win_rate: float
    ) -> bool:
        """Send system status update"""
        status_emoji = "🟢" if status == "running" else "🔴"

        alert = TelegramAlert(
            type=AlertType.INFO,
            title=f"{status_emoji} System Status Update",
            message=f"Trading system is {status.upper()}",
            details={
                "balance": f"${balance:,.2f}",
                "total_pnl": f"${total_pnl:+,.2f}",
                "positions": open_positions,
                "trades": total_trades,
                "win_rate": f"{win_rate:.1f}%"
            }
        )
        return await self.send_alert(alert)


class AlertManager:
    """Manages multiple notification channels"""

    def __init__(self, telegram_token: Optional[str] = None, telegram_chat: Optional[str] = None):
        self.telegram: Optional[TelegramNotifier] = None

        if telegram_token and telegram_chat:
            self.telegram = TelegramNotifier(telegram_token, telegram_chat)

        logger.info("✅ Alert Manager initialized")

    async def init(self):
        """Initialize all notifiers"""
        if self.telegram:
            await self.telegram.init()

    async def close(self):
        """Close all notifiers"""
        if self.telegram:
            await self.telegram.close()

    async def send_signal_alert(
        self,
        symbol: str,
        signal: str,
        confidence: float,
        price: float,
        reasoning: str
    ):
        """Send signal alert to all channels"""
        tasks = []

        if self.telegram:
            tasks.append(
                self.telegram.send_signal_alert(symbol, signal, confidence, price, reasoning)
            )

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def send_trade_alert(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        order_id: str,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ):
        """Send trade alert to all channels"""
        tasks = []

        if self.telegram:
            tasks.append(
                self.telegram.send_trade_alert(
                    symbol, side, quantity, price, order_id, stop_loss, take_profit
                )
            )

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def send_risk_alert(
        self,
        symbol: str,
        risk_type: str,
        message: str,
        risk_score: float,
        action_taken: str
    ):
        """Send risk alert to all channels"""
        tasks = []

        if self.telegram:
            tasks.append(
                self.telegram.send_risk_alert(symbol, risk_type, message, risk_score, action_taken)
            )

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def send_pnl_alert(
        self,
        symbol: str,
        pnl: float,
        pnl_pct: float,
        position_size: float
    ):
        """Send PnL alert to all channels"""
        tasks = []

        if self.telegram:
            tasks.append(self.telegram.send_pnl_alert(symbol, pnl, pnl_pct, position_size))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def send_emergency_shutdown(self, reason: str):
        """Send emergency shutdown alert to all channels"""
        tasks = []

        if self.telegram:
            tasks.append(self.telegram.send_emergency_shutdown(reason))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def send_system_status(
        self,
        status: str,
        balance: float,
        total_pnl: float,
        open_positions: int,
        total_trades: int,
        win_rate: float
    ):
        """Send system status to all channels"""
        tasks = []

        if self.telegram:
            tasks.append(
                self.telegram.send_system_status(
                    status, balance, total_pnl, open_positions, total_trades, win_rate
                )
            )

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def send_custom_alert(
        self,
        title: str,
        message: str,
        level: str = "INFO"
    ):
        """Send custom alert message to all channels"""
        if self.telegram:
            # Map level to AlertType
            alert_type_map = {
                "INFO": AlertType.INFO,
                "ERROR": AlertType.ERROR,
                "SIGNAL": AlertType.SIGNAL,
                "TRADE": AlertType.TRADE,
                "RISK": AlertType.RISK,
                "PROFIT": AlertType.PROFIT,
                "LOSS": AlertType.LOSS
            }
            
            alert_type = alert_type_map.get(level.upper(), AlertType.INFO)
            
            alert = TelegramAlert(
                type=alert_type,
                title=title,
                message=message
            )
            
            await self.telegram.send_alert(alert)

    def send_alert(self, title: str, message: str):
        """Synchronous wrapper for send_custom_alert (for backward compatibility)"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is already running, create a task
                asyncio.create_task(self.send_custom_alert(title, message, "INFO"))
            else:
                # If no loop is running, run it
                loop.run_until_complete(self.send_custom_alert(title, message, "INFO"))
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
