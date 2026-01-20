import hmac
import hashlib
import time
import requests
import logging
from typing import Dict, List, Optional
from urllib.parse import urlencode

logger = logging.getLogger('binance_futures_api')

class BinanceFuturesAPI:
    """Binance 永續合約 API 包裝器 - 修復版"""
    
    def __init__(self, api_key: str, api_secret: str, is_testnet: bool = True):
        """
        初始化 API
        
        Args:
            api_key: API金鑰
            api_secret: API密鑰
            is_testnet: True=測試網, False=實盤
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.is_testnet = is_testnet
        
        # API 端點 - 根據模式選擇
        if is_testnet:
            self.base_url = "https://testnet.binancefuture.com"
            logger.info("[TESTNET MODE] 使用測試網")
        else:
            self.base_url = "https://fapi.binance.com"
            logger.warning("[REAL MODE] 使用實盤！")
        
        self.logger = logger
        
        # Session 設置
        self.session = requests.Session()
        self.session.headers.update({
            'X-MBX-APIKEY': api_key
        })
        
        # 重試設置
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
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
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.Timeout:
            self.logger.error("[ERROR] API請求超時")
            raise
        except requests.exceptions.ConnectionError as e:
            self.logger.error(f"[ERROR] 網路連線錯誤: {e}")
            raise
        except requests.exceptions.HTTPError as e:
            self.logger.error(f"[ERROR] HTTP錯誤: {e}")
            if hasattr(e.response, 'text'):
                self.logger.error(f"Response: {e.response.text}")
            raise
        except Exception as e:
            self.logger.error(f"[ERROR] API請求失敗: {e}")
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
        """下單"""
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
            f"[ORDER] {side} {quantity} {symbol} @ "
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
    
    def cancel_order(self, symbol: str, order_id: int) -> Dict:
        """取消訂單"""
        params = {
            'symbol': symbol,
            'orderId': order_id
        }
        
        result = self._request('DELETE', '/fapi/v1/order', params, signed=True)
        self.logger.info(f"[CANCEL] 訂單已取消: {order_id}")
        return result
    
    def close_position(self, symbol: str) -> Dict:
        """一鍵平倉"""
        positions = self.get_position_risk(symbol)
        
        for position in positions:
            if position['symbol'] == symbol:
                position_amt = float(position['positionAmt'])
                
                if position_amt == 0:
                    self.logger.info(f"[INFO] 無持倉需平倉: {symbol}")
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
                
                self.logger.info(f"[CLOSE] 倉位已平倉: {symbol}")
                return result
        
        return {'message': 'Position not found'}


# 使用範例
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    # 設置日誌 - 移除emoji
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('api_test.log', encoding='utf-8')
        ]
    )
    
    load_dotenv()
    
    # 初始化 API（測試網）
    api = BinanceFuturesAPI(
        api_key=os.getenv('BINANCE_FUTURES_API_KEY', ''),
        api_secret=os.getenv('BINANCE_FUTURES_API_SECRET', ''),
        is_testnet=True  # True=測試網, False=實盤
    )
    
    try:
        # 測試連接
        print("=== 測試 API 連接 ===")
        exchange_info = api.get_exchange_info()
        print(f"[OK] 連接成功，交易所數量: {len(exchange_info['symbols'])}")
        
        # 獲取 BTC 價格
        print("\n=== 獲取 BTC 價格 ===")
        btc_price = api.get_ticker_price('BTCUSDT')
        print(f"BTC/USDT: ${float(btc_price['price']):,.2f}")
        
        # 獲取帳戶資訊
        print("\n=== 獲取帳戶資訊 ===")
        account = api.get_account_info()
        print(f"總資產: ${float(account['totalWalletBalance']):,.2f}")
        print(f"可用餘額: ${float(account['availableBalance']):,.2f}")
        
        # 獲取倉位
        print("\n=== 獲取倉位 ===")
        positions = api.get_position_risk()
        active_positions = [p for p in positions if float(p['positionAmt']) != 0]
        print(f"活躍倉位數: {len(active_positions)}")
        
        for pos in active_positions[:3]:
            print(f"  {pos['symbol']}: {pos['positionAmt']} @ ${pos['entryPrice']}")
        
    except Exception as e:
        print(f"[ERROR] 錯誤: {e}")
        import traceback
        traceback.print_exc()
