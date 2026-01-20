import re
import logging
from typing import List, Dict, Optional

logger = logging.getLogger('symbol_validator')

class SymbolValidator:
    """交易對格式驗證器 - 強制 XXX/USDT 格式"""
    
    # 標準格式正則表達式
    SYMBOL_PATTERN = r'^[A-Z0-9]{2,10}/USDT$'
    
    # Binance API 格式映射
    BINANCE_SPOT_FORMAT = '{base}USDT'      # 現貨: BTCUSDT
    BINANCE_FUTURES_FORMAT = '{base}USDT'   # 期貨: BTCUSDT
    
    def __init__(self):
        self.pattern = re.compile(self.SYMBOL_PATTERN)
        self.logger = logger
    
    def validate(self, symbol: str) -> bool:
        """驗證交易對格式"""
        if not symbol or not isinstance(symbol, str):
            return False
        
        is_valid = bool(self.pattern.match(symbol))
        
        if not is_valid:
            self.logger.warning(f"❌ Invalid symbol format: {symbol}. Expected: XXX/USDT")
        
        return is_valid
    
    def normalize(self, symbol: str) -> Optional[str]:
        """
        標準化交易對格式
        
        支援輸入格式:
        - BTCUSDT -> BTC/USDT
        - btc/usdt -> BTC/USDT
        - BTC-USDT -> BTC/USDT
        """
        if not symbol:
            return None
        
        # 移除空格
        symbol = symbol.strip()
        
        # 轉大寫
        symbol = symbol.upper()
        
        # 處理不同分隔符
        if '-' in symbol:
            symbol = symbol.replace('-', '/')
        elif '/' not in symbol and symbol.endswith('USDT'):
            # BTCUSDT -> BTC/USDT
            base = symbol[:-4]
            symbol = f"{base}/USDT"
        
        # 驗證最終格式
        if self.validate(symbol):
            return symbol
        else:
            self.logger.error(f"❌ Cannot normalize symbol: {symbol}")
            return None
    
    def to_binance_spot(self, symbol: str) -> Optional[str]:
        """
        轉換為 Binance 現貨格式
        BTC/USDT -> BTCUSDT
        """
        normalized = self.normalize(symbol)
        if not normalized:
            return None
        
        base = normalized.split('/')[0]
        return f"{base}USDT"
    
    def to_binance_futures(self, symbol: str) -> Optional[str]:
        """
        轉換為 Binance 期貨格式
        BTC/USDT -> BTCUSDT (永續合約)
        """
        # 期貨格式與現貨相同
        return self.to_binance_spot(symbol)
    
    def from_binance(self, binance_symbol: str) -> Optional[str]:
        """
        從 Binance 格式轉回標準格式
        BTCUSDT -> BTC/USDT
        """
        if not binance_symbol or not binance_symbol.endswith('USDT'):
            return None
        
        base = binance_symbol[:-4]
        standard_symbol = f"{base}/USDT"
        
        if self.validate(standard_symbol):
            return standard_symbol
        else:
            return None
    
    def batch_validate(self, symbols: List[str]) -> Dict[str, bool]:
        """批量驗證交易對"""
        results = {}
        for symbol in symbols:
            results[symbol] = self.validate(symbol)
        return results
    
    def filter_valid(self, symbols: List[str]) -> List[str]:
        """過濾出有效的交易對"""
        valid_symbols = []
        for symbol in symbols:
            normalized = self.normalize(symbol)
            if normalized:
                valid_symbols.append(normalized)
        
        self.logger.info(f"✅ Filtered {len(valid_symbols)}/{len(symbols)} valid symbols")
        return valid_symbols
