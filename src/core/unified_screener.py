import pandas as pd
import numpy as np
import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger('unified_screener')

class UnifiedCryptoScreener:
    """統一加密貨幣篩選系統 - 支援現貨+合約"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.logger = logger
        self.symbol_validator = None  # 需要注入 SymbolValidator
        
        # 篩選參數
        self.min_volume_24h = config['screening']['min_volume_24h']
        self.min_atr_percent = config['screening']['min_atr_percent']
        self.max_atr_percent = config['screening']['max_atr_percent']
        self.top_n = config['screening']['top_n']
        
        # 交易類型
        self.spot_enabled = config['trading']['spot_enabled']
        self.futures_enabled = config['trading']['futures_enabled']

        market_data_cfg = (config.get('screening') or {}).get('market_data') or {}
        self.market_interval = market_data_cfg.get('interval', '4h')
        self.market_days = int(market_data_cfg.get('days', 30))

    def _interval_to_minutes(self, interval: str) -> int:
        try:
            if not interval:
                return 240

            unit = interval[-1]
            value = int(interval[:-1])

            if unit == 'm':
                return value
            if unit == 'h':
                return value * 60
            if unit == 'd':
                return value * 24 * 60
            if unit == 'w':
                return value * 7 * 24 * 60

            return 240
        except Exception:
            return 240
    
    def get_binance_symbols(self, market_type: str = 'spot') -> List[str]:
        """
        從 Binance 獲取所有 USDT 交易對
        
        Args:
            market_type: 'spot' 或 'futures'
        
        Returns:
            標準格式交易對列表 (XXX/USDT)
        """
        try:
            if market_type == 'spot':
                url = "https://api.binance.com/api/v3/exchangeInfo"
            else:  # futures
                url = "https://fapi.binance.com/fapi/v1/exchangeInfo"
            
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            symbols = []
            for symbol_info in data['symbols']:
                if market_type == 'spot':
                    # 現貨篩選條件
                    if (symbol_info['status'] == 'TRADING' and 
                        symbol_info['quoteAsset'] == 'USDT' and
                        'SPOT' in symbol_info['permissions']):
                        
                        base = symbol_info['baseAsset']
                        standard_symbol = f"{base}/USDT"
                        symbols.append(standard_symbol)
                else:
                    # 期貨篩選條件
                    if (symbol_info['status'] == 'TRADING' and 
                        symbol_info['quoteAsset'] == 'USDT' and
                        symbol_info['contractType'] == 'PERPETUAL'):
                        
                        # 期貨的 symbol 格式: BTCUSDT
                        binance_symbol = symbol_info['symbol']
                        if binance_symbol.endswith('USDT'):
                            base = binance_symbol[:-4]
                            standard_symbol = f"{base}/USDT"
                            symbols.append(standard_symbol)
            
            self.logger.info(
                f"[OK] 已取得 {market_type.upper()} USDT 交易對數量: {len(symbols)}"
            )
            return symbols
            
        except Exception as e:
            self.logger.error(f"[ERROR] 取得 Binance 交易對失敗: {e}")
            # 安全默認值
            return [
                'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 
                'SOL/USDT', 'ADA/USDT'
            ]
    
    def get_market_data(
        self,
        symbol: str,
        interval: Optional[str] = None,
        days: Optional[int] = None,
        market_type: str = 'spot'
    ) -> Optional[pd.DataFrame]:
        """
        獲取市場 K線資料
        
        Args:
            symbol: 標準格式 XXX/USDT
            interval: K線週期
            days: 歷史天數
            market_type: 'spot' 或 'futures'
        """
        try:
            interval = interval or self.market_interval
            days = int(days) if days is not None else self.market_days

            # 驗證格式
            if not symbol.endswith('/USDT'):
                self.logger.error(f"[ERROR] 交易對格式錯誤: {symbol}")
                return None
            
            # 轉換為 Binance 格式
            base = symbol.split('/')[0]
            binance_symbol = f"{base}USDT"
            
            # API URL
            if market_type == 'spot':
                url = "https://api.binance.com/api/v3/klines"
            else:
                url = "https://fapi.binance.com/fapi/v1/klines"
            
            # 時間範圍
            end_time = int(datetime.now().timestamp() * 1000)
            start_time = end_time - days * 24 * 60 * 60 * 1000
            
            params = {
                'symbol': binance_symbol,
                'interval': interval,
                'startTime': start_time,
                'endTime': end_time,
                'limit': 1000
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # 轉換為 DataFrame
            df = pd.DataFrame(data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_volume',
                'taker_buy_quote_volume', 'ignore'
            ])
            
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)
            
            df = df.set_index('timestamp')
            
            # 添加標準交易對名稱
            df['symbol'] = symbol
            df['market_type'] = market_type
            
            return df
            
        except Exception as e:
            self.logger.error(
                f"[ERROR] 取得 {symbol} K 線資料失敗 ({market_type}): {e}"
            )
            return None
    
    def calculate_screening_score(
        self,
        df: pd.DataFrame,
        symbol: str,
        market_type: str
    ) -> Optional[Dict]:
        """計算篩選評分"""
        try:
            if len(df) < 20:
                return None
            
            current_price = df['close'].iloc[-1]
            
            # 1. 計算 ATR
            df_copy = df.copy()
            df_copy['tr0'] = df_copy['high'] - df_copy['low']
            df_copy['tr1'] = abs(df_copy['high'] - df_copy['close'].shift(1))
            df_copy['tr2'] = abs(df_copy['low'] - df_copy['close'].shift(1))
            df_copy['tr'] = df_copy[['tr0', 'tr1', 'tr2']].max(axis=1)
            df_copy['atr_14'] = df_copy['tr'].rolling(14).mean()
            
            atr_percent = (df_copy['atr_14'].iloc[-1] / current_price) * 100
            
            # 2. 計算趨勢強度
            sma_20 = df_copy['close'].rolling(20).mean().iloc[-1]
            sma_50 = df_copy['close'].rolling(50).mean().iloc[-1] if len(df_copy) >= 50 else sma_20
            
            trend_strength = (current_price - sma_20) / sma_20
            ma_alignment = 1.0 if (current_price > sma_20 and sma_20 > sma_50) else 0.5
            
            # 3. 計算交易量
            interval_minutes = self._interval_to_minutes(self.market_interval)
            candles_per_24h = max(1, int(round((24 * 60) / interval_minutes)))
            volume_24h = df_copy['volume'].iloc[-candles_per_24h:].sum() * current_price
            volume_ma_7 = df_copy['volume'].rolling(7).mean().iloc[-1]
            volume_ratio = df_copy['volume'].iloc[-1] / volume_ma_7 if volume_ma_7 > 0 else 1.0
            
            # 4. 計算動量
            candles_7d = max(1, int(round((7 * 24 * 60) / interval_minutes)))
            price_change_7d = (
                (current_price - df_copy['close'].iloc[-candles_7d]) / df_copy['close'].iloc[-candles_7d]
                if len(df_copy) >= candles_7d else 0
            )
            
            # 5. 綜合評分 (0-1)
            # 波動率評分
            volatility_score = 0.0
            if self.min_atr_percent <= atr_percent <= self.max_atr_percent:
                volatility_score = 1.0 - abs(atr_percent - 10) / 10  # 10%為最佳
            
            # 趨勢評分
            trend_score = (abs(trend_strength) * 5) * ma_alignment  # 趨勢越強越好
            trend_score = min(trend_score, 1.0)
            
            # 動量評分
            momentum_score = min(abs(price_change_7d) * 2, 1.0)
            
            # 量能評分
            volume_score = min(volume_ratio / 1.5, 1.0)  # 1.5倍為滿分
            
            # 總分
            total_score = (
                volatility_score * 0.3 +
                trend_score * 0.3 +
                momentum_score * 0.2 +
                volume_score * 0.2
            )
            
            # 合約市場額外加分（雙向交易機會）
            if market_type == 'futures':
                total_score *= 1.1  # 10% 加成
            
            return {
                'symbol': symbol,
                'market_type': market_type,
                'total_score': total_score,
                'atr_percent': atr_percent,
                'trend_strength': trend_strength,
                'volume_24h': volume_24h,
                'volume_ratio': volume_ratio,
                'price': current_price,
                'price_change_7d': price_change_7d * 100,
                'volatility_score': volatility_score,
                'trend_score': trend_score,
                'momentum_score': momentum_score,
                'volume_score': volume_score
            }
            
        except Exception as e:
            self.logger.error(f"[ERROR] 評分計算失敗 {symbol}: {e}")
            return None
    
    def screen_markets(self) -> Dict[str, List[Dict]]:
        """
        篩選現貨和合約市場
        
        Returns:
            {
                'spot': [篩選結果],
                'futures': [篩選結果],
                'combined': [綜合排名]
            }
        """
        results = {
            'spot': [],
            'futures': [],
            'combined': []
        }
        
        try:
            # 篩選現貨
            if self.spot_enabled:
                self.logger.info("[SCREEN] 開始篩選現貨市場...")
                spot_symbols = self.get_binance_symbols('spot')
                
                for symbol in spot_symbols[:50]:  # 限制數量避免過載
                    df = self.get_market_data(symbol, market_type='spot')
                    if df is not None:
                        score = self.calculate_screening_score(df, symbol, 'spot')
                        if score and score['volume_24h'] >= self.min_volume_24h:
                            results['spot'].append(score)
                
                results['spot'].sort(key=lambda x: x['total_score'], reverse=True)
            
            # 篩選合約
            if self.futures_enabled:
                self.logger.info("[SCREEN] 開始篩選合約市場...")
                futures_symbols = self.get_binance_symbols('futures')
                
                for symbol in futures_symbols[:50]:
                    df = self.get_market_data(symbol, market_type='futures')
                    if df is not None:
                        score = self.calculate_screening_score(df, symbol, 'futures')
                        if score and score['volume_24h'] >= self.min_volume_24h:
                            results['futures'].append(score)
                
                results['futures'].sort(key=lambda x: x['total_score'], reverse=True)
            
            # 綜合排名
            results['combined'] = results['spot'] + results['futures']
            results['combined'].sort(key=lambda x: x['total_score'], reverse=True)
            results['combined'] = results['combined'][:self.top_n]
            
            # 日誌
            self.logger.info(
                f"[OK] 篩選完成: "
                f"現貨 {len(results['spot'])} 筆, "
                f"合約 {len(results['futures'])} 筆, "
                f"合計 {len(results['combined'])} 筆"
            )
            
            # 顯示前3名
            if results['combined']:
                self.logger.info("[TOP] 前 3 名交易對:")
                for i, item in enumerate(results['combined'][:3], 1):
                    self.logger.info(
                        f"  {i}. {item['symbol']} ({item['market_type'].upper()}) - "
                        f"分數: {item['total_score']:.3f}, "
                        f"ATR: {item['atr_percent']:.2f}%, "
                        f"成交量: ${item['volume_24h']:,.0f}"
                    )
            
            return results
            
        except Exception as e:
            self.logger.error(f"[ERROR] 篩選流程失敗: {e}")
            return results
