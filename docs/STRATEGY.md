# 策略說明：AIEnhancedTurtleStrategy（AI 增強海龜策略）

本文件說明本專案目前實作的 `AIEnhancedTurtleStrategy`（檔案：`src/core/ai_turtle_strategy.py`）實際如何運行、使用哪些參數、會產生哪些交易訊號，以及在 `main.py` 中的執行流程與目前版本的重要限制。

---

## 1. 策略定位與系統流程

此策略屬於「突破型」策略（Turtle Trading 風格），核心概念：

- 以固定週期（`entry_period`）的最高/最低價作為突破門檻。
- 以 ATR（此程式稱 N 值）估算波動，設定止損/止盈（以 N 的倍數）。
- 具備做多/做空、平倉、以及金字塔加倉訊號設計。

在本專案中的呼叫流程（簡化）：

1. `UnifiedCryptoScreener` 篩選市場，挑出前 `top_n` 交易對。
2. `main.py` 對排名前 5 的交易對拉 K 線（`get_market_data`）。
3. 對每個交易對呼叫 `AIEnhancedTurtleStrategy.generate_signals(...)` 取得 `signals`。
4. `main.py` 對每個 `signal` 呼叫 `_handle_signal(signal)`。
   - `paper`：只會「模擬下單」，不會送單到 Binance。
   - `real`：才會進入 `order_router.create_order(...)` 送出真實訂單。

---

## 2. 輸入資料需求（df 格式與資料量）

`generate_signals(...)` 需要的 `df`（pandas DataFrame）至少包含以下欄位：

- `open`
- `high`
- `low`
- `close`
- `volume`

資料量門檻：

- 若 `len(df) < max(entry_period, 50)`，策略會直接回傳空的 `signals`。

---

## 3. 主要參數來源（config.yaml）

策略會從 `config/config.yaml` 讀取以下參數：

- `trading.turtle.entry_period`：突破週期（預設 20）
- `trading.turtle.exit_period`：出場週期（預設 10）
- `trading.turtle.stop_loss_multiplier`：止損倍數（預設 2.0）
- `trading.turtle.take_profit_multiplier`：止盈倍數（預設 4.0）
- `trading.turtle.max_pyramid_units`：最大加倉次數（預設 3）
- `trading.risk_per_trade`：每筆交易風險比例（預設 0.01）
- `trading.max_position_per_symbol`：單幣種最大倉位價值（預設 30 美元）
- `trading.spot_enabled` / `trading.futures_enabled`：是否啟用現貨/合約

---

## 4. N 值（ATR）計算方式

方法：`calculate_n_value(df, period=20)`

1. 計算 True Range：
   - `tr0 = high - low`
   - `tr1 = abs(high - close.shift(1))`
   - `tr2 = abs(low - close.shift(1))`
   - `tr = max(tr0, tr1, tr2)`
2. N 值：`n_value = rolling(period).mean().iloc[-1]`
3. 若 N 值不合理（<=0 或 NaN），以保守值替代：`0.02 * current_price`

---

## 5. 突破/出場門檻計算

在 `generate_signals(...)` 內：

- 進場突破門檻：
  - `high_entry = df['high'].rolling(entry_period).max().iloc[-1]`
  - `low_entry  = df['low'].rolling(entry_period).min().iloc[-1]`
- 出場門檻：
  - `high_exit = df['high'].rolling(exit_period).max().iloc[-1]`
  - `low_exit  = df['low'].rolling(exit_period).min().iloc[-1]`

重要提醒（目前版本的實作特性）：

- `rolling(...).max().iloc[-1]` 會包含「當前這根 K 線」的 `high/low`。
- 由於 `current_price` 使用 `close.iloc[-1]`，通常 `close <= high`，因此條件 `current_price > high_entry` **幾乎不會成立**（因為 `high_entry` 往往 >= 當根 high >= close）。
- 同理，`current_price < low_entry` 也會很難成立。

這會導致「策略幾乎不產生進場訊號」是合理現象。

如果你希望「符合典型海龜突破」的寫法，通常會改成以「前一根」或「不含當根」的最高/最低作比較（例如 `rolling(...).max().shift(1)`），但這屬於策略邏輯修改，文件先以現況行為為準。

---

## 6. 訊號生成規則

### 6.1 做多（LONG）
觸發條件：

- `current_price > high_entry`
- 且目前沒有 LONG 倉位（`not has_long_position`）
- 且通過 AI 確認（`_ai_confirm_long(...)`）

產生訊號：`_create_long_signal(...)`

### 6.2 做空（SHORT）
觸發條件：

