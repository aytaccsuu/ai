"""
Virtual Exchange for Paper Trading
Simulates real exchange without using real money
"""

from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"


class OrderSide(Enum):
    BUY = "buy"
    SELL = "sell"


class OrderStatus(Enum):
    PENDING = "pending"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class Order:
    """Order representation"""
    order_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None  # None for market orders
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    average_fill_price: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    filled_at: Optional[datetime] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None


@dataclass
class Position:
    """Open position"""
    position_id: str
    symbol: str
    side: str  # LONG or SHORT
    entry_price: float
    quantity: float
    current_price: float
    unrealized_pnl: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    opened_at: datetime = field(default_factory=datetime.now)


@dataclass
class Trade:
    """Completed trade record"""
    trade_id: str
    symbol: str
    side: str
    entry_price: float
    exit_price: float
    quantity: float
    pnl: float
    pnl_pct: float
    fees: float
    opened_at: datetime
    closed_at: datetime
    duration_hours: float
    is_winner: bool


class VirtualExchange:
    """
    Simulates a cryptocurrency exchange for paper trading
    """

    def __init__(self, initial_balance: float = 10000, fee_pct: float = 0.04):
        """
        Args:
            initial_balance: Starting capital in USD
            fee_pct: Trading fee percentage (0.04 = 0.04%)
        """
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.fee_pct = fee_pct

        # Trading state
        self.orders: Dict[str, Order] = {}
        self.positions: Dict[str, Position] = {}
        self.trade_history: List[Trade] = []

        # Counters
        self.order_counter = 0
        self.position_counter = 0
        self.trade_counter = 0

        # Statistics
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_fees_paid = 0.0

        logger.info(f"Virtual Exchange initialized with ${initial_balance:,.2f}")

    def create_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: Optional[float] = None,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> Order:
        """Create a new order"""
        self.order_counter += 1
        order_id = f"ORDER_{self.order_counter:06d}"

        order = Order(
            order_id=order_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_loss=stop_loss,
            take_profit=take_profit
        )

        self.orders[order_id] = order

        logger.info(
            f"Order created: {order_id} - {side.value.upper()} {quantity} {symbol} "
            f"@ {price if price else 'MARKET'}"
        )

        return order

    def execute_order(self, order_id: str, current_price: float) -> bool:
        """
        Execute an order at current market price

        Args:
            order_id: Order ID
            current_price: Current market price

        Returns:
            True if executed successfully
        """
        order = self.orders.get(order_id)

        if not order:
            logger.error(f"Order {order_id} not found")
            return False

        if order.status != OrderStatus.PENDING:
            logger.warning(f"Order {order_id} is not pending: {order.status}")
            return False

        # Check if price is acceptable for limit orders
        if order.order_type == OrderType.LIMIT and order.price:
            if order.side == OrderSide.BUY and current_price > order.price:
                logger.debug(f"Limit BUY price not met: {current_price} > {order.price}")
                return False
            elif order.side == OrderSide.SELL and current_price < order.price:
                logger.debug(f"Limit SELL price not met: {current_price} < {order.price}")
                return False

        # Calculate costs
        order_value = order.quantity * current_price
        fee = order_value * (self.fee_pct / 100)
        total_cost = order_value + fee

        # Check if we have enough balance
        if order.side == OrderSide.BUY:
            if total_cost > self.balance:
                logger.warning(
                    f"Insufficient balance: ${self.balance:.2f} < ${total_cost:.2f}"
                )
                order.status = OrderStatus.REJECTED
                return False

            # Deduct from balance
            self.balance -= total_cost

        # Mark order as filled
        order.status = OrderStatus.FILLED
        order.filled_quantity = order.quantity
        order.average_fill_price = current_price
        order.filled_at = datetime.now()

        self.total_fees_paid += fee

        # Create position
        self._create_position_from_order(order, current_price)

        logger.info(
            f"Order executed: {order_id} - "
            f"{order.quantity} {order.symbol} @ ${current_price:.2f} "
            f"(fee: ${fee:.2f})"
        )

        return True

    def _create_position_from_order(self, order: Order, entry_price: float):
        """Create a position from a filled order"""
        self.position_counter += 1
        position_id = f"POS_{self.position_counter:06d}"

        position = Position(
            position_id=position_id,
            symbol=order.symbol,
            side='LONG' if order.side == OrderSide.BUY else 'SHORT',
            entry_price=entry_price,
            quantity=order.quantity,
            current_price=entry_price,
            unrealized_pnl=0.0,
            stop_loss=order.stop_loss,
            take_profit=order.take_profit
        )

        self.positions[position_id] = position

        logger.info(f"Position opened: {position_id} - {position.side} {position.quantity} {position.symbol}")

    def update_positions(self, symbol: str, current_price: float):
        """Update all positions with current price"""
        for position in self.positions.values():
            if position.symbol == symbol:
                position.current_price = current_price

                # Calculate unrealized PnL
                if position.side == 'LONG':
                    pnl = (current_price - position.entry_price) * position.quantity
                else:  # SHORT
                    pnl = (position.entry_price - current_price) * position.quantity

                position.unrealized_pnl = pnl

                # Check stop-loss and take-profit
                if position.stop_loss and current_price <= position.stop_loss:
                    logger.warning(
                        f"Stop-loss triggered for {position.position_id} @ ${current_price:.2f}"
                    )
                    self.close_position(position.position_id, current_price, 'stop_loss')

                elif position.take_profit and current_price >= position.take_profit:
                    logger.info(
                        f"Take-profit triggered for {position.position_id} @ ${current_price:.2f}"
                    )
                    self.close_position(position.position_id, current_price, 'take_profit')

    def close_position(
        self,
        position_id: str,
        exit_price: float,
        reason: str = 'manual'
    ) -> Optional[Trade]:
        """Close a position and record the trade"""
        position = self.positions.get(position_id)

        if not position:
            logger.error(f"Position {position_id} not found")
            return None

        # Calculate PnL
        if position.side == 'LONG':
            pnl = (exit_price - position.entry_price) * position.quantity
        else:  # SHORT
            pnl = (position.entry_price - exit_price) * position.quantity

        # Calculate fees
        exit_value = position.quantity * exit_price
        fee = exit_value * (self.fee_pct / 100)
        net_pnl = pnl - fee

        # Add to balance
        self.balance += exit_value + net_pnl
        self.total_fees_paid += fee

        # Calculate percentage
        pnl_pct = (pnl / (position.entry_price * position.quantity)) * 100

        # Record trade
        self.trade_counter += 1
        trade = Trade(
            trade_id=f"TRADE_{self.trade_counter:06d}",
            symbol=position.symbol,
            side=position.side,
            entry_price=position.entry_price,
            exit_price=exit_price,
            quantity=position.quantity,
            pnl=net_pnl,
            pnl_pct=pnl_pct,
            fees=fee,
            opened_at=position.opened_at,
            closed_at=datetime.now(),
            duration_hours=(datetime.now() - position.opened_at).total_seconds() / 3600,
            is_winner=net_pnl > 0
        )

        self.trade_history.append(trade)

        # Update statistics
        self.total_trades += 1
        if trade.is_winner:
            self.winning_trades += 1
        else:
            self.losing_trades += 1

        # Remove position
        del self.positions[position_id]

        logger.info(
            f"Position closed: {position_id} - "
            f"PnL: ${net_pnl:.2f} ({pnl_pct:.2f}%) - Reason: {reason}"
        )

        return trade

    def get_account_summary(self) -> Dict:
        """Get account summary"""
        total_unrealized_pnl = sum(p.unrealized_pnl for p in self.positions.values())
        total_equity = self.balance + total_unrealized_pnl

        total_pnl = total_equity - self.initial_balance
        total_pnl_pct = (total_pnl / self.initial_balance) * 100

        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0

        return {
            'balance': self.balance,
            'total_equity': total_equity,
            'unrealized_pnl': total_unrealized_pnl,
            'total_pnl': total_pnl,
            'total_pnl_pct': total_pnl_pct,
            'open_positions': len(self.positions),
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': win_rate,
            'total_fees_paid': self.total_fees_paid
        }

    def export_trades(self, filepath: str):
        """Export trade history to JSON"""
        trades_data = [
            {
                'trade_id': t.trade_id,
                'symbol': t.symbol,
                'side': t.side,
                'entry_price': t.entry_price,
                'exit_price': t.exit_price,
                'quantity': t.quantity,
                'pnl': t.pnl,
                'pnl_pct': t.pnl_pct,
                'fees': t.fees,
                'opened_at': t.opened_at.isoformat(),
                'closed_at': t.closed_at.isoformat(),
                'duration_hours': t.duration_hours,
                'is_winner': t.is_winner
            }
            for t in self.trade_history
        ]

        with open(filepath, 'w') as f:
            json.dump(trades_data, f, indent=2)

        logger.info(f"Exported {len(trades_data)} trades to {filepath}")


# Example usage
if __name__ == "__main__":
    # Create virtual exchange
    exchange = VirtualExchange(initial_balance=10000, fee_pct=0.04)

    # Create a buy order
    order = exchange.create_order(
        symbol='BTC/USDT',
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        quantity=0.1,
        stop_loss=42000,
        take_profit=45000
    )

    # Execute at current price
    exchange.execute_order(order.order_id, current_price=43000)

    # Simulate price movement
    exchange.update_positions('BTC/USDT', 43500)  # Profit
    exchange.update_positions('BTC/USDT', 44000)  # More profit

    # Close position
    pos_id = list(exchange.positions.keys())[0]
    exchange.close_position(pos_id, exit_price=44500, reason='manual')

    # Get summary
    summary = exchange.get_account_summary()
    print("\nAccount Summary:")
    print(f"  Balance: ${summary['balance']:,.2f}")
    print(f"  Total Equity: ${summary['total_equity']:,.2f}")
    print(f"  Total PnL: ${summary['total_pnl']:,.2f} ({summary['total_pnl_pct']:.2f}%)")
    print(f"  Trades: {summary['total_trades']} (Win rate: {summary['win_rate']:.1f}%)")
