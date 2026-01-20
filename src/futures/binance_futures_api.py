import hmac
import hashlib
import time
import requests
import logging
from typing import Dict, List, Optional
from urllib.parse import urlencode

logger = logging.getLogger('binance_futures_api')

class BinanceFuturesAPI:
    """Binance 永續合約 API 包裝器"""
    
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        testnet: bool = True,
        is_testnet: Optional[bool] = None,
    ):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet if is_testnet is None else is_testnet
        
        self.base_url = "https://fapi.binance.com"
        logger.info("[MAINNET] 使用 Binance 合約實盤")
        
        self.logger = logger
        self.session = requests.Session()
        self.session.headers.update({
            'X-MBX-APIKEY': api_key
        })
        
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=frozenset(["GET", "POST", "DELETE"]),
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
    
    def _generate_signature(self, params: Dict) -> str:
        """生成簽名"""
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        signed: bool = False
    ) -> Dict:
        """發送 API 請求"""
        url = f"{self.base_url}{endpoint}"
        
        if params is None:
            params = {}
        
        if signed:
            params['timestamp'] = int(time.time() * 1000)
            params['signature'] = self._generate_signature(params)
        
        try:
            if method == 'GET':
                response = self.session.get(url, params=params, timeout=30)
            elif method == 'POST':
                response = self.session.post(url, params=params, timeout=30)
            elif method == 'DELETE':
                response = self.session.delete(url, params=params, timeout=30)
            else:
                raise ValueError(f"不支援的 HTTP 方法: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.Timeout as e:
            self.logger.error(f"[ERROR] API 請求逾時: {e}")
            raise
        except requests.exceptions.ConnectionError as e:
            self.logger.error(f"[ERROR] 網路連線錯誤: {e}")
            raise
        except requests.exceptions.HTTPError as e:
            self.logger.error(f"[ERROR] HTTP 錯誤: {e}")
            if hasattr(e, 'response') and hasattr(e.response, 'text'):
                self.logger.error(f"Response: {e.response.text}")
            raise
        except requests.exceptions.RequestException as e:
            self.logger.error(f"[ERROR] API 請求失敗: {e}")
            if hasattr(e, 'response') and hasattr(e.response, 'text'):
                self.logger.error(f"Response: {e.response.text}")
            raise
    
    # ==================== 市場資料 ====================
    
    def get_exchange_info(self) -> Dict:
        """獲取交易所資訊"""
        return self._request('GET', '/fapi/v1/exchangeInfo')
    
    def get_klines(
        self,
        symbol: str,
        interval: str,
        limit: int = 500,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List:
        """
        獲取 K線資料
        
        Args:
            symbol: Binance格式 (BTCUSDT)
            interval: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M
            limit: 最多1500
        """
        params = {
            'symbol': symbol,
            'interval': interval,
            'limit': limit
        }
        
        if start_time:
            params['startTime'] = start_time
        if end_time:
            params['endTime'] = end_time
        
        return self._request('GET', '/fapi/v1/klines', params)
    
    def get_ticker_price(self, symbol: Optional[str] = None) -> Dict:
        """獲取最新價格"""
        params = {}
        if symbol:
            params['symbol'] = symbol
        
        return self._request('GET', '/fapi/v1/ticker/price', params)
    
    def get_24h_ticker(self, symbol: Optional[str] = None) -> Dict:
        """獲取 24 小時行情"""
        params = {}
        if symbol:
            params['symbol'] = symbol
        
        return self._request('GET', '/fapi/v1/ticker/24hr', params)
    
    def get_orderbook(self, symbol: str, limit: int = 100) -> Dict:
        """獲取訂單簿"""
        params = {
            'symbol': symbol,
            'limit': limit
        }
        return self._request('GET', '/fapi/v1/depth', params)
    
    # ==================== 帳戶資訊 ====================
    
    def get_account_info(self) -> Dict:
        """獲取帳戶資訊"""
        return self._request('GET', '/fapi/v2/account', signed=True)
    
    def get_balance(self) -> List[Dict]:
        """獲取帳戶餘額"""
        account_info = self.get_account_info()
        return account_info.get('assets', [])
    
    def get_position_risk(self, symbol: Optional[str] = None) -> List[Dict]:
        """獲取倉位資訊"""
        params = {}
        if symbol:
            params['symbol'] = symbol
        
        return self._request('GET', '/fapi/v2/positionRisk', params, signed=True)
    
    # ==================== 槓桿與保證金 ====================
    
    def change_leverage(self, symbol: str, leverage: int) -> Dict:
        """
        調整槓桿倍數
        
        Args:
            symbol: BTCUSDT
            leverage: 1-125
        """
        params = {
            'symbol': symbol,
            'leverage': leverage
        }
        
        result = self._request('POST', '/fapi/v1/leverage', params, signed=True)
        self.logger.info(f"[OK] 槓桿已調整: {symbol} -> {leverage}x")
        return result
    
    def change_margin_type(self, symbol: str, margin_type: str) -> Dict:
        """
        切換保證金模式
        
        Args:
            margin_type: ISOLATED (逐倉) 或 CROSSED (全倉)
        """
        params = {
            'symbol': symbol,
            'marginType': margin_type
        }
        
        result = self._request('POST', '/fapi/v1/marginType', params, signed=True)
        self.logger.info(f"[OK] 保證金模式已切換: {symbol} -> {margin_type}")
        return result
    
    # ==================== 訂單管理 ====================
    
    def create_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        time_in_force: str = 'GTC',
        reduce_only: bool = False,
        stop_price: Optional[float] = None,
        close_position: bool = False
    ) -> Dict:
        """
        下單
        
        Args:
            symbol: BTCUSDT
            side: BUY 或 SELL
            order_type: LIMIT, MARKET, STOP, TAKE_PROFIT, STOP_MARKET, TAKE_PROFIT_MARKET
            quantity: 數量
            price: 限價單價格
            time_in_force: GTC, IOC, FOK
            reduce_only: 只減倉
            stop_price: 觸發價
            close_position: 平倉
        """
        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity
        }
        
        if price:
            params['price'] = price
        
        if order_type == 'LIMIT':
            params['timeInForce'] = time_in_force
        
        if reduce_only:
            params['reduceOnly'] = 'true'
        
        if stop_price:
            params['stopPrice'] = stop_price
        
        if close_position:
            params['closePosition'] = 'true'
        
        result = self._request('POST', '/fapi/v1/order', params, signed=True)
        
        self.logger.info(
            f"[ORDER] 已建立訂單: {side} {quantity} {symbol} @ "
            f"{price if price else 'MARKET'} (Type: {order_type})"
        )
        
        return result
    
    def create_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        reduce_only: bool = False
    ) -> Dict:
        """市價單快捷方法"""
        return self.create_order(
            symbol=symbol,
            side=side,
            order_type='MARKET',
            quantity=quantity,
            reduce_only=reduce_only
        )
    
    def create_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = 'GTC',
        reduce_only: bool = False
    ) -> Dict:
        """限價單快捷方法"""
        return self.create_order(
            symbol=symbol,
            side=side,
            order_type='LIMIT',
            quantity=quantity,
            price=price,
            time_in_force=time_in_force,
            reduce_only=reduce_only
        )
    
    def create_stop_loss(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float
    ) -> Dict:
        """止損單"""
        return self.create_order(
            symbol=symbol,
            side=side,
            order_type='STOP_MARKET',
            quantity=quantity,
            stop_price=stop_price,
            reduce_only=True
        )
    
    def create_take_profit(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float
    ) -> Dict:
        """止盈單"""
        return self.create_order(
            symbol=symbol,
            side=side,
            order_type='TAKE_PROFIT_MARKET',
            quantity=quantity,
            stop_price=stop_price,
            reduce_only=True
        )
    
    def cancel_order(self, symbol: str, order_id: int) -> Dict:
        """取消訂單"""
        params = {
            'symbol': symbol,
            'orderId': order_id
        }
        
        result = self._request('DELETE', '/fapi/v1/order', params, signed=True)
        self.logger.info(f"[CANCEL] 訂單已取消: {order_id}")
        return result
    
    def cancel_all_orders(self, symbol: str) -> Dict:
        """取消所有訂單"""
        params = {'symbol': symbol}
        
        result = self._request('DELETE', '/fapi/v1/allOpenOrders', params, signed=True)
        self.logger.info(f"[CANCEL] 已取消該交易對所有訂單: {symbol}")
        return result
    
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """查詢未成交訂單"""
        params = {}
        if symbol:
            params['symbol'] = symbol
        
        return self._request('GET', '/fapi/v1/openOrders', params, signed=True)
    
    def get_order(self, symbol: str, order_id: int) -> Dict:
        """查詢訂單"""
        params = {
            'symbol': symbol,
            'orderId': order_id
        }
        
        return self._request('GET', '/fapi/v1/order', params, signed=True)
    
    # ==================== 倉位管理 ====================
    
    def close_position(self, symbol: str) -> Dict:
        """
        一鍵平倉
        """
        # 獲取當前倉位
        positions = self.get_position_risk(symbol)
        
        for position in positions:
            if position['symbol'] == symbol:
                position_amt = float(position['positionAmt'])
                
                if position_amt == 0:
                    self.logger.info(f"[INFO] 無持倉可平倉: {symbol}")
                    return {'message': 'No position'}
                
                # 確定平倉方向
                side = 'SELL' if position_amt > 0 else 'BUY'
                quantity = abs(position_amt)
                
                # 市價平倉
                result = self.create_market_order(
                    symbol=symbol,
                    side=side,
                    quantity=quantity,
                    reduce_only=True
                )
                
                self.logger.info(f"[OK] 已平倉: {symbol}")
                return result
        
        return {'message': 'Position not found'}
    
    # ==================== 資金費率 ====================
    
    def get_funding_rate(self, symbol: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """獲取資金費率歷史"""
        params = {'limit': limit}
        if symbol:
            params['symbol'] = symbol
        
        return self._request('GET', '/fapi/v1/fundingRate', params)
    
    def get_current_funding_rate(self, symbol: str) -> Dict:
        """獲取當前資金費率"""
        params = {'symbol': symbol}
        return self._request('GET', '/fapi/v1/premiumIndex', params)
    
    # ==================== 交易歷史 ====================
    
    def get_trades(self, symbol: str, limit: int = 500) -> List[Dict]:
        """獲取成交歷史"""
        params = {
            'symbol': symbol,
            'limit': limit
        }
        
        return self._request('GET', '/fapi/v1/userTrades', params, signed=True)
    
    def get_income_history(
        self,
        symbol: Optional[str] = None,
        income_type: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        獲取收益歷史
        
        Args:
            income_type: TRANSFER, WELCOME_BONUS, REALIZED_PNL, FUNDING_FEE, 
                        COMMISSION, INSURANCE_CLEAR
        """
        params = {'limit': limit}
        
        if symbol:
            params['symbol'] = symbol
        if income_type:
            params['incomeType'] = income_type
        
        return self._request('GET', '/fapi/v1/income', params, signed=True)
