import logging
import time
from typing import Dict, List, Optional, Callable
from datetime import datetime
from threading import Thread, Event

logger = logging.getLogger('liquidation_monitor')

class LiquidationMonitor:
    """強平監控系統 - 實時監控倉位風險"""
    
    def __init__(self, futures_api, config: Dict):
        self.futures_api = futures_api
        self.config = config
        self.logger = logger
        
        # 監控參數
        self.min_liquidation_distance = config['risk_management']['futures_risk']['min_liquidation_distance']
        self.warning_threshold = self.min_liquidation_distance * 1.5  # 22.5% 警告
        self.critical_threshold = self.min_liquidation_distance * 1.2  # 18% 危險
        
        # 監控狀態
        self.monitoring = False
        self.monitor_thread = None
        self.stop_event = Event()
        
        # 回調函數
        self.on_warning: Optional[Callable] = None
        self.on_critical: Optional[Callable] = None
        self.on_liquidation_risk: Optional[Callable] = None
        
        # 追蹤倉位
        self.tracked_positions = {}
        self.alert_history = {}
    
    def calculate_liquidation_distance(
        self,
        entry_price: float,
        current_price: float,
        liquidation_price: float,
        position_side: str
    ) -> Dict:
        """
        計算強平距離
        
        Returns:
            {
                'distance_pct': 距離百分比,
                'distance_usd': 美元距離,
                'risk_level': 風險等級,
                'time_to_liquidation_estimate': 預估時間
            }
        """
        try:
            if position_side == 'LONG':
                distance_usd = current_price - liquidation_price
                distance_pct = distance_usd / current_price
            else:  # SHORT
                distance_usd = liquidation_price - current_price
                distance_pct = distance_usd / current_price
            
            # 風險等級
            if distance_pct < self.min_liquidation_distance:
                risk_level = 'EXTREME'
            elif distance_pct < self.critical_threshold:
                risk_level = 'CRITICAL'
            elif distance_pct < self.warning_threshold:
                risk_level = 'WARNING'
            else:
                risk_level = 'SAFE'
            
            # 預估強平時間（基於近期波動）
            # 簡化版：假設當前波動率持續
            # 實際應使用ATR或歷史波動率
            volatility_estimate = 0.02  # 2% 每小時（需從市場數據計算）
            
            if volatility_estimate > 0:
                hours_to_liquidation = abs(distance_pct) / volatility_estimate
            else:
                hours_to_liquidation = float('inf')
            
            return {
                'distance_pct': distance_pct * 100,  # 百分比
                'distance_usd': abs(distance_usd),
                'risk_level': risk_level,
                'hours_to_liquidation_estimate': hours_to_liquidation,
                'is_safe': distance_pct >= self.min_liquidation_distance
            }
            
        except Exception as e:
            self.logger.error(f"[ERROR] 計算強平距離失敗: {e}")
            return {
                'distance_pct': 0,
                'distance_usd': 0,
                'risk_level': 'UNKNOWN',
                'hours_to_liquidation_estimate': 0,
                'is_safe': False
            }
    
    def check_position_risk(self, position: Dict, current_price: float) -> Dict:
        """檢查單個倉位風險"""
        try:
            symbol = position['symbol']
            position_amt = float(position['positionAmt'])
            
            # 無倉位
            if position_amt == 0:
                return {
                    'symbol': symbol,
                    'has_position': False,
                    'risk_level': 'NONE'
                }
            
            # 倉位資訊
            entry_price = float(position['entryPrice'])
            liquidation_price = float(position['liquidationPrice'])
            unrealized_pnl = float(position['unRealizedProfit'])
            margin = float(position['isolatedMargin']) if position['marginType'] == 'isolated' else 0
            leverage = int(position['leverage'])
            
            position_side = 'LONG' if position_amt > 0 else 'SHORT'
            
            # 計算強平距離
            liq_distance = self.calculate_liquidation_distance(
                entry_price=entry_price,
                current_price=current_price,
                liquidation_price=liquidation_price,
                position_side=position_side
            )
            
            # 計算持倉時長
            # 注意: Binance API 不直接提供開倉時間，需要從交易歷史推算
            # 這裡簡化處理
            
            return {
                'symbol': symbol,
                'has_position': True,
                'position_side': position_side,
                'position_amt': abs(position_amt),
                'entry_price': entry_price,
                'current_price': current_price,
                'liquidation_price': liquidation_price,
                'unrealized_pnl': unrealized_pnl,
                'margin': margin,
                'leverage': leverage,
                'liquidation_distance_pct': liq_distance['distance_pct'],
                'liquidation_distance_usd': liq_distance['distance_usd'],
                'risk_level': liq_distance['risk_level'],
                'hours_to_liquidation': liq_distance['hours_to_liquidation_estimate'],
                'is_safe': liq_distance['is_safe'],
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            self.logger.error(f"[ERROR] 倉位風險檢查失敗: {e}")
            return {
                'symbol': position.get('symbol', 'UNKNOWN'),
                'has_position': False,
                'risk_level': 'ERROR'
            }
    
    def check_all_positions(self) -> List[Dict]:
        """檢查所有倉位"""
        try:
            # 獲取所有倉位
            positions = self.futures_api.get_position_risk()
            
            # 獲取當前價格
            tickers = self.futures_api.get_ticker_price()
            price_map = {t['symbol']: float(t['price']) for t in tickers}
            
            risk_reports = []
            
            for position in positions:
                position_amt = float(position['positionAmt'])
                
                # 只檢查有倉位的
                if position_amt == 0:
                    continue
                
                symbol = position['symbol']
                current_price = price_map.get(symbol, 0)
                
                if current_price == 0:
                    self.logger.warning(f"[WARN] 找不到 {symbol} 最新價格")
                    continue
                
                risk_report = self.check_position_risk(position, current_price)
                
                if risk_report['has_position']:
                    risk_reports.append(risk_report)
                    
                    # 觸發警報
                    self._trigger_alerts(risk_report)
            
            return risk_reports
            
        except Exception as e:
            self.logger.error(f"[ERROR] 檢查所有倉位失敗: {e}")
            return []
    
    def _trigger_alerts(self, risk_report: Dict):
        """觸發警報"""
        symbol = risk_report['symbol']
        risk_level = risk_report['risk_level']
        
        # 避免重複警報（5分鐘內）
        last_alert = self.alert_history.get(symbol, {})
        last_alert_time = last_alert.get('timestamp', datetime.min)
        
        time_since_last = (datetime.now() - last_alert_time).total_seconds()
        
        if time_since_last < 300:  # 5分鐘
            return
        
        # 發送警報
        if risk_level == 'EXTREME' and self.on_liquidation_risk:
            self.on_liquidation_risk(risk_report)
            self.logger.critical(
                f"[LIQUIDATION] 強平風險: {symbol} - "
                f"距離強平: {risk_report['liquidation_distance_pct']:.2f}%"
            )
        
        elif risk_level == 'CRITICAL' and self.on_critical:
            self.on_critical(risk_report)
            self.logger.error(
                f"[CRITICAL] 高風險: {symbol} - "
                f"距離強平: {risk_report['liquidation_distance_pct']:.2f}%"
            )
        
        elif risk_level == 'WARNING' and self.on_warning:
            self.on_warning(risk_report)
            self.logger.warning(
                f"[WARNING] 警告: {symbol} - "
                f"距離強平: {risk_report['liquidation_distance_pct']:.2f}%"
            )
        
        # 記錄警報
        self.alert_history[symbol] = {
            'timestamp': datetime.now(),
            'risk_level': risk_level,
            'distance_pct': risk_report['liquidation_distance_pct']
        }
    
    def suggest_action(self, risk_report: Dict) -> Dict:
        """建議操作"""
        risk_level = risk_report['risk_level']
        symbol = risk_report['symbol']
        
        suggestions = {
            'EXTREME': {
                'action': 'CLOSE_IMMEDIATELY',
                'message': f'立即平倉 {symbol}，強平風險極高',
                'urgency': 'CRITICAL',
                'options': [
                    '市價全部平倉',
                    '追加保證金（不推薦）'
                ]
            },
            'CRITICAL': {
                'action': 'REDUCE_POSITION',
                'message': f'減少 {symbol} 倉位至少50%',
                'urgency': 'HIGH',
                'options': [
                    '減倉50%',
                    '降低槓桿',
                    '追加保證金'
                ]
            },
            'WARNING': {
                'action': 'MONITOR_CLOSELY',
                'message': f'密切監控 {symbol}，考慮減倉',
                'urgency': 'MEDIUM',
                'options': [
                    '設置更緊的止損',
                    '減倉25%',
                    '降低槓桿'
                ]
            },
            'SAFE': {
                'action': 'CONTINUE',
                'message': f'{symbol} 倉位安全',
                'urgency': 'LOW',
                'options': []
            }
        }
        
        return suggestions.get(risk_level, suggestions['SAFE'])
    
    def start_monitoring(self, interval: int = 30):
        """
        啟動實時監控
        
        Args:
            interval: 檢查間隔（秒）
        """
        if self.monitoring:
            self.logger.warning("[WARN] 強平監控已在運行")
            return
        
        self.monitoring = True
        self.stop_event.clear()
        
        def monitor_loop():
            self.logger.info(f"[MONITOR] 強平監控已啟動 (間隔: {interval}s)")
            
            while not self.stop_event.is_set():
                try:
                    risk_reports = self.check_all_positions()
                    
                    # 統計
                    total_positions = len(risk_reports)
                    at_risk = sum(1 for r in risk_reports if not r['is_safe'])
                    
                    if at_risk > 0:
                        self.logger.warning(
                            f"[WARN] 風險倉位: {at_risk}/{total_positions}"
                        )
                    else:
                        self.logger.debug(
                            f"[OK] 全部倉位安全: {total_positions}"
                        )
                    
                except Exception as e:
                    self.logger.error(f"[ERROR] 監控循環發生錯誤: {e}")
                
                # 等待下次檢查
                self.stop_event.wait(interval)
            
            self.logger.info("[MONITOR] 強平監控已停止")
        
        self.monitor_thread = Thread(target=monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def stop_monitoring(self):
        """停止監控"""
        if not self.monitoring:
            return
        
        self.logger.info("[MONITOR] 正在停止強平監控...")
        self.stop_event.set()
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        self.monitoring = False
    
    def get_portfolio_risk_summary(self) -> Dict:
        """獲取投資組合風險摘要"""
        risk_reports = self.check_all_positions()
        
        if not risk_reports:
            return {
                'total_positions': 0,
                'at_risk_count': 0,
                'safe_count': 0,
                'average_liquidation_distance': 0,
                'min_liquidation_distance': 0,
                'total_unrealized_pnl': 0,
                'risk_level': 'NONE'
            }
        
        at_risk = [r for r in risk_reports if not r['is_safe']]
        safe = [r for r in risk_reports if r['is_safe']]
        
        avg_distance = sum(r['liquidation_distance_pct'] for r in risk_reports) / len(risk_reports)
        min_distance = min(r['liquidation_distance_pct'] for r in risk_reports)
        total_pnl = sum(r['unrealized_pnl'] for r in risk_reports)
        
        # 整體風險等級
        if min_distance < self.min_liquidation_distance * 100:
            overall_risk = 'EXTREME'
        elif min_distance < self.critical_threshold * 100:
            overall_risk = 'CRITICAL'
        elif min_distance < self.warning_threshold * 100:
            overall_risk = 'WARNING'
        else:
            overall_risk = 'SAFE'
        
        return {
            'total_positions': len(risk_reports),
            'at_risk_count': len(at_risk),
            'safe_count': len(safe),
            'average_liquidation_distance': avg_distance,
            'min_liquidation_distance': min_distance,
            'total_unrealized_pnl': total_pnl,
            'risk_level': overall_risk,
            'positions': risk_reports
        }
