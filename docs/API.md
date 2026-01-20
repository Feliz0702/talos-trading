# 📚 Talos Crypto API 文檔

完整的 API 參考文檔

---

## 目錄

- [核心模塊](#核心模塊)
  - [SymbolValidator](#symbolvalidator)
  - [UnifiedCryptoScreener](#unifiedcryptoscreener)
  - [AIEnhancedTurtleStrategy](#aienhancedturtlestrategy)
- [期貨交易](#期貨交易)
  - [BinanceFuturesAPI](#binancefuturesapi)
  - [FuturesRiskManager](#futuresriskmanager)
  - [LiquidationMonitor](#liquidationmonitor)
  - [DynamicLeverageCalculator](#dynamicleveragecalculator)
- [訂單執行](#訂單執行)
  - [OrderRouter](#orderrouter)
- [監控通知](#監控通知)
  - [TradingDiscordBot](#tradingdiscordbot)

---

## 核心模塊

### SymbolValidator

交易對格式驗證器，強制執行 `XXX/USDT` 格式。

#### 初始化

```python
from src.core.symbol_validator import SymbolValidator

validator = SymbolValidator()
```

#### 方法

##### `validate(symbol: str) -> bool`

驗證交易對格式是否符合標準。

**參數:**
- `symbol` (str): 交易對字符串

**返回:**
- `bool`: 格式是否有效

**示例:**
```python
validator.validate('BTC/USDT')  # True
validator.validate('BTCUSDT')   # False
validator.validate('BTC-USDT')  # False
```

##### `normalize(symbol: str) -> Optional[str]`

標準化交易對格式。

**參數:**
- `symbol` (str): 任意格式的交易對

**返回:**
- `str`: 標準格式 (`XXX/USDT`)，如果無法標準化則返回 `None`

**示例:**
```python
validator.normalize('BTCUSDT')   # 'BTC/USDT'
validator.normalize('btc/usdt')  # 'BTC/USDT'
validator.normalize('BTC-USDT')  # 'BTC/USDT'
```

##### `to_binance_spot(symbol: str) -> Optional[str]`

轉換為 Binance 現貨格式。

**示例:**
```python
validator.to_binance_spot('BTC/USDT')  # 'BTCUSDT'
```

##### `to_binance_futures(symbol: str) -> Optional[str]`

轉換為 Binance 期貨格式。

**示例:**
```python
validator.to_binance_futures('BTC/USDT')  # 'BTCUSDT'
```

##### `from_binance(binance_symbol: str) -> Optional[str]`

從 Binance 格式轉回標準格式。

**示例:**
```python
validator.from_binance('BTCUSDT')  # 'BTC/USDT'
```

---

### UnifiedCryptoScreener

統一的加密貨幣篩選系統，支援現貨和期貨市場。

#### 初始化

```python
from src.core.unified_screener import UnifiedCryptoScreener

config = {
    'trading': {'spot_enabled': True, 'futures_enabled': True},
    'screening': {
        'min_volume_24h': 5000000,
        'min_atr_percent': 3.0,
        'max_atr_percent': 20.0,
        'top_n': 5
    }
}

screener = UnifiedCryptoScreener(config)
```

#### 方法

##### `get_binance_symbols(market_type: str = 'spot') -> List[str]`

從 Binance 獲取所有 USDT 交易對。

**參數:**
- `market_type` (str): `'spot'` 或 `'futures'`

**返回:**
- `List[str]`: 標準格式交易對列表

**示例:**
```python
spot_symbols = screener.get_binance_symbols('spot')
futures_symbols = screener.get_binance_symbols('futures')
```

##### `get_market_data(symbol: str, interval: str = '4h', days: int = 30, market_type: str = 'spot') -> pd.DataFrame`

獲取市場K線數據。

**參數:**
- `symbol` (str): 標準格式交易對 (`XXX/USDT`)
- `interval` (str): K線週期 (`'1m'`, `'5m'`, `'1h'`, `'4h'`, `'1d'` 等)
- `days` (int): 歷史天數
- `market_type` (str): `'spot'` 或 `'futures'`

**返回:**
- `pd.DataFrame`: OHLCV 數據

**示例:**
```python
df = screener.get_market_data('BTC/USDT', interval='4h', days=30, market_type='futures')
print(df.head())
```

##### `screen_markets() -> Dict[str, List[Dict]]`

執行市場篩選。

**返回:**
```python
{
    'spot': [篩選結果],
    'futures': [篩選結果],
    'combined': [綜合排名]
}
```

**篩選結果格式:**
```python
{
    'symbol': 'BTC/USDT',
    'market_type': 'futures',
    'total_score': 0.85,
    'atr_percent': 4.5,
    'trend_strength': 0.7,
    'volume_24h': 15000000,
    'price': 50000.0
}
```

**示例:**
```python
results = screener.screen_markets()

print(f"現貨市場: {len(results['spot'])} 個")
print(f"期貨市場: {len(results['futures'])} 個")

for i, item in enumerate(results['combined'][:5], 1):
    print(f"{i}. {item['symbol']} ({item['market_type']}) - Score: {item['total_score']:.3f}")
```

---

### AIEnhancedTurtleStrategy

AI增強的海龜交易策略。

#### 初始化

```python
from src.core.ai_turtle_strategy import AIEnhancedTurtleStrategy

config = {
    'trading': {
        'spot_enabled': True,
        'futures_enabled': True,
        'risk_per_trade': 0.01,
        'max_position_per_symbol': 30.0,
        'turtle': {
            'entry_period': 20,
            'exit_period': 10,
            'stop_loss_multiplier': 2.0,
            'take_profit_multiplier': 4.0,
            'max_pyramid_units': 3
        }
    }
}

strategy = AIEnhancedTurtleStrategy(
    config=config,
    market_classifier=None,
    leverage_calculator=None
)
```

#### 方法

##### `generate_signals(symbol: str, df: pd.DataFrame, account_balance: float, market_type: str = 'futures') -> List[Dict]`

生成交易訊號。

**參數:**
- `symbol` (str): 交易對
- `df` (pd.DataFrame): 市場數據
- `account_balance` (float): 帳戶餘額
- `market_type` (str): 市場類型

**返回:**
- `List[Dict]`: 訊號列表

**訊號格式:**
```python
{
    'symbol': 'BTC/USDT',
    'action': 'LONG',  # 'LONG', 'SHORT', 'EXIT_LONG', 'EXIT_SHORT', 'ADD_LONG', 'ADD_SHORT'
    'market_type': 'futures',
    'quantity': 0.01,
    'entry_price': 50000.0,
    'stop_loss': 49000.0,
    'take_profit': 52000.0,
    'leverage': 3.0,
    'n_value': 500.0,
    'confidence': 0.75,
    'timestamp': datetime.now(),
    'reason': 'Bullish breakout confirmed by AI'
}
```

**示例:**
```python
signals = strategy.generate_signals(
    symbol='BTC/USDT',
    df=market_data,
    account_balance=100.0,
    market_type='futures'
)

for signal in signals:
    print(f"{signal['action']} {signal['symbol']} @ ${signal['entry_price']}")
```

##### `calculate_n_value(df: pd.DataFrame, period: int = 20) -> float`

計算 N 值（ATR）。

**參數:**
- `df` (pd.DataFrame): 市場數據
- `period` (int): 週期

**返回:**
- `float`: N 值

**示例:**
```python
n = strategy.calculate_n_value(df, period=20)
print(f"N值: ${n:.2f}")
```

---

## 期貨交易

### BinanceFuturesAPI

Binance 永續合約 API 包裝器。

#### 初始化

```python
from src.futures.binance_futures_api import BinanceFuturesAPI

api = BinanceFuturesAPI(
    api_key='your_key',
    api_secret='your_secret',
    testnet=True
)
```

#### 市場數據

##### `get_klines(symbol: str, interval: str, limit: int = 500) -> List`

獲取K線數據。

**示例:**
```python
klines = api.get_klines('BTCUSDT', '4h', limit=100)
```

##### `get_ticker_price(symbol: str = None) -> Dict`

獲取最新價格。

**示例:**
```python
price = api.get_ticker_price('BTCUSDT')
print(f"BTC價格: ${float(price['price']):,.2f}")
```

##### `get_24h_ticker(symbol: str = None) -> Dict`

獲取24小時行情。

**示例:**
```python
ticker = api.get_24h_ticker('BTCUSDT')
print(f"24h成交量: ${float(ticker['quoteVolume']):,.0f}")
```

#### 帳戶管理

##### `get_account_info() -> Dict`

獲取帳戶信息。

**示例:**
```python
account = api.get_account_info()
print(f"總資產: ${float(account['totalWalletBalance']):,.2f}")
```

##### `get_balance() -> List[Dict]`

獲取餘額。

**示例:**
```python
balances = api.get_balance()
for balance in balances:
    if float(balance['availableBalance']) > 0:
        print(f"{balance['asset']}: {balance['availableBalance']}")
```

##### `get_position_risk(symbol: str = None) -> List[Dict]`

獲取倉位信息。

**示例:**
```python
positions = api.get_position_risk()
for pos in positions:
    if float(pos['positionAmt']) != 0:
        print(f"{pos['symbol']}: {pos['positionAmt']} @ ${pos['entryPrice']}")
```

#### 槓桿與保證金

##### `change_leverage(symbol: str, leverage: int) -> Dict`

調整槓桿倍數。

**示例:**
```python
result = api.change_leverage('BTCUSDT', 5)
print(f"槓桿已設置為: {result['leverage']}x")
```

##### `change_margin_type(symbol: str, margin_type: str) -> Dict`

切換保證金模式。

**參數:**
- `margin_type`: `'ISOLATED'` (逐倉) 或 `'CROSSED'` (全倉)

**示例:**
```python
api.change_margin_type('BTCUSDT', 'ISOLATED')
```

#### 訂單管理

##### `create_market_order(symbol: str, side: str, quantity: float, reduce_only: bool = False) -> Dict`

市價單。

**示例:**
```python
order = api.create_market_order(
    symbol='BTCUSDT',
    side='BUY',
    quantity=0.01
)
print(f"訂單ID: {order['orderId']}")
```

##### `create_limit_order(symbol: str, side: str, quantity: float, price: float) -> Dict`

限價單。

**示例:**
```python
order = api.create_limit_order(
    symbol='BTCUSDT',
    side='BUY',
    quantity=0.01,
    price=49000.0
)
```

##### `create_stop_loss(symbol: str, side: str, quantity: float, stop_price: float) -> Dict`

止損單。

**示例:**
```python
stop = api.create_stop_loss(
    symbol='BTCUSDT',
    side='SELL',
    quantity=0.01,
    stop_price=48000.0
)
```

##### `cancel_order(symbol: str, order_id: int) -> Dict`

取消訂單。

**示例:**
```python
api.cancel_order('BTCUSDT', order_id=12345)
```

##### `close_position(symbol: str) -> Dict`

一鍵平倉。

**示例:**
```python
result = api.close_position('BTCUSDT')
print(f"倉位已平倉: {result}")
```

---

### FuturesRiskManager

合約交易風險管理器。

#### 初始化

```python
from src.futures.futures_risk_manager import FuturesRiskManager

config = {
    'trading': {
        'leverage': {'futures_max': 10.0, 'futures_default': 3.0},
        'max_position_per_symbol': 30.0,
        'max_futures_positions': 3,
        'risk_per_trade': 0.01,
        'max_daily_loss': 0.05
    }
}

manager = FuturesRiskManager(config)
```

#### 方法

##### `calculate_position_size(...) -> Dict`

計算合約倉位大小。

**參數:**
- `symbol` (str): 交易對 (`XXX/USDT`)
- `entry_price` (float): 入場價格
- `stop_loss_price` (float): 止損價格
- `account_balance` (float): 帳戶餘額
- `leverage` (float): 槓桿倍數
- `direction` (str): `'long'` 或 `'short'`

**返回:**
```python
{
    'symbol': 'BTC/USDT',
    'direction': 'long',
    'entry_price': 50000.0,
    'contracts': 0.01,
    'position_size_usdt': 150.0,
    'required_margin': 50.0,
    'leverage': 3.0,
    'stop_loss_price': 49000.0,
    'liquidation_price': 47500.0,
    'max_loss': 1.0,
    'max_profit': 2.0,
    'risk_reward_ratio': 2.0
}
```

**示例:**
```python
position = manager.calculate_position_size(
    symbol='BTC/USDT',
    entry_price=50000.0,
    stop_loss_price=49000.0,
    account_balance=100.0,
    leverage=3.0,
    direction='long'
)

print(f"合約數量: {position['contracts']}")
print(f"所需保證金: ${position['required_margin']:.2f}")
print(f"強平價格: ${position['liquidation_price']:.2f}")
```

##### `validate_futures_trade(symbol: str, position_info: Dict, account_balance: float) -> Dict`

驗證交易是否符合風險規則。

**返回:**
```python
{
    'approved': True,
    'reason': 'All risk checks passed',
    'warnings': ['⚠️ High leverage: 5.0x']
}
```

**示例:**
```python
validation = manager.validate_futures_trade(
    symbol='BTC/USDT',
    position_info=position,
    account_balance=100.0
)

if validation['approved']:
    print("✅ 交易批准")
else:
    print(f"❌ 交易拒絕: {validation['reason']}")
```

---

### LiquidationMonitor

強平監控系統。

#### 初始化

```python
from src.futures.liquidation_monitor import LiquidationMonitor

config = {
    'risk_management': {
        'futures_risk': {
            'min_liquidation_distance': 0.15
        }
    }
}

monitor = LiquidationMonitor(futures_api, config)

# 設置回調
monitor.on_warning = lambda report: print(f"⚠️ 警告: {report['symbol']}")
monitor.on_critical = lambda report: print(f"🚨 危險: {report['symbol']}")
monitor.on_liquidation_risk = lambda report: print(f"💀 強平風險: {report['symbol']}")
```

#### 方法

##### `start_monitoring(interval: int = 30)`

啟動實時監控。

**參數:**
- `interval` (int): 檢查間隔（秒）

**示例:**
```python
monitor.start_monitoring(interval=30)
```

##### `stop_monitoring()`

停止監控。

**示例:**
```python
monitor.stop_monitoring()
```

##### `get_portfolio_risk_summary() -> Dict`

獲取投資組合風險摘要。

**返回:**
```python
{
    'total_positions': 3,
    'at_risk_count': 1,
    'safe_count': 2,
    'average_liquidation_distance': 25.5,
    'min_liquidation_distance': 18.2,
    'total_unrealized_pnl': -5.2,
    'risk_level': 'WARNING',
    'positions': [...]
}
```

**示例:**
```python
summary = monitor.get_portfolio_risk_summary()
print(f"風險等級: {summary['risk_level']}")
print(f"最小強平距離: {summary['min_liquidation_distance']:.2f}%")
```

---

### DynamicLeverageCalculator

動態槓桿計算器。

#### 初始化

```python
from src.futures.leverage_calculator import DynamicLeverageCalculator

calculator = DynamicLeverageCalculator(config)
```

#### 方法

##### `calculate_optimal_leverage(...) -> Dict`

計算最優槓桿倍數。

**參數:**
- `symbol` (str): 交易對
- `market_data` (pd.DataFrame): 市場數據
- `account_balance` (float): 帳戶餘額
- `position_size_usd` (float): 倉位大小
- `stop_loss_distance_pct` (float): 止損距離百分比

**返回:**
```python
{
    'recommended_leverage': 5.0,
    'min_leverage': 3.5,
    'max_leverage': 6.5,
    'confidence': 0.75,
    'reasoning': '市場波動率medium(4.5%)，建議槓桿≤5.0x',
    'metrics': {...},
    'component_leverages': {...}
}
```

**示例:**
```python
result = calculator.calculate_optimal_leverage(
    symbol='BTC/USDT',
    market_data=df,
    account_balance=100.0,
    position_size_usd=30.0,
    stop_loss_distance_pct=5.0
)

print(f"推薦槓桿: {result['recommended_leverage']:.1f}x")
print(f"信心度: {result['confidence']:.2%}")
print(f"理由: {result['reasoning']}")
```

---

## 訂單執行

### OrderRouter

智能訂單路由系統。

#### 初始化

```python
from src.execution.order_router import OrderRouter

router = OrderRouter(spot_api, futures_api, config)
```

#### 方法

##### `create_order(...) -> Dict`

創建訂單（自動路由到現貨或期貨）。

**參數:**
- `symbol` (str): `XXX/USDT` 格式
- `side` (str): `'BUY'` 或 `'SELL'`
- `order_type` (str): `'MARKET'`, `'LIMIT'`, `'STOP_LOSS'`, `'TAKE_PROFIT'`
- `quantity` (float): 數量
- `price` (float, optional): 限價單價格
- `leverage` (float, optional): 槓桿倍數
- `market_type` (str, optional): 強制指定市場 (`'spot'` 或 `'futures'`)

**返回:**
```python
{
    'success': True,
    'market_type': 'futures',
    'order': {
        'symbol': 'BTC/USDT',
        'order_id': 12345,
        'status': 'FILLED',
        ...
    }
}
```

**示例:**
```python
# 自動選擇市場
result = router.create_order(
    symbol='BTC/USDT',
    side='BUY',
    order_type='MARKET',
    quantity=0.01,
    leverage=3.0
)

# 強制使用期貨
result = router.create_order(
    symbol='ETH/USDT',
    side='SELL',
    order_type='LIMIT',
    quantity=0.5,
    price=3000.0,
    leverage=5.0,
    market_type='futures'
)
```

##### `close_position(symbol: str, market_type: str = 'futures') -> Dict`

平倉。

**示例:**
```python
result = router.close_position('BTC/USDT', market_type='futures')
```

---

## 監控通知

### TradingDiscordBot

Discord Bot 系統。

#### 初始化

```python
from src.monitoring.discord_bot import TradingDiscordBot

bot = TradingDiscordBot(
    config=config,
    screener=screener,
    strategy=strategy,
    risk_manager=risk_manager,
    order_router=order_router
)
```

#### Discord 指令

在 Discord 伺服器中使用：

```
!screen              # 手動觸發市場篩選
!positions [type]    # 顯示當前倉位
!risk [symbol]       # 檢查風險狀態
!close <symbol>      # 平倉
!status              # 系統狀態
!help                # 顯示幫助
```

#### 程式化通知

##### `send_trade_alert(signal: Dict)`

發送交易警報。

**示例:**
```python
await bot.send_trade_alert({
    'symbol': 'BTC/USDT',
    'action': 'LONG',
    'entry_price': 50000.0,
    'quantity': 0.01,
    'leverage': 3.0
})
```

##### `send_screening_report(results: Dict)`

發送篩選報告。

**示例:**
```python
await bot.send_screening_report(screening_results)
```

##### `send_system_message(title: str, message: str, color=None)`

發送系統訊息。

**示例:**
```python
await bot.send_system_message(
    "🛑 系統維護",
    "系統將在10分鐘後重啟",
    color=discord.Color.orange()
)
```

---

## 完整工作流程示例

### 完整交易流程

```python
import asyncio
from datetime import datetime

# 1. 初始化組件
validator = SymbolValidator()
screener = UnifiedCryptoScreener(config)
strategy = AIEnhancedTurtleStrategy(config)
risk_manager = FuturesRiskManager(config)
calculator = DynamicLeverageCalculator(config)
futures_api = BinanceFuturesAPI(api_key, api_secret, testnet=True)
router = OrderRouter(None, futures_api, config)

# 2. 篩選市場
results = screener.screen_markets()
top_symbols = results['combined'][:3]

# 3. 對每個標的生成訊號
for symbol_info in top_symbols:
    symbol = symbol_info['symbol']
    market_type = symbol_info['market_type']
    
    # 獲取數據
    df = screener.get_market_data(symbol, market_type=market_type)
    
    # 生成訊號
    signals = strategy.generate_signals(
        symbol=symbol,
        df=df,
        account_balance=100.0,
        market_type=market_type
    )
    
    # 處理訊號
    for signal in signals:
        # 風險檢查
        if 'quantity' in signal:
            position_info = risk_manager.calculate_position_size(
                symbol=signal['symbol'],
                entry_price=signal['entry_price'],
                stop_loss_price=signal['stop_loss'],
                account_balance=100.0,
                leverage=signal['leverage'],
                direction='long' if 'LONG' in signal['action'] else 'short'
            )
            
            validation = risk_manager.validate_futures_trade(
                symbol=signal['symbol'],
                position_info=position_info,
                account_balance=100.0
            )
            
            if validation['approved']:
                # 執行訂單
                result = router.create_order(
                    symbol=signal['symbol'],
                    side='BUY' if 'LONG' in signal['action'] else 'SELL',
                    order_type='MARKET',
                    quantity=signal['quantity'],
                    leverage=signal['leverage'],
                    market_type=market_type
                )
                
                print(f"✅ Order executed: {result}")
            else:
                print(f"❌ Trade rejected: {validation['reason']}")
```

---

## 錯誤處理

所有 API 方法都會拋出異常，需要適當的錯誤處理：

```python
try:
    order = api.create_market_order('BTCUSDT', 'BUY', 0.01)
except requests.exceptions.RequestException as e:
    print(f"❌ API請求失敗: {e}")
except ValueError as e:
    print(f"❌ 參數錯誤: {e}")
except Exception as e:
    print(f"❌ 未知錯誤: {e}")
```

---

## 類型提示

所有模塊都包含完整的類型提示：

```python
from typing import Dict, List, Optional

def create_order(
    symbol: str,
    side: str,
    quantity: float,
    price: Optional[float] = None
) -> Dict:
    ...
```

---

## 更多資源

- [Binance API文檔](https://binance-docs.github.io/apidocs/futures/en/)
- [Discord.py文檔](https://discordpy.readthedocs.io/)
- [項目GitHub](https://github.com/yourusername/talos-crypto-v2)