- `current_price < low_entry`
- 且目前沒有 SHORT 倉位（`not has_short_position`）
- 且 `market_type == 'futures'` 且 `futures_enabled == true`
- 且通過 AI 確認（`_ai_confirm_short(...)`）

產生訊號：`_create_short_signal(...)`

### 6.3 平倉（EXIT_LONG / EXIT_SHORT）
觸發條件：

- 平多：`has_long_position and current_price < low_exit`
- 平空：`has_short_position and current_price > high_exit`

訊號格式由 `_create_exit_signal(...)` 建立。

### 6.4 金字塔加倉（ADD_LONG / ADD_SHORT）
觸發條件：

- 必須先有倉位（LONG 或 SHORT）。
- 每當浮盈達到 `0.5N * current_units`，產生一次加倉訊號。
- 加倉數量為原倉位的 50%。
- 上限由 `max_pyramid_units` 控制。

---

## 7. AI 增強邏輯（目前版本的實際行為）

策略支援 `market_classifier` 來分類市場狀態；但在 `main.py` 初始化時目前傳入：

- `market_classifier=None`

因此：

- `market_state` 會是 `None`
- `ai_confidence` 會使用預設值 `0.7`
- `_ai_confirm_long/_ai_confirm_short` 在 `market_state is None` 時只看 `confidence > 0.6`

也就是說：

- 只要突破條件成立，AI 確認基本上會放行。

---

## 8. 倉位大小與槓桿

### 8.1 槓桿（leverage）

- 預設為 `1.0`。
- 若 `market_type == 'futures'` 且 `leverage_calculator` 有提供，會呼叫：
  - `calculate_optimal_leverage(...)`

在 `main.py` 目前會把 `DynamicLeverageCalculator` 注入到策略，因此合約訊號有機會使用動態槓桿。

### 8.2 倉位大小（quantity）

方法：`_calculate_position_size(entry_price, n_value, account_balance, leverage)`

- 每筆風險金額：`risk_amount = account_balance * risk_per_trade`
- 波動美元距離：`dollar_volatility = n_value * stop_loss_multiplier`
- 基礎倉位（以幣為單位）：
  - `base_size = (risk_amount / dollar_volatility) / entry_price`
- 乘上槓桿：`position_size = base_size * leverage`
- 上限：`max_position_per_symbol`（以美元計）
- 下限：最小倉位價值 5 美元

---

## 9. 訊號格式（signal dict）

進場訊號（LONG/SHORT）會包含（以程式回傳為準）：

- `symbol`
- `action`：`LONG` / `SHORT`
- `market_type`
- `quantity`
- `entry_price`
- `stop_loss`
- `take_profit`
- `leverage`
- `n_value`
- `confidence`
- `stop_loss_distance_pct`
- `expected_risk`
- `risk_reward_ratio`
- `timestamp`
- `reason`

平倉訊號（EXIT_LONG / EXIT_SHORT）：

- `symbol`
- `action`：`EXIT_LONG` / `EXIT_SHORT`
- `exit_price`
- `reason`
- `timestamp`

加倉訊號（ADD_LONG / ADD_SHORT）：

- `symbol`
- `action`
- `market_type`
- `quantity`
- `entry_price`
- `reason`
- `unit`
- `timestamp`

---

## 10. 目前版本的關鍵限制（會影響策略實際能否運作）

### 10.1 突破條件極難成立

如第 5 節所述，突破門檻計算包含當根 K 線，導致：

- `close > rolling_high(including_current)` 幾乎不可能

因此常見現象是：

- 篩選有結果
- 但策略 `signals` 多半為 0
- 所以看不到任何「模擬下單」或「下單」訊息

### 10.2 策略內的持倉狀態沒有被系統更新

策略內有：

- `active_positions`（用來判斷是否已有倉位、是否能平倉、是否能加倉）
- `pyramid_units`

但目前專案內沒有找到任何地方呼叫：

- `strategy.add_position(...)`
- `strategy.remove_position(...)`
- `strategy.update_pyramid_unit(...)`

所以在目前版本：

- `has_long_position/has_short_position` 幾乎永遠是 False
- EXIT 訊號、加倉訊號（金字塔）基本不會觸發

若你希望策略完整運作，通常需要在「下單成功（或 paper 模擬下單）」後把倉位寫回策略狀態，並在平倉時移除。

---

## 11. 下一步（可選）

如果你希望我把策略改成「可實際產生訊號並能追蹤持倉」的版本，我建議分兩步：

1. 修正突破門檻計算（不含當根 K 線）
2. 在 `main.py` / `order_router` 成功下單後更新 `strategy.active_positions`，讓 EXIT/加倉能工作

你希望我先做哪一步？
