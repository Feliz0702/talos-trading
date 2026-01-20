import numpy as np
import pandas as pd
import logging
from typing import Dict, Optional

logger = logging.getLogger('leverage_calculator')

class DynamicLeverageCalculator:
    """動態槓桿計算器 - 根據市場條件自動調整槓桿"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.logger = logger
        
        # 槓桿限制
        self.max_leverage = config['trading']['leverage']['futures_max']
        self.default_leverage = config['trading']['leverage']['futures_default']
        
        # 風險參數
        self.risk_per_trade = config['trading']['risk_per_trade']
        
        # 波動率閾值
        self.volatility_thresholds = {
            'very_low': 0.01,   # < 1%
            'low': 0.02,        # 1-2%
            'medium': 0.05,     # 2-5%
            'high': 0.10,       # 5-10%
            'very_high': 0.20   # > 10%
        }
    
    def calculate_optimal_leverage(
        self,
        symbol: str,
        market_data: pd.DataFrame,
        account_balance: float,
        position_size_usd: float,
        stop_loss_distance_pct: float
    ) -> Dict:
        """
        計算最優槓桿倍數
        
        考慮因素:
        1. 市場波動率
        2. 趨勢強度
        3. 帳戶風險容忍度
        4. 止損距離
        5. 流動性
        
        Returns:
            {
                'recommended_leverage': 推薦槓桿,
                'min_leverage': 最小槓桿,
                'max_leverage': 最大槓桿,
                'confidence': 信心度,
                'reasoning': 推薦理由
            }
        """
        try:
            # 1. 計算波動率
            volatility_metrics = self._calculate_volatility(market_data)
            
            # 2. 計算趨勢強度
            trend_strength = self._calculate_trend_strength(market_data)
            
            # 3. 基於波動率的槓桿
            volatility_leverage = self._leverage_from_volatility(
                volatility_metrics['atr_percent']
            )
            
            # 4. 基於趨勢的槓桿
            trend_leverage = self._leverage_from_trend(trend_strength)
            
            # 5. 基於止損距離的槓桿
            stop_loss_leverage = self._leverage_from_stop_loss(
                stop_loss_distance_pct
            )
            
            # 6. 基於資金的槓桿
            capital_leverage = self._leverage_from_capital(
                account_balance, position_size_usd
            )
            
            # 7. 綜合計算（保守取最小值）
            recommended_leverage = min(
                volatility_leverage,
                trend_leverage,
                stop_loss_leverage,
                capital_leverage,
                self.max_leverage
            )
            
            # 確保至少1倍
            recommended_leverage = max(1.0, recommended_leverage)
            
            # 8. 計算範圍
            min_leverage = max(1.0, recommended_leverage * 0.7)
            max_leverage = min(self.max_leverage, recommended_leverage * 1.3)
            
            # 9. 信心度評估
            confidence = self._calculate_confidence(
                volatility_metrics,
                trend_strength,
                stop_loss_distance_pct
            )
            
            # 10. 生成推薦理由
            reasoning = self._generate_reasoning(
                volatility_metrics,
                trend_strength,
                volatility_leverage,
                trend_leverage,
                stop_loss_leverage,
                capital_leverage,
                recommended_leverage
            )
            
            result = {
                'symbol': symbol,
                'recommended_leverage': round(recommended_leverage, 1),
                'min_leverage': round(min_leverage, 1),
                'max_leverage': round(max_leverage, 1),
                'confidence': confidence,
                'reasoning': reasoning,
                'metrics': {
                    'volatility': volatility_metrics,
                    'trend_strength': trend_strength,
                    'stop_loss_distance_pct': stop_loss_distance_pct
                },
                'component_leverages': {
                    'volatility': volatility_leverage,
                    'trend': trend_leverage,
                    'stop_loss': stop_loss_leverage,
                    'capital': capital_leverage
                }
            }
            
            self.logger.info(
                f"📊 Optimal leverage for {symbol}: {recommended_leverage:.1f}x "
                f"(confidence: {confidence:.2%})"
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Leverage calculation error: {e}")
            return {
                'symbol': symbol,
                'recommended_leverage': self.default_leverage,
                'min_leverage': 1.0,
                'max_leverage': self.max_leverage,
                'confidence': 0.5,
                'reasoning': f"Error in calculation, using default: {str(e)}"
            }
    
    def _calculate_volatility(self, df: pd.DataFrame) -> Dict:
        """計算波動率指標"""
        try:
            # ATR
            df_copy = df.copy()
            df_copy['tr0'] = df_copy['high'] - df_copy['low']
            df_copy['tr1'] = abs(df_copy['high'] - df_copy['close'].shift(1))
            df_copy['tr2'] = abs(df_copy['low'] - df_copy['close'].shift(1))
            df_copy['tr'] = df_copy[['tr0', 'tr1', 'tr2']].max(axis=1)
            df_copy['atr_14'] = df_copy['tr'].rolling(14).mean()
            
            current_price = df_copy['close'].iloc[-1]
            atr_percent = (df_copy['atr_14'].iloc[-1] / current_price) * 100
            
            # 標準差波動率
            returns = df_copy['close'].pct_change().dropna()
            std_dev = returns.std()
            
            # 歷史波動率（年化）
            historical_vol = std_dev * np.sqrt(252)
            
            # 波動率等級
            if atr_percent < 1:
                volatility_level = 'very_low'
            elif atr_percent < 2:
                volatility_level = 'low'
            elif atr_percent < 5:
                volatility_level = 'medium'
            elif atr_percent < 10:
                volatility_level = 'high'
            else:
                volatility_level = 'very_high'
            
            return {
                'atr_percent': atr_percent,
                'std_dev': std_dev,
                'historical_vol': historical_vol,
                'level': volatility_level
            }
            
        except Exception as e:
            self.logger.error(f"❌ Volatility calculation error: {e}")
            return {
                'atr_percent': 5.0,
                'std_dev': 0.02,
                'historical_vol': 0.5,
                'level': 'medium'
            }
    
    def _calculate_trend_strength(self, df: pd.DataFrame) -> Dict:
        """計算趨勢強度"""
        try:
            current_price = df['close'].iloc[-1]
            
            # 移動平均
            sma_20 = df['close'].rolling(20).mean().iloc[-1]
            sma_50 = df['close'].rolling(50).mean().iloc[-1] if len(df) >= 50 else sma_20
            
            # 趨勢方向
            if current_price > sma_20 > sma_50:
                direction = 'uptrend'
                strength = min((current_price - sma_50) / sma_50, 0.2) * 5  # 0-1
            elif current_price < sma_20 < sma_50:
                direction = 'downtrend'
                strength = min((sma_50 - current_price) / sma_50, 0.2) * 5
            else:
                direction = 'ranging'
                strength = 0.3
            
            return {
                'direction': direction,
                'strength': strength,
                'current_vs_sma20': (current_price - sma_20) / sma_20,
                'sma20_vs_sma50': (sma_20 - sma_50) / sma_50 if len(df) >= 50 else 0
            }
            
        except Exception as e:
            self.logger.error(f"❌ Trend calculation error: {e}")
            return {
                'direction': 'ranging',
                'strength': 0.5,
                'current_vs_sma20': 0,
                'sma20_vs_sma50': 0
            }
    
    def _leverage_from_volatility(self, atr_percent: float) -> float:
        """基於波動率計算槓桿"""
        # 波動率越高，槓桿越低
        if atr_percent < 1:
            return 10.0  # 極低波動
        elif atr_percent < 2:
            return 7.0   # 低波動
        elif atr_percent < 5:
            return 5.0   # 中等波動
        elif atr_percent < 10:
            return 3.0   # 高波動
        else:
            return 2.0   # 極高波動
    
    def _leverage_from_trend(self, trend_data: Dict) -> float:
        """基於趨勢計算槓桿"""
        strength = trend_data['strength']
        direction = trend_data['direction']
        
        # 強趨勢可以用更高槓桿
        if direction in ['uptrend', 'downtrend']:
            base_leverage = 3.0 + (strength * 5.0)  # 3-8x
        else:
            base_leverage = 2.0  # 震盪市場保守
        
        return min(base_leverage, self.max_leverage)
    
    def _leverage_from_stop_loss(self, stop_loss_distance_pct: float) -> float:
        """基於止損距離計算槓桿"""
        # 止損越緊，槓桿可以越高（因為風險已控制）
        # 但要確保不會輕易觸發
        
        if stop_loss_distance_pct < 2:
            return 2.0   # 止損太緊，容易觸發
        elif stop_loss_distance_pct < 5:
            return 5.0
        elif stop_loss_distance_pct < 10:
            return 7.0
        else:
            return 10.0  # 止損很寬
    
    def _leverage_from_capital(
        self,
        account_balance: float,
        position_size_usd: float
    ) -> float:
        """基於資金計算槓桿"""
        # 確保不過度使用資金
        position_ratio = position_size_usd / account_balance
        
        # 最多使用30%資金作為保證金
        max_margin_ratio = 0.3
        
        if position_ratio > max_margin_ratio:
            # 需要槓桿來減少保證金
            required_leverage = position_ratio / max_margin_ratio
            return min(required_leverage, self.max_leverage)
        else:
            # 資金充足，可以低槓桿
            return self.max_leverage
    
    def _calculate_confidence(
        self,
        volatility_metrics: Dict,
        trend_strength: Dict,
        stop_loss_distance: float
    ) -> float:
        """計算信心度"""
        confidence = 0.5  # 基礎信心度
        
        # 波動率穩定性加分
        if volatility_metrics['level'] in ['low', 'medium']:
            confidence += 0.2
        
        # 趨勢明確加分
        if trend_strength['strength'] > 0.6:
            confidence += 0.2
        
        # 止損合理加分
        if 3 <= stop_loss_distance <= 8:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _generate_reasoning(
        self,
        volatility_metrics: Dict,
        trend_strength: Dict,
        vol_lev: float,
        trend_lev: float,
        sl_lev: float,
        cap_lev: float,
        final_lev: float
    ) -> str:
        """生成推薦理由"""
        reasons = []
        
        # 波動率
        vol_level = volatility_metrics['level']
        reasons.append(
            f"市場波動率{vol_level}({volatility_metrics['atr_percent']:.2f}%)，"
            f"建議槓桿≤{vol_lev:.1f}x"
        )
        
        # 趨勢
        trend_dir = trend_strength['direction']
        trend_str = trend_strength['strength']
        reasons.append(
            f"當前{trend_dir}(強度{trend_str:.2f})，"
            f"建議槓桿≤{trend_lev:.1f}x"
        )
        
        # 止損
        reasons.append(f"止損距離考慮，建議槓桿≤{sl_lev:.1f}x")
        
        # 最終
        reasons.append(f"綜合評估推薦{final_lev:.1f}x槓桿")
        
        return " | ".join(reasons)
    
    def adjust_leverage_for_market_regime(
        self,
        base_leverage: float,
        market_regime: str
    ) -> float:
        """根據市場狀態調整槓桿"""
        adjustments = {
            'trending_up': 1.2,      # 上升趨勢可以略微提高
            'trending_down': 0.8,    # 下降趨勢降低
            'ranging_high_vol': 0.6, # 高波動區間大幅降低
            'ranging_low_vol': 1.0,  # 低波動區間保持
            'volatile': 0.5          # 極端波動最低
        }
        
        adjustment = adjustments.get(market_regime, 1.0)
        adjusted = base_leverage * adjustment
        
        return min(max(adjusted, 1.0), self.max_leverage)
