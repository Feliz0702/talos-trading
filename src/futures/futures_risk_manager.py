import numpy as np
import pandas as pd
import logging
from typing import Dict, Optional, List
from datetime import datetime

logger = logging.getLogger('futures_risk_manager')

class FuturesRiskManager:
    """合約交易風險管理器"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.logger = logger
        
        # 槓桿限制
        self.max_leverage = config['trading']['leverage']['futures_max']
        self.default_leverage = config['trading']['leverage']['futures_default']
        
        # 倉位限制
        self.max_position_value = config['trading']['max_position_per_symbol']
        self.max_futures_positions = config['trading']['max_futures_positions']
        
        # 風險參數
        self.risk_per_trade = config['trading']['risk_per_trade']
        self.max_daily_loss = config['trading']['max_daily_loss']
        
        # 追蹤狀態
        self.active_futures_positions = {}
        self.daily_pnl = 0.0
        self.daily_trades = []
    
    def calculate_position_size(
        self,
        symbol: str,
        entry_price: float,
        stop_loss_price: float,
        account_balance: float,
        leverage: Optional[float] = None,
        direction: str = 'long'
    ) -> Dict:
        """
        計算合約倉位大小
        
        Args:
            symbol: 交易對 (格式: XXX/USDT)
            entry_price: 入場價格
            stop_loss_price: 止損價格
            account_balance: 帳戶餘額
            leverage: 槓桿倍數 (None則使用預設值)
            direction: 'long' 或 'short'
        
        Returns:
            倉位資訊字典
        """
        try:
            # 驗證交易對格式
            if not symbol.endswith('/USDT'):
                raise ValueError(f"Invalid symbol format: {symbol}. Must be XXX/USDT")
            
            # 使用預設槓桿
            if leverage is None:
                leverage = self.default_leverage
            
            # 槓桿限制
            leverage = min(leverage, self.max_leverage)
            leverage = max(leverage, 1.0)
            
            # 計算風險金額
            risk_amount = account_balance * self.risk_per_trade
            
            # 計算止損距離
            if direction == 'long':
                stop_distance = abs(entry_price - stop_loss_price)
                stop_distance_pct = stop_distance / entry_price
            else:  # short
                stop_distance = abs(stop_loss_price - entry_price)
                stop_distance_pct = stop_distance / entry_price
            
            # 計算倉位大小（USDT名義價值）
            # 風險金額 = 倉位大小 × 止損距離百分比
            position_size_usdt = risk_amount / stop_distance_pct
            
            # 考慮槓桿後的實際保證金需求
            required_margin = position_size_usdt / leverage
            
            # 檢查保證金是否超過限制
            if required_margin > self.max_position_value:
                position_size_usdt = self.max_position_value * leverage
                required_margin = self.max_position_value
                self.logger.warning(
                    f"⚠️ Position size reduced to max: ${required_margin:.2f} "
                    f"(${position_size_usdt:.2f} notional with {leverage}x)"
                )
            
            # 計算合約數量（以幣種單位）
            contracts = position_size_usdt / entry_price
            
            # 計算潛在盈虧
            liquidation_price = self._calculate_liquidation_price(
                entry_price, leverage, direction
            )
            
            max_loss = risk_amount  # 最大虧損 = 風險金額
            
            # 如果做多，目標獲利在上方；如果做空，目標獲利在下方
            if direction == 'long':
                take_profit_price = entry_price * (1 + stop_distance_pct * 2)  # 2:1 風報比
                max_profit = contracts * (take_profit_price - entry_price)
            else:
                take_profit_price = entry_price * (1 - stop_distance_pct * 2)
                max_profit = contracts * (entry_price - take_profit_price)
            
            return {
                'symbol': symbol,
                'direction': direction,
                'entry_price': entry_price,
                'contracts': round(contracts, 6),
                'position_size_usdt': position_size_usdt,
                'required_margin': required_margin,
                'leverage': leverage,
                'stop_loss_price': stop_loss_price,
                'take_profit_price': take_profit_price,
                'liquidation_price': liquidation_price,
                'stop_distance_pct': stop_distance_pct * 100,
                'max_loss': max_loss,
                'max_profit': max_profit,
                'risk_reward_ratio': max_profit / max_loss if max_loss > 0 else 0,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Position size calculation error: {e}")
            return None
    
    def _calculate_liquidation_price(
        self,
        entry_price: float,
        leverage: float,
        direction: str
    ) -> float:
        """計算強平價格（簡化版）"""
        # 維持保證金率假設為 0.5%
        maintenance_margin_rate = 0.005
        
        if direction == 'long':
            # 做多強平價 = 入場價 × (1 - 1/槓桿 + 維持保證金率)
            liquidation_price = entry_price * (1 - 1/leverage + maintenance_margin_rate)
        else:
            # 做空強平價 = 入場價 × (1 + 1/槓桿 - 維持保證金率)
            liquidation_price = entry_price * (1 + 1/leverage - maintenance_margin_rate)
        
        return round(liquidation_price, 2)
    
    def validate_futures_trade(
        self,
        symbol: str,
        position_info: Dict,
        account_balance: float
    ) -> Dict:
        """
        驗證合約交易是否符合風險規則
        
        Returns:
            {'approved': bool, 'reason': str, 'warnings': List[str]}
        """
        warnings = []
        
        try:
            # 檢查1: 交易對格式
            if not symbol.endswith('/USDT'):
                return {
                    'approved': False,
                    'reason': f"Invalid symbol format: {symbol}. Must be XXX/USDT",
                    'warnings': []
                }
            
            # 檢查2: 合約倉位數量限制
            if len(self.active_futures_positions) >= self.max_futures_positions:
                return {
                    'approved': False,
                    'reason': f"Max futures positions reached ({self.max_futures_positions})",
                    'warnings': []
                }
            
            # 檢查3: 保證金充足性
            required_margin = position_info['required_margin']
            if required_margin > account_balance * 0.3:
                warnings.append(
                    f"⚠️ High margin usage: ${required_margin:.2f} "
                    f"({required_margin/account_balance*100:.1f}% of account)"
                )
            
            # 檢查4: 槓桿合理性
            leverage = position_info['leverage']
            if leverage > 5.0:
                warnings.append(f"⚠️ High leverage: {leverage}x")
            
            # 檢查5: 強平距離
            entry_price = position_info['entry_price']
            liquidation_price = position_info['liquidation_price']
            liq_distance = abs(entry_price - liquidation_price) / entry_price * 100
            
            if liq_distance < 10:  # 強平距離 < 10%
                return {
                    'approved': False,
                    'reason': f"Liquidation too close: {liq_distance:.1f}%",
                    'warnings': warnings
                }
            
            if liq_distance < 20:
                warnings.append(f"⚠️ Liquidation distance: {liq_distance:.1f}%")
            
            # 檢查6: 每日虧損限制
            if abs(self.daily_pnl) > account_balance * self.max_daily_loss:
                return {
                    'approved': False,
                    'reason': f"Daily loss limit reached: ${abs(self.daily_pnl):.2f}",
                    'warnings': warnings
                }
            
            # 檢查7: 風報比
            risk_reward = position_info['risk_reward_ratio']
            if risk_reward < 1.5:
                warnings.append(f"⚠️ Low risk-reward ratio: {risk_reward:.2f}")
            
            # 全部通過
            return {
                'approved': True,
                'reason': 'All risk checks passed',
                'warnings': warnings
            }
            
        except Exception as e:
            self.logger.error(f"❌ Trade validation error: {e}")
            return {
                'approved': False,
                'reason': f'Validation error: {str(e)}',
                'warnings': []
            }
    
    def add_position(self, symbol: str, position_info: Dict):
        """添加活躍倉位"""
        self.active_futures_positions[symbol] = position_info
        self.logger.info(
            f"📈 Added {position_info['direction'].upper()} position: {symbol} "
            f"@ ${position_info['entry_price']:.2f} "
            f"({position_info['leverage']:.1f}x leverage)"
        )
    
    def remove_position(self, symbol: str, realized_pnl: float):
        """移除已平倉位"""
        if symbol in self.active_futures_positions:
            position = self.active_futures_positions.pop(symbol)
            self.daily_pnl += realized_pnl
            
            self.logger.info(
                f"📉 Closed position: {symbol} "
                f"PnL: ${realized_pnl:.2f} "
                f"(Daily total: ${self.daily_pnl:.2f})"
            )
    
    def get_portfolio_risk(self) -> Dict:
        """獲取投資組合風險指標"""
        total_margin = sum(
            pos['required_margin'] 
            for pos in self.active_futures_positions.values()
        )
        
        total_notional = sum(
            pos['position_size_usdt'] 
            for pos in self.active_futures_positions.values()
        )
        
        avg_leverage = (
            total_notional / total_margin 
            if total_margin > 0 else 0
        )
        
        return {
            'active_positions': len(self.active_futures_positions),
            'total_margin_used': total_margin,
            'total_notional_value': total_notional,
            'average_leverage': avg_leverage,
            'daily_pnl': self.daily_pnl,
            'positions': list(self.active_futures_positions.keys())
        }
