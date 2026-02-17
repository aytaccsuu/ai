"""
Data Validator
Validates and normalizes all incoming data before it's used by signal layer
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class DataValidator:
    """
    Validates data quality and consistency across all data sources
    """

    def __init__(self, config: Dict):
        self.config = config
        self.min_quality_score = config.get('min_quality_score', 0.8)
        self.max_latency_ms = config.get('max_latency_ms', 1000)

    def validate_market_data(self, df: pd.DataFrame) -> tuple[bool, float, str]:
        """
        Validate market data (OHLCV)

        Returns:
            (is_valid, quality_score, message)
        """
        if df is None or df.empty:
            return False, 0.0, "Empty dataframe"

        quality_score = 1.0
        issues = []

        # Check required columns
        required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            return False, 0.0, f"Missing columns: {missing_cols}"

        # Check for NaN values
        nan_count = df[required_cols].isnull().sum().sum()
        if nan_count > 0:
            nan_pct = nan_count / (len(df) * len(required_cols))
            quality_score -= nan_pct * 0.5
            issues.append(f"{nan_count} NaN values")

        # Check for invalid prices (zero or negative)
        invalid_prices = (
            (df['open'] <= 0).sum() +
            (df['high'] <= 0).sum() +
            (df['low'] <= 0).sum() +
            (df['close'] <= 0).sum()
        )
        if invalid_prices > 0:
            quality_score -= 0.3
            issues.append(f"{invalid_prices} invalid prices")

        # Check OHLC logic: high >= low, high >= open/close, low <= open/close
        invalid_ohlc = (
            (df['high'] < df['low']).sum() +
            (df['high'] < df['open']).sum() +
            (df['high'] < df['close']).sum() +
            (df['low'] > df['open']).sum() +
            (df['low'] > df['close']).sum()
        )
        if invalid_ohlc > 0:
            quality_score -= 0.2
            issues.append(f"{invalid_ohlc} OHLC logic violations")

        # Check volume
        if (df['volume'] < 0).any():
            quality_score -= 0.1
            issues.append("Negative volume detected")

        # Check timestamp continuity
        if len(df) > 1:
            df_sorted = df.sort_values('timestamp')
            if not df_sorted['timestamp'].is_monotonic_increasing:
                quality_score -= 0.1
                issues.append("Timestamp not monotonic")

        quality_score = max(0.0, quality_score)
        is_valid = quality_score >= self.min_quality_score

        message = "Valid" if is_valid else f"Quality issues: {', '.join(issues)}"

        if not is_valid:
            logger.warning(f"Market data validation failed: {message} (score: {quality_score:.2f})")

        return is_valid, quality_score, message

    def validate_news_data(self, news_items: list) -> tuple[bool, float, str]:
        """
        Validate news data

        Returns:
            (is_valid, quality_score, message)
        """
        if not news_items:
            return False, 0.0, "No news items"

        quality_score = 1.0
        issues = []

        valid_items = 0

        for item in news_items:
            # Check required fields
            if not hasattr(item, 'title') or not item.title:
                quality_score -= 0.1
                issues.append("Missing title")
                continue

            if not hasattr(item, 'sentiment_score'):
                quality_score -= 0.1
                issues.append("Missing sentiment")
                continue

            if not hasattr(item, 'trust_score') or item.trust_score < 0.5:
                quality_score -= 0.05
                issues.append("Low trust score")
                continue

            # Check timestamp freshness
            if hasattr(item, 'published_at'):
                age_hours = (datetime.now() - item.published_at).total_seconds() / 3600
                if age_hours > 48:  # News older than 48 hours
                    quality_score -= 0.05
                    issues.append("Stale news")

            valid_items += 1

        if valid_items == 0:
            return False, 0.0, "No valid news items"

        quality_score = max(0.0, quality_score)
        is_valid = quality_score >= self.min_quality_score

        message = f"Valid ({valid_items}/{len(news_items)} items)" if is_valid else \
                  f"Quality issues: {', '.join(set(issues))}"

        return is_valid, quality_score, message

    def validate_onchain_data(self, data: Any) -> tuple[bool, float, str]:
        """
        Validate on-chain data

        Returns:
            (is_valid, quality_score, message)
        """
        if data is None:
            return False, 0.0, "No on-chain data"

        quality_score = 1.0
        issues = []

        # Validate ExchangeFlow data
        if isinstance(data, dict):
            if not data:
                return False, 0.0, "Empty on-chain data"

            for exchange, flow in data.items():
                if not hasattr(flow, 'net_flow'):
                    quality_score -= 0.2
                    issues.append(f"Missing net_flow for {exchange}")

                if not hasattr(flow, 'timestamp'):
                    quality_score -= 0.1
                    issues.append(f"Missing timestamp for {exchange}")

        # Validate NetworkMetrics
        elif hasattr(data, 'active_addresses'):
            if data.active_addresses < 0:
                quality_score -= 0.3
                issues.append("Invalid active addresses")

            if data.transaction_count < 0:
                quality_score -= 0.3
                issues.append("Invalid transaction count")

        quality_score = max(0.0, quality_score)
        is_valid = quality_score >= self.min_quality_score

        message = "Valid" if is_valid else f"Quality issues: {', '.join(issues)}"

        return is_valid, quality_score, message

    def check_data_freshness(
        self,
        timestamp: datetime,
        max_age_seconds: int = 300
    ) -> bool:
        """
        Check if data is fresh enough

        Args:
            timestamp: Data timestamp
            max_age_seconds: Maximum age in seconds (default: 5 minutes)

        Returns:
            True if data is fresh
        """
        age = (datetime.now() - timestamp).total_seconds()

        if age > max_age_seconds:
            logger.warning(f"Data is stale: {age:.0f} seconds old")
            return False

        return True

    def check_data_latency(self, latency_ms: float) -> bool:
        """
        Check if data latency is acceptable

        Args:
            latency_ms: Latency in milliseconds

        Returns:
            True if latency is acceptable
        """
        if latency_ms > self.max_latency_ms:
            logger.warning(f"Data latency too high: {latency_ms:.0f}ms")
            return False

        return True

    def normalize_price_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize and clean price data

        - Fill forward NaN values
        - Ensure timestamp is datetime
        - Sort by timestamp
        """
        if df is None or df.empty:
            return df

        # Ensure timestamp is datetime
        if 'timestamp' in df.columns:
            if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
                df['timestamp'] = pd.to_datetime(df['timestamp'])

        # Sort by timestamp
        df = df.sort_values('timestamp').reset_index(drop=True)

        # Fill forward NaN values (use previous valid value)
        price_cols = ['open', 'high', 'low', 'close']
        for col in price_cols:
            if col in df.columns:
                df[col] = df[col].fillna(method='ffill')

        # Fill volume NaN with 0
        if 'volume' in df.columns:
            df['volume'] = df['volume'].fillna(0)

        return df

    def detect_anomalies(self, df: pd.DataFrame) -> list:
        """
        Detect price anomalies (flash crashes, pumps, data errors)

        Returns:
            List of anomaly indices
        """
        if df is None or df.empty or len(df) < 2:
            return []

        anomalies = []

        # Calculate percentage changes
        df['close_pct_change'] = df['close'].pct_change()

        # Detect flash crashes/pumps (>10% move in one candle)
        extreme_moves = df[df['close_pct_change'].abs() > 0.10].index.tolist()
        anomalies.extend(extreme_moves)

        # Detect price gaps (open significantly different from previous close)
        df['gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1)
        large_gaps = df[df['gap'].abs() > 0.05].index.tolist()
        anomalies.extend(large_gaps)

        # Remove duplicates
        anomalies = list(set(anomalies))

        if anomalies:
            logger.warning(f"Detected {len(anomalies)} anomalies in price data")

        return anomalies

    def validate_all_data(
        self,
        market_data: Optional[pd.DataFrame] = None,
        news_data: Optional[list] = None,
        onchain_data: Optional[Any] = None
    ) -> Dict:
        """
        Validate all data sources together

        Returns:
            {
                'is_valid': bool,
                'overall_quality': float,
                'market_valid': bool,
                'news_valid': bool,
                'onchain_valid': bool,
                'issues': list
            }
        """
        results = {
            'is_valid': True,
            'overall_quality': 1.0,
            'market_valid': True,
            'news_valid': True,
            'onchain_valid': True,
            'issues': []
        }

        quality_scores = []

        # Validate market data
        if market_data is not None:
            valid, score, msg = self.validate_market_data(market_data)
            results['market_valid'] = valid
            quality_scores.append(score)
            if not valid:
                results['is_valid'] = False
                results['issues'].append(f"Market: {msg}")

        # Validate news data
        if news_data is not None:
            valid, score, msg = self.validate_news_data(news_data)
            results['news_valid'] = valid
            quality_scores.append(score)
            if not valid:
                # News is not critical, don't fail overall
                results['issues'].append(f"News: {msg}")

        # Validate on-chain data
        if onchain_data is not None:
            valid, score, msg = self.validate_onchain_data(onchain_data)
            results['onchain_valid'] = valid
            quality_scores.append(score)
            if not valid:
                # On-chain is not critical, don't fail overall
                results['issues'].append(f"On-chain: {msg}")

        # Calculate overall quality
        if quality_scores:
            results['overall_quality'] = sum(quality_scores) / len(quality_scores)
        else:
            results['is_valid'] = False
            results['overall_quality'] = 0.0
            results['issues'].append("No data sources available")

        return results


# Example usage
if __name__ == "__main__":
    import numpy as np

    config = {
        'min_quality_score': 0.8,
        'max_latency_ms': 1000
    }

    validator = DataValidator(config)

    # Test market data validation
    df = pd.DataFrame({
        'timestamp': pd.date_range(start='2024-01-01', periods=100, freq='1h'),
        'open': np.random.uniform(40000, 45000, 100),
        'high': np.random.uniform(40000, 45000, 100),
        'low': np.random.uniform(40000, 45000, 100),
        'close': np.random.uniform(40000, 45000, 100),
        'volume': np.random.uniform(100, 1000, 100)
    })

    valid, score, msg = validator.validate_market_data(df)
    print(f"Market data valid: {valid}, score: {score:.2f}, message: {msg}")

    # Test anomaly detection
    anomalies = validator.detect_anomalies(df)
    print(f"Detected {len(anomalies)} anomalies")
