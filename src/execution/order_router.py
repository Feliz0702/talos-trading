import logging
import time
from typing import Dict, Optional, List
from enum import Enum
from datetime import datetime

logger = logging.getLogger('order_router')

class MarketType(Enum):
    """市場類型"""
    SPOT = "spot"
    FUTURES = "futures"

class OrderSide(Enum):
    """訂單方向"""
    BUY = "BUY"
    SELL = "SELL"

class OrderType(Enum):
    """訂單類型"""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LOSS = "STOP_LOSS"
    TAKE_PROFIT = "TAKE_PROFIT"

class OrderRouter:
    """智能訂單路由系統 - 自動選擇現貨或合約市場"""
    
    def __init__(self, spot_api, futures_api, config: Dict):
        self.spot_api = spot_api
        self.futures_api = futures_api
        self.config = config
        self.logger = logger
        
        # 交易類型啟用狀態
        self.spot_enabled = config['trading']['spot_enabled']
        self.futures_enabled = config['trading']['futures_enabled']
        
        # 訂單歷史
        self.order_history = []
        
        # 市場選擇偏好
        self.market_preference = {}  # {symbol: MarketType}
    
    def _convert_symbol_format(self, symbol: str, to_binance: bool = True) -> str:
        """
        轉換交易對格式
        
        Args:
            symbol: XXX/USDT 或 XXXUSDT
            to_binance: True = 轉為Binance格式, False = 轉為標準格式
        """
        if to_binance:
            # XXX/USDT -> XXXUSDT
            return symbol.replace('/', '')
        else:
            # XXXUSDT -> XXX/USDT
            if symbol.endswith('USDT'):
                base = symbol[:-4]
                return f"{base}/USDT"
            return symbol
    
    def select_market(
        self,
        symbol: str,
        direction: str,
        quantity: float,
        leverage: Optional[float] = None
    ) -> MarketType:
        """
        智能選擇市場
        
        規則:
        1. 如果需要槓桿 -> 合約
        2. 如果做空 -> 合約
        3. 如果合約關閉 -> 現貨
        4. 比較手續費和流動性 -> 選最優
        """
        # 規則1: 槓桿需求
        if leverage and leverage > 1.0:
            if not self.futures_enabled:
                raise ValueError("使用槓桿交易需要啟用合約")
            return MarketType.FUTURES
        
        # 規則2: 做空需求
        if direction == OrderSide.SELL.value and quantity > 0:
            # 檢查是否有持倉（現貨賣出已有倉位）
            # 這裡簡化處理，實際需要查詢倉位
            if not self.futures_enabled:
                self.logger.warning("[WARN] 做空需要啟用合約，將改用現貨")
                return MarketType.SPOT
            return MarketType.FUTURES
        
        # 規則3: 市場可用性
        if not self.futures_enabled:
            return MarketType.SPOT
        if not self.spot_enabled:
            return MarketType.FUTURES
        
        # 規則4: 檢查偏好設置
        if symbol in self.market_preference:
            return self.market_preference[symbol]
        
        # 規則5: 比較市場條件
        market_comparison = self._compare_markets(symbol)
        
        if market_comparison['futures_score'] > market_comparison['spot_score']:
            return MarketType.FUTURES
        else:
            return MarketType.SPOT
    
    def _compare_markets(self, symbol: str) -> Dict:
        """比較現貨和合約市場條件"""
        binance_symbol = self._convert_symbol_format(symbol, to_binance=True)
        
        scores = {
            'spot_score': 0,
            'futures_score': 0
        }
        
        try:
            # 比較流動性（24小時交易量）
            if self.spot_enabled:
                spot_ticker = self.spot_api.get_ticker_24hr(binance_symbol)
                spot_volume = float(spot_ticker.get('quoteVolume', 0))
                scores['spot_score'] += min(spot_volume / 10000000, 10)  # 最多10分
            
            if self.futures_enabled:
                futures_ticker = self.futures_api.get_24h_ticker(binance_symbol)
                futures_volume = float(futures_ticker.get('quoteVolume', 0))
                scores['futures_score'] += min(futures_volume / 10000000, 10)
            
            # 比較價差
            if self.spot_enabled and self.futures_enabled:
                spot_price = float(spot_ticker['lastPrice'])
                futures_price = float(futures_ticker['lastPrice'])
                spread = abs(spot_price - futures_price) / spot_price
                
                # 價差越小越好
                if spread < 0.001:  # 0.1%
                    scores['spot_score'] += 5
                    scores['futures_score'] += 5
                elif spread < 0.005:  # 0.5%
                    scores['spot_score'] += 3
                    scores['futures_score'] += 3
            
        except Exception as e:
            self.logger.error(f"[ERROR] 市場比較失敗: {e}")
            # 默認偏好現貨
            scores['spot_score'] = 5
            scores['futures_score'] = 3
        
        return scores
    
    def create_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        leverage: Optional[float] = None,
        stop_price: Optional[float] = None,
        reduce_only: bool = False,
        market_type: Optional[str] = None
    ) -> Dict:
        """
        創建訂單（自動路由）
        
        Args:
            symbol: XXX/USDT 格式
            side: BUY 或 SELL
            order_type: MARKET, LIMIT, STOP_LOSS, TAKE_PROFIT
            quantity: 數量
            price: 限價單價格
            leverage: 槓桿倍數（None = 現貨）
            stop_price: 止損/止盈價格
            reduce_only: 只減倉（合約用）
            market_type: 強制指定市場類型（'spot' 或 'futures'）
        """
        try:
            # 驗證交易對格式
            if not symbol.endswith('/USDT'):
                raise ValueError(f"交易對格式錯誤: {symbol}，必須為 XXX/USDT")
            
            # 選擇市場
            if market_type:
                selected_market = MarketType(market_type)
            else:
                selected_market = self.select_market(symbol, side, quantity, leverage)
            
            binance_symbol = self._convert_symbol_format(symbol, to_binance=True)
            
            self.logger.info(
                f"[ORDER] 路由下單: {side} {quantity} {symbol} -> {selected_market.value.upper()}"
            )
            
            # 執行訂單
            if selected_market == MarketType.SPOT:
                result = self._execute_spot_order(
                    binance_symbol, side, order_type, quantity, price
                )
            else:  # FUTURES
                # 設置槓桿
                if leverage:
                    self.futures_api.change_leverage(binance_symbol, int(leverage))
                
                result = self._execute_futures_order(
                    binance_symbol, side, order_type, quantity, 
                    price, stop_price, reduce_only
                )
            
            # 記錄訂單
            order_record = {
                'symbol': symbol,
                'market_type': selected_market.value,
                'side': side,
                'order_type': order_type,
                'quantity': quantity,
                'price': price,
                'leverage': leverage,
                'order_id': result.get('orderId'),
                'status': result.get('status'),
                'timestamp': datetime.now(),
                'raw_response': result
            }
            
            self.order_history.append(order_record)
            
            self.logger.info(
                f"[OK] 訂單已建立: {side} {quantity} {symbol} @ "
                f"{price if price else 'MARKET'} "
                f"(ID: {result.get('orderId')})"
            )
            
            return {
                'success': True,
                'market_type': selected_market.value,
                'order': order_record
            }
            
        except Exception as e:
            self.logger.error(f"[ERROR] 建立訂單失敗: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _execute_spot_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None
    ) -> Dict:
        """執行現貨訂單"""
        # 這裡需要實際的現貨API
        # 暫時返回模擬結果
        self.logger.info(f"[SPOT] 執行現貨訂單: {side} {quantity} {symbol}")
        
        return {
            'orderId': f"SPOT_{int(time.time() * 1000)}",
            'symbol': symbol,
            'status': 'FILLED',
            'executedQty': quantity,
            'price': price if price else 0,
            'type': order_type
        }
    
    def _execute_futures_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        reduce_only: bool = False
    ) -> Dict:
        """執行合約訂單"""
        if order_type == 'MARKET':
            return self.futures_api.create_market_order(
                symbol=symbol,
                side=side,
                quantity=quantity,
                reduce_only=reduce_only
            )
        
        elif order_type == 'LIMIT':
            return self.futures_api.create_limit_order(
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price,
                reduce_only=reduce_only
            )
        
        elif order_type == 'STOP_LOSS':
            return self.futures_api.create_stop_loss(
                symbol=symbol,
                side=side,
                quantity=quantity,
                stop_price=stop_price
            )
        
        elif order_type == 'TAKE_PROFIT':
            return self.futures_api.create_take_profit(
                symbol=symbol,
                side=side,
                quantity=quantity,
                stop_price=stop_price
            )
        
        else:
            raise ValueError(f"不支援的訂單類型: {order_type}")
    
    def cancel_order(
        self,
        symbol: str,
        order_id: int,
        market_type: Optional[str] = None
    ) -> Dict:
        """取消訂單"""
        try:
            binance_symbol = self._convert_symbol_format(symbol, to_binance=True)
            
            # 如果沒指定市場類型，從歷史記錄查找
            if market_type is None:
                for order in reversed(self.order_history):
                    if order['order_id'] == order_id:
                        market_type = order['market_type']
                        break
            
            if market_type == 'spot':
                result = self.spot_api.cancel_order(binance_symbol, order_id)
            else:
                result = self.futures_api.cancel_order(binance_symbol, order_id)
            
            self.logger.info(f"[OK] 訂單已取消: {order_id}")
            
            return {
                'success': True,
                'result': result
            }
            
        except Exception as e:
            self.logger.error(f"[ERROR] 取消訂單失敗: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def close_position(self, symbol: str, market_type: str = 'futures') -> Dict:
        """平倉"""
        try:
            if market_type == 'futures':
                result = self.futures_api.close_position(
                    self._convert_symbol_format(symbol, to_binance=True)
                )
                
                self.logger.info(f"[OK] 已平倉: {symbol}")
                
                return {
                    'success': True,
                    'result': result
                }
            else:
                # 現貨需要查詢餘額後賣出
                # 這裡簡化處理
                return {
                    'success': False,
                    'error': '現貨平倉尚未實作'
                }
                
        except Exception as e:
            self.logger.error(f"[ERROR] 平倉失敗: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_order_status(self, symbol: str, order_id: int, market_type: str) -> Dict:
        """查詢訂單狀態"""
        try:
            binance_symbol = self._convert_symbol_format(symbol, to_binance=True)
            
            if market_type == 'spot':
                result = self.spot_api.get_order(binance_symbol, order_id)
            else:
                result = self.futures_api.get_order(binance_symbol, order_id)
            
            return {
                'success': True,
                'order': result
            }
            
        except Exception as e:
            self.logger.error(f"[ERROR] 查詢訂單狀態失敗: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def set_market_preference(self, symbol: str, market_type: str):
        """設置市場偏好"""
        self.market_preference[symbol] = MarketType(market_type)
        self.logger.info(f"[OK] 市場偏好已設定: {symbol} -> {market_type}")
    
    def get_order_history(
        self,
        symbol: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """獲取訂單歷史"""
        history = self.order_history
        
        if symbol:
            history = [o for o in history if o['symbol'] == symbol]
        
        return history[-limit:]
