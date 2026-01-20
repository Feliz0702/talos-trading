import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger('ai_turtle_strategy')

class AIEnhancedTurtleStrategy:
    """AI增強海龜交易策略 - 支援現貨+合約雙向交易"""
    
    def __init__(self, config: Dict, market_classifier=None, leverage_calculator=None):
        self.config = config
        self.logger = logger
        
        # AI組件
        self.market_classifier = market_classifier
        self.leverage_calculator = leverage_calculator
        
        # 策略參數
        self.entry_period = config['trading']['turtle']['entry_period']
        self.exit_period = config['trading']['turtle']['exit_period']
        self.stop_loss_multiplier = config['trading']['turtle']['stop_loss_multiplier']
        self.take_profit_multiplier = config['trading']['turtle'].get('take_profit_multiplier', 4.0)
        self.max_pyramid_units = config['trading']['turtle'].get('max_pyramid_units', 3)
        
        # 風險管理
        self.risk_per_trade = config['trading']['risk_per_trade']
        
        # 交易類型
        self.spot_enabled = config['trading']['spot_enabled']
        self.futures_enabled = config['trading']['futures_enabled']
        
        # 活躍倉位
        self.active_positions = {}
        self.pyramid_units = {}  # {symbol: unit_count}

    def _select_adaptive_rule(self, atr_percent: float) -> Optional[Dict]:
        turtle_cfg = (self.config.get('trading') or {}).get('turtle') or {}
        adaptive_cfg = turtle_cfg.get('adaptive') or {}

        if not adaptive_cfg.get('enabled'):
            return None

        rules = adaptive_cfg.get('rules') or []
        for rule in rules:
            try:
                if atr_percent <= float(rule.get('max_atr_percent', 0)):
                    return rule
            except Exception:
                continue

        return rules[-1] if rules else None
    
    def calculate_n_value(self, df: pd.DataFrame, period: int = 20) -> float:
        """計算N值（ATR）"""
        try:
            if len(df) < period + 1:
                current_price = df['close'].iloc[-1]
                return 0.02 * current_price  # 2% 保守默認值
            
            df_copy = df.copy()
            
            # 真實波幅
            df_copy['tr0'] = df_copy['high'] - df_copy['low']
            df_copy['tr1'] = abs(df_copy['high'] - df_copy['close'].shift(1))
            df_copy['tr2'] = abs(df_copy['low'] - df_copy['close'].shift(1))
            df_copy['tr'] = df_copy[['tr0', 'tr1', 'tr2']].max(axis=1)
            
            # N值（ATR）
            n_value = df_copy['tr'].rolling(period).mean().iloc[-1]
            
            # 安全檢查
            if n_value <= 0 or np.isnan(n_value):
                current_price = df_copy['close'].iloc[-1]
                n_value = 0.02 * current_price
            
            return n_value
            
        except Exception as e:
            self.logger.error(f"[ERROR] N 值(ATR)計算失敗: {e}")
            return 0.02 * df['close'].iloc[-1]
    
    def generate_signals(
        self,
        symbol: str,
        df: pd.DataFrame,
        account_balance: float,
        market_type: str = 'futures'
    ) -> List[Dict]:
        """
        生成交易訊號（支援雙向交易）
        
        Returns:
            List of signals: [{
                'symbol': str,
                'action': 'LONG' | 'SHORT' | 'EXIT_LONG' | 'EXIT_SHORT',
                'quantity': float,
                'entry_price': float,
                'stop_loss': float,
                'take_profit': float,
                'leverage': float,
                'confidence': float,
                'market_type': str
            }]
        """
        signals = []
        
        try:
            current_price = df['close'].iloc[-1]
            
            # 計算N值
            n_value = self.calculate_n_value(df)

            atr_percent = (n_value / current_price) * 100 if current_price > 0 else 0.0

            entry_period = self.entry_period
            exit_period = self.exit_period
            stop_loss_multiplier = self.stop_loss_multiplier
            take_profit_multiplier = self.take_profit_multiplier

            adaptive_rule = self._select_adaptive_rule(atr_percent)
            if adaptive_rule:
                entry_period = int(adaptive_rule.get('entry_period', entry_period))
                exit_period = int(adaptive_rule.get('exit_period', exit_period))
                stop_loss_multiplier = float(adaptive_rule.get('stop_loss_multiplier', stop_loss_multiplier))
                take_profit_multiplier = float(adaptive_rule.get('take_profit_multiplier', take_profit_multiplier))

            min_required = max(entry_period, exit_period, 20) + 2
            if len(df) < min_required:
                self.logger.warning(f"[WARN] {symbol} 資料不足，無法產生訊號")
                return signals
            
            # 計算突破位
            high_entry = df['high'].rolling(entry_period).max().shift(1).iloc[-1]
            low_entry = df['low'].rolling(entry_period).min().shift(1).iloc[-1]
            
            high_exit = df['high'].rolling(exit_period).max().shift(1).iloc[-1]
            low_exit = df['low'].rolling(exit_period).min().shift(1).iloc[-1]

            if np.isnan(high_entry) and len(df) >= entry_period + 1:
                high_entry = df['high'].iloc[-(entry_period + 1):-1].max()
            if np.isnan(low_entry) and len(df) >= entry_period + 1:
                low_entry = df['low'].iloc[-(entry_period + 1):-1].min()

            if np.isnan(high_exit) and len(df) >= exit_period + 1:
                high_exit = df['high'].iloc[-(exit_period + 1):-1].max()
            if np.isnan(low_exit) and len(df) >= exit_period + 1:
                low_exit = df['low'].iloc[-(exit_period + 1):-1].min()
            
            # AI市場狀態分類
            market_state = None
            ai_confidence = 0.7  # 默認信心度
            
            if self.market_classifier:
                market_state = self.market_classifier.classify_market_state(df)
                ai_confidence = market_state.get('confidence', 0.7)
            
            # 檢查現有倉位
            has_long_position = self._has_position(symbol, 'LONG')
            has_short_position = self._has_position(symbol, 'SHORT')
            
            # ========== 做多訊號 ==========
            if current_price > high_entry and not has_long_position:
                # AI確認：適合做多
                if self._ai_confirm_long(market_state, ai_confidence):
                    signal = self._create_long_signal(
                        symbol, df, current_price, n_value,
                        account_balance, market_type, ai_confidence,
                        stop_loss_multiplier, take_profit_multiplier
                    )
                    if signal:
                        signals.append(signal)
            
            # ========== 做空訊號 ==========
            if current_price < low_entry and not has_short_position:
                # 只有合約市場支持做空
                if market_type == 'futures' and self.futures_enabled:
                    # AI確認：適合做空
                    if self._ai_confirm_short(market_state, ai_confidence):
                        signal = self._create_short_signal(
                            symbol, df, current_price, n_value,
                            account_balance, market_type, ai_confidence,
                            stop_loss_multiplier, take_profit_multiplier
                        )
                        if signal:
                            signals.append(signal)
            
            # ========== 平多倉訊號 ==========
            if has_long_position and current_price < low_exit:
                signal = self._create_exit_signal(
                    symbol, 'LONG', current_price, '觸發平倉條件'
                )
                if signal:
                    signals.append(signal)
            
            # ========== 平空倉訊號 ==========
            if has_short_position and current_price > high_exit:
                signal = self._create_exit_signal(
                    symbol, 'SHORT', current_price, '觸發平倉條件'
                )
                if signal:
                    signals.append(signal)
            
            # ========== 加倉訊號（金字塔） ==========
            if has_long_position or has_short_position:
                pyramid_signal = self._check_pyramid_opportunity(
                    symbol, df, current_price, n_value, market_type
                )
                if pyramid_signal:
                    signals.append(pyramid_signal)
            
            return signals
            
        except Exception as e:
            self.logger.error(f"[ERROR] {symbol} 訊號產生失敗: {e}")
            return []
    
    def _create_long_signal(
        self,
        symbol: str,
        df: pd.DataFrame,
        entry_price: float,
        n_value: float,
        account_balance: float,
        market_type: str,
        ai_confidence: float,
        stop_loss_multiplier: float,
        take_profit_multiplier: float
    ) -> Optional[Dict]:
        """創建做多訊號"""
        try:
            # 止損價
            stop_loss_price = entry_price - (n_value * stop_loss_multiplier)
            stop_loss_distance_pct = (entry_price - stop_loss_price) / entry_price * 100
            
            # 止盈價
            take_profit_price = entry_price + (n_value * take_profit_multiplier)
            
            # 計算槓桿
            leverage = 1.0
            if market_type == 'futures' and self.leverage_calculator:
                lev_result = self.leverage_calculator.calculate_optimal_leverage(
                    symbol=symbol,
                    market_data=df,
                    account_balance=account_balance,
                    position_size_usd=account_balance * 0.3,  # 30%資金
                    stop_loss_distance_pct=stop_loss_distance_pct
                )
                leverage = lev_result['recommended_leverage']
            
            # 計算倉位大小
            position_size = self._calculate_position_size(
                entry_price, n_value, account_balance, leverage, stop_loss_multiplier
            )
            
            if position_size <= 0:
                return None
            
            return {
                'symbol': symbol,
                'action': 'LONG',
                'market_type': market_type,
                'quantity': position_size,
                'entry_price': entry_price,
                'stop_loss': stop_loss_price,
                'take_profit': take_profit_price,
                'leverage': leverage,
                'n_value': n_value,
                'confidence': ai_confidence,
                'stop_loss_distance_pct': stop_loss_distance_pct,
                'expected_risk': account_balance * self.risk_per_trade,
                'risk_reward_ratio': take_profit_multiplier / stop_loss_multiplier,
                'timestamp': datetime.now(),
                'reason': '向上突破（AI確認）'
            }
            
        except Exception as e:
            self.logger.error(f"[ERROR] 建立做多訊號失敗: {e}")
            return None
    
    def _create_short_signal(
        self,
        symbol: str,
        df: pd.DataFrame,
        entry_price: float,
        n_value: float,
        account_balance: float,
        market_type: str,
        ai_confidence: float,
        stop_loss_multiplier: float,
        take_profit_multiplier: float
    ) -> Optional[Dict]:
        """創建做空訊號"""
        try:
            # 止損價（做空時在上方）
            stop_loss_price = entry_price + (n_value * stop_loss_multiplier)
            stop_loss_distance_pct = (stop_loss_price - entry_price) / entry_price * 100
            
            # 止盈價（做空時在下方）
            take_profit_price = entry_price - (n_value * take_profit_multiplier)
            
            # 計算槓桿
            leverage = 1.0
            if self.leverage_calculator:
                lev_result = self.leverage_calculator.calculate_optimal_leverage(
                    symbol=symbol,
                    market_data=df,
                    account_balance=account_balance,
                    position_size_usd=account_balance * 0.3,
                    stop_loss_distance_pct=stop_loss_distance_pct
                )
                leverage = lev_result['recommended_leverage']
            
            # 計算倉位大小
            position_size = self._calculate_position_size(
                entry_price, n_value, account_balance, leverage, stop_loss_multiplier
            )
            
            if position_size <= 0:
                return None
            
            return {
                'symbol': symbol,
                'action': 'SHORT',
                'market_type': market_type,
                'quantity': position_size,
                'entry_price': entry_price,
                'stop_loss': stop_loss_price,
                'take_profit': take_profit_price,
                'leverage': leverage,
                'n_value': n_value,
                'confidence': ai_confidence,
                'stop_loss_distance_pct': stop_loss_distance_pct,
                'expected_risk': account_balance * self.risk_per_trade,
                'risk_reward_ratio': take_profit_multiplier / stop_loss_multiplier,
                'timestamp': datetime.now(),
                'reason': '向下突破（AI確認）'
            }
            
        except Exception as e:
            self.logger.error(f"[ERROR] 建立做空訊號失敗: {e}")
            return None
    
    def _create_exit_signal(
        self,
        symbol: str,
        position_type: str,
        exit_price: float,
        reason: str
    ) -> Dict:
        """創建平倉訊號"""
        return {
            'symbol': symbol,
            'action': f'EXIT_{position_type}',
            'exit_price': exit_price,
            'reason': reason,
            'timestamp': datetime.now()
        }
    
    def _calculate_position_size(
        self,
        entry_price: float,
        n_value: float,
        account_balance: float,
        leverage: float,
        stop_loss_multiplier: float
    ) -> float:
        """計算倉位大小"""
        try:
            # 基於風險的倉位
            risk_amount = account_balance * self.risk_per_trade
            dollar_volatility = n_value * stop_loss_multiplier
            
            # 基礎倉位（考慮槓桿）
            base_size = (risk_amount / dollar_volatility) / entry_price
            
            # 槓桿調整後的倉位
            position_size = base_size * leverage
            
            # 確保不超過資金限制
            max_position_value = self.config['trading']['max_position_per_symbol']
            max_size = (max_position_value / entry_price) * leverage
            
            position_size = min(position_size, max_size)
            
            # 最小倉位
            min_position_value = 5.0
            min_size = min_position_value / entry_price
            
            position_size = max(position_size, min_size)
            
            return round(position_size, 6)
            
        except Exception as e:
            self.logger.error(f"[ERROR] 倉位大小計算失敗: {e}")
            return 0.0
    
    def _check_pyramid_opportunity(
        self,
        symbol: str,
        df: pd.DataFrame,
        current_price: float,
        n_value: float,
        market_type: str
    ) -> Optional[Dict]:
        """檢查加倉機會（金字塔）"""
        try:
            # 檢查已加倉次數
            current_units = self.pyramid_units.get(symbol, 1)
            
            if current_units >= self.max_pyramid_units:
                return None
            
            # 獲取倉位資訊
            position = self.active_positions.get(symbol)
            if not position:
                return None
            
            entry_price = position['entry_price']
            position_type = position['action']
            
            # 檢查盈利狀態
            if position_type == 'LONG':
                profit_n = (current_price - entry_price) / n_value
                
                # 每賺0.5N加倉一次
                if profit_n >= 0.5 * current_units:
                    return {
                        'symbol': symbol,
                        'action': 'ADD_LONG',
                        'market_type': market_type,
                        'quantity': position['quantity'] * 0.5,  # 加倉原倉位50%
                        'entry_price': current_price,
                        'stop_loss': position.get('stop_loss'),
                        'take_profit': position.get('take_profit'),
                        'leverage': position.get('leverage', 1.0),
                        'n_value': position.get('n_value', n_value),
                        'reason': f'金字塔加倉：浮盈 +{profit_n:.2f}N',
                        'unit': current_units + 1,
                        'timestamp': datetime.now()
                    }
            
            elif position_type == 'SHORT':
                profit_n = (entry_price - current_price) / n_value
                
                if profit_n >= 0.5 * current_units:
                    return {
                        'symbol': symbol,
                        'action': 'ADD_SHORT',
                        'market_type': market_type,
                        'quantity': position['quantity'] * 0.5,
                        'entry_price': current_price,
                        'stop_loss': position.get('stop_loss'),
                        'take_profit': position.get('take_profit'),
                        'leverage': position.get('leverage', 1.0),
                        'n_value': position.get('n_value', n_value),
                        'reason': f'金字塔加倉：浮盈 +{profit_n:.2f}N',
                        'unit': current_units + 1,
                        'timestamp': datetime.now()
                    }
            
            return None
            
        except Exception as e:
            self.logger.error(f"[ERROR] 金字塔加倉檢查失敗: {e}")
            return None
    
    def _ai_confirm_long(self, market_state: Optional[Dict], confidence: float) -> bool:
        """AI確認做多訊號"""
        if not market_state:
            return confidence > 0.6  # 無AI時使用基礎門檻
        
        regime = market_state.get('regime', 'neutral')
        
        # 上升趨勢 + 高信心度
        if regime == 'trending_up' and confidence > 0.7:
            return True
        
        # 低波動區間 + 中等信心度
        if regime == 'ranging_low_vol' and confidence > 0.6:
            return True
        
        return False
    
    def _ai_confirm_short(self, market_state: Optional[Dict], confidence: float) -> bool:
        """AI確認做空訊號"""
        if not market_state:
            return confidence > 0.6
        
        regime = market_state.get('regime', 'neutral')
        
        # 下降趨勢 + 高信心度
        if regime == 'trending_down' and confidence > 0.7:
            return True
        
        # 低波動區間 + 中等信心度
        if regime == 'ranging_low_vol' and confidence > 0.6:
            return True
        
        return False
    
    def _has_position(self, symbol: str, position_type: str) -> bool:
        """檢查是否有倉位"""
        position = self.active_positions.get(symbol)
        if not position:
            return False
        return position.get('action') == position_type
    
    def add_position(self, symbol: str, signal: Dict):
        """添加倉位"""
        self.active_positions[symbol] = signal
        self.pyramid_units[symbol] = 1
        
        self.logger.info(
            f"[OK] 倉位已建立: {signal['action']} {signal['quantity']} {symbol} "
            f"@ {signal['entry_price']:.2f} ({signal['market_type']})"
        )
    
    def remove_position(self, symbol: str):
        """移除倉位"""
        if symbol in self.active_positions:
            position = self.active_positions.pop(symbol)
            self.pyramid_units.pop(symbol, None)
            
            self.logger.info(f"[OK] 倉位已移除: {symbol}")
            
            return position
        return None
    
    def update_pyramid_unit(self, symbol: str):
        """更新加倉次數"""
        if symbol in self.pyramid_units:
            self.pyramid_units[symbol] += 1
