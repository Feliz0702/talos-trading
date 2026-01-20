#!/usr/bin/env python3
"""
Talos Crypto Trading System v2.0
AI增強加密貨幣交易系統 - 支援現貨+合約
"""

import os
import sys
import argparse
import logging
import yaml
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
from dotenv import load_dotenv
import discord

# 添加項目根目錄到路徑
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# 導入核心模塊
from src.core.symbol_validator import SymbolValidator
from src.core.unified_screener import UnifiedCryptoScreener
from src.core.ai_turtle_strategy import AIEnhancedTurtleStrategy

from src.futures.binance_futures_api import BinanceFuturesAPI
from src.futures.futures_risk_manager import FuturesRiskManager
from src.futures.leverage_calculator import DynamicLeverageCalculator
from src.futures.liquidation_monitor import LiquidationMonitor

from src.execution.order_router import OrderRouter
from src.monitoring.discord_bot import TradingDiscordBot

# 配置日誌
def setup_logging(log_level: str = 'INFO') -> logging.Logger:
    """設置日誌系統"""
    log_dir = PROJECT_ROOT / 'logs'
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / f'trading_{datetime.now().strftime("%Y%m%d")}.log'
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logger = logging.getLogger('main')
    logger.info("=" * 80)
    logger.info("塔羅斯加密貨幣交易系統 v2.0")
    logger.info("=" * 80)
    
    return logger


def load_config(config_path: str = 'config/config.yaml') -> Dict:
    """載入配置文件"""
    config_file = PROJECT_ROOT / config_path
    
    if not config_file.exists():
        raise FileNotFoundError(f"找不到配置文件: {config_file}")
    
    with open(config_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    return config


class TradingSystem:
    """主交易系統"""
    
    def __init__(self, config: Dict, mode: str = 'paper'):
        self.config = config
        self.mode = mode
        self.logger = logging.getLogger('trading_system')
        
        # 運行狀態
        self.running = False
        self.components_initialized = False
        
        # 核心組件
        self.symbol_validator = None
        self.futures_api = None
        self.screener = None
        self.strategy = None
        self.risk_manager = None
        self.leverage_calculator = None
        self.liquidation_monitor = None
        self.order_router = None
        self.discord_bot = None
        
        self.logger.info(f"[INIT] 交易系統已初始化，模式: {mode.upper()}")
    
    def initialize_components(self):
        """初始化所有組件"""
        try:
            self.logger.info("[INIT] 正在初始化元件...")
            
            # 1. 符號驗證器
            self.logger.info("  1/9 初始化交易對驗證器 (SymbolValidator)...")
            self.symbol_validator = SymbolValidator()
            
            # 2. Binance 期貨 API
            self.logger.info("  2/9 初始化 Binance 合約 API...")
            api_key = os.getenv('BINANCE_FUTURES_API_KEY', '')
            api_secret = os.getenv('BINANCE_FUTURES_API_SECRET', '')
            testnet = False
            
            if not api_key or not api_secret:
                self.logger.warning("[WARN] 未找到 Binance API 金鑰，將以無下單模式運行")
                testnet = False
            
            self.futures_api = BinanceFuturesAPI(
                api_key=api_key,
                api_secret=api_secret,
                testnet=testnet
            )
            
            # 測試連接
            try:
                exchange_info = self.futures_api.get_exchange_info()
                self.logger.info(f"  [OK] 已連線 Binance 合約 ({len(exchange_info['symbols'])} 交易對)")
            except Exception as e:
                self.logger.error(f"  [ERROR] Binance 連線失敗: {e}")
                raise
            
            # 3. 統一篩選器
            self.logger.info("  3/9 初始化統一市場篩選器 (UnifiedCryptoScreener)...")
            self.screener = UnifiedCryptoScreener(self.config)
            self.screener.symbol_validator = self.symbol_validator
            
            # 4. 槓桿計算器
            self.logger.info("  4/9 初始化動態槓桿計算器 (DynamicLeverageCalculator)...")
            self.leverage_calculator = DynamicLeverageCalculator(self.config)
            
            # 5. AI增強策略
            self.logger.info("  5/9 初始化 AI 增強海龜策略 (AIEnhancedTurtleStrategy)...")
            self.strategy = AIEnhancedTurtleStrategy(
                config=self.config,
                market_classifier=None,  # TODO: 載入AI模型
                leverage_calculator=self.leverage_calculator
            )
            
            # 6. 合約風險管理器
            self.logger.info("  6/9 初始化合約風險管理器 (FuturesRiskManager)...")
            self.risk_manager = FuturesRiskManager(self.config)
            
            # 7. 強平監控器
            self.logger.info("  7/9 初始化強平監控器 (LiquidationMonitor)...")
            self.liquidation_monitor = LiquidationMonitor(
                futures_api=self.futures_api,
                config=self.config
            )
            
            # 設置警報回調
            self.liquidation_monitor.on_critical = self._on_critical_risk
            self.liquidation_monitor.on_liquidation_risk = self._on_liquidation_risk
            
            # 8. 訂單路由器
            self.logger.info("  8/9 初始化下單路由器 (OrderRouter)...")
            self.order_router = OrderRouter(
                spot_api=None,  # TODO: 實現現貨API
                futures_api=self.futures_api,
                config=self.config
            )
            
            # 9. Discord Bot
            self.logger.info("  9/9 初始化 Discord 機器人...")
            discord_token = os.getenv('DISCORD_BOT_TOKEN')
            
            if discord_token:
                self.discord_bot = TradingDiscordBot(
                    config=self.config,
                    screener=self.screener,
                    strategy=self.strategy,
                    risk_manager=self.risk_manager,
                    order_router=self.order_router
                )
            else:
                self.logger.warning("[WARN] 未設定 Discord Bot Token，通知功能已停用")
            
            self.components_initialized = True
            self.logger.info("[OK] 所有元件初始化完成")
            
        except Exception as e:
            self.logger.error(f"[ERROR] 元件初始化失敗: {e}")
            raise
    
    def _on_critical_risk(self, risk_report: Dict):
        """處理關鍵風險警報"""
        self.logger.error(
            f"[CRITICAL] 風險: {risk_report['symbol']} - "
            f"距離強平: {risk_report['liquidation_distance_pct']:.2f}%"
        )
        
        # 可以在這裡添加自動減倉邏輯
        suggestion = self.liquidation_monitor.suggest_action(risk_report)
        self.logger.warning(f"   建議: {suggestion['message']}")
    
    def _on_liquidation_risk(self, risk_report: Dict):
        """處理強平風險警報"""
        self.logger.critical(
            f"[LIQUIDATION] 風險: {risk_report['symbol']} - "
            f"距離強平: {risk_report['liquidation_distance_pct']:.2f}%"
        )
        
        # 自動平倉（可選）
        if self.config.get('auto_close_on_liquidation_risk', False):
            self.logger.info(f"[STOP] 觸發風險自動平倉: {risk_report['symbol']}")
            try:
                result = self.order_router.close_position(
                    symbol=risk_report['symbol'],
                    market_type='futures'
                )
                self.logger.info(f"   平倉結果: {result}")
            except Exception as e:
                self.logger.error(f"   自動平倉失敗: {e}")
    
    async def run_screening_cycle(self):
        """運行篩選週期"""
        try:
            self.logger.info("[SCREEN] 開始市場篩選循環...")
            
            # 執行篩選
            screening_results = self.screener.screen_markets()
            
            # 發送Discord通知
            if self.discord_bot:
                await self.discord_bot.send_screening_report(screening_results)
            
            # 處理篩選結果，生成交易訊號
            for symbol_info in screening_results['combined'][:5]:
                symbol = symbol_info['symbol']
                market_type = symbol_info['market_type']
                
                # 獲取市場數據
                df = self.screener.get_market_data(symbol, market_type=market_type)
                
                if df is None:
                    self.logger.info(f"[SIGNAL] {symbol} 無法取得市場資料，略過")
                    continue

                if len(df) < 50:
                    self.logger.info(f"[SIGNAL] {symbol} 市場資料不足 (len={len(df)})，略過")
                    continue

                if df is not None and len(df) >= 50:
                    # 獲取帳戶餘額
                    try:
                        balance_info = self.futures_api.get_balance()
                        usdt_balance = next(
                            (float(b['availableBalance']) for b in balance_info if b['asset'] == 'USDT'),
                            100.0
                        )
                    except:
                        usdt_balance = 100.0
                    
                    # 生成訊號
                    signals = self.strategy.generate_signals(
                        symbol=symbol,
                        df=df,
                        account_balance=usdt_balance,
                        market_type=market_type
                    )

                    signals = signals or []
                    self.logger.info(f"[SIGNAL] {symbol} 產生訊號數量: {len(signals)}")
                    
                    # 處理訊號
                    for signal in signals:
                        await self._handle_signal(signal)
            
            self.logger.info("[OK] 市場篩選循環完成")
            
        except Exception as e:
            self.logger.error(f"[ERROR] 市場篩選循環發生錯誤: {e}")
    
    async def _handle_signal(self, signal: Dict):
        """處理交易訊號"""
        try:
            self.logger.info(f"[SIGNAL] 處理訊號: {signal['action']} {signal['symbol']}")
            
            # 發送Discord通知
            if self.discord_bot:
                await self.discord_bot.send_trade_alert(signal)
            
            action = signal.get('action')
            symbol = signal.get('symbol')

            if not action or not symbol:
                self.logger.warning("[WARN] 訊號內容不完整，略過")
                return

            # ===== 平倉訊號（不做風控 sizing，直接平倉/模擬平倉） =====
            if action.startswith('EXIT_'):
                existing_pos = getattr(self.strategy, 'active_positions', {}).get(symbol)
                market_type = (existing_pos or {}).get('market_type', 'futures')

                if self.mode == 'real':
                    if market_type == 'spot' and getattr(self.order_router, 'spot_api', None) is None:
                        self.logger.warning("[WARN] 現貨平倉尚未實作，無法在實盤模式自動平倉")
                        return
                    close_result = self.order_router.close_position(symbol=symbol, market_type=market_type)
                    self.logger.info(f"   平倉結果: {close_result}")
                    if close_result.get('success'):
                        self.strategy.remove_position(symbol)
                else:
                    self.logger.info("   [PAPER] 模擬平倉（不送出真實訂單）")
                    self.strategy.remove_position(symbol)

                return

            # ===== 進場/加倉訊號 =====
            is_add = action.startswith('ADD_')

            # 基本欄位檢查
            if 'quantity' not in signal or 'entry_price' not in signal:
                self.logger.warning("[WARN] 訊號缺少 quantity/entry_price，略過")
                return

            # 市場類型
            market_type = signal.get('market_type')
            if not market_type:
                existing_pos = getattr(self.strategy, 'active_positions', {}).get(symbol)
                market_type = (existing_pos or {}).get('market_type', 'futures')

            # 現貨 API 尚未實作時，避免走到 spot 下單流程
            if market_type == 'spot' and getattr(self.order_router, 'spot_api', None) is None:
                self.logger.warning("[WARN] 現貨 API 尚未實作，將改用合約市場執行")
                market_type = 'futures'

            # 做多/做空方向
            is_long = (action in ('LONG', 'ADD_LONG'))
            is_short = (action in ('SHORT', 'ADD_SHORT'))
            if not is_long and not is_short:
                self.logger.warning(f"[WARN] 不支援的訊號 action: {action}")
                return

            # 加倉必須已存在倉位
            if is_add:
                existing_pos = getattr(self.strategy, 'active_positions', {}).get(symbol)
                if not existing_pos:
                    self.logger.warning(f"[WARN] {symbol} 尚未有倉位，無法加倉，略過")
                    return

            # 風控檢查（僅針對需要下單的訊號）
            if 'stop_loss' not in signal:
                self.logger.warning("[WARN] 訊號缺少 stop_loss，略過")
                return

            position_info = self.risk_manager.calculate_position_size(
                symbol=symbol,
                entry_price=signal['entry_price'],
                stop_loss_price=signal['stop_loss'],
                account_balance=100.0,  # TODO: 從API獲取
                leverage=signal.get('leverage', 1.0),
                direction='long' if is_long else 'short'
            )

            validation = self.risk_manager.validate_futures_trade(
                symbol=symbol,
                position_info=position_info,
                account_balance=100.0
            )

            if not validation.get('approved'):
                self.logger.warning(f"   交易被拒絕: {validation.get('reason')}")
                return

            # 下單/模擬下單
            if self.mode == 'real':
                order_result = self.order_router.create_order(
                    symbol=symbol,
                    side='BUY' if is_long else 'SELL',
                    order_type='MARKET',
                    quantity=signal['quantity'],
                    leverage=signal.get('leverage', 1.0),
                    market_type=market_type
                )

                self.logger.info(f"   下單結果: {order_result}")

                if not order_result.get('success'):
                    return
            else:
                self.logger.info("   [PAPER] 模擬下單（不送出真實訂單）")

            # 更新策略持倉狀態
            if is_add:
                pos = getattr(self.strategy, 'active_positions', {}).get(symbol, {})
                try:
                    pos['quantity'] = float(pos.get('quantity', 0.0)) + float(signal.get('quantity', 0.0))
                except Exception:
                    pos['quantity'] = signal.get('quantity')

                # 保留原本 entry_price 以利金字塔判斷，僅更新其他必要欄位
                pos['stop_loss'] = pos.get('stop_loss', signal.get('stop_loss'))
                pos['take_profit'] = pos.get('take_profit', signal.get('take_profit'))
                pos['leverage'] = pos.get('leverage', signal.get('leverage', 1.0))
                pos['n_value'] = pos.get('n_value', signal.get('n_value'))
                pos['market_type'] = pos.get('market_type', market_type)

                getattr(self.strategy, 'active_positions', {})[symbol] = pos
                self.strategy.update_pyramid_unit(symbol)
                self.logger.info(f"[OK] 已更新加倉狀態: {symbol}, 總數量={pos.get('quantity')}")
            else:
                self.strategy.add_position(symbol, signal)

        except Exception as e:
            self.logger.error(f"[ERROR] 訊號處理發生錯誤: {e}")
    
    async def main_loop(self):
        """主循環"""
        self.logger.info("[RUN] 進入主循環...")
        self.running = True
        
        # 啟動強平監控
        if self.liquidation_monitor:
            self.liquidation_monitor.start_monitoring(interval=30)
        
        try:
            while self.running:
                # 運行篩選週期
                await self.run_screening_cycle()
                
                # 等待下一個週期（例如每6小時）
                await asyncio.sleep(6 * 60 * 60)
                
        except KeyboardInterrupt:
            self.logger.info("[WARN] 收到中斷訊號")
        except Exception as e:
            self.logger.error(f"[ERROR] 主循環發生錯誤: {e}")
        finally:
            await self.shutdown()
    
    async def shutdown(self):
        """關閉系統"""
        self.logger.info("[STOP] 系統關閉中...")
        self.running = False
        
        # 停止強平監控
        if self.liquidation_monitor:
            self.liquidation_monitor.stop_monitoring()
        
        # 發送關閉通知
        if self.discord_bot:
            await self.discord_bot.send_system_message(
                "[STOP] 系統關閉",
                "交易系統已停止運行",
                color=discord.Color.red()
            )
        
        self.logger.info("[OK] 系統已關閉")
    
    def run(self):
        """運行系統"""
        try:
            # 初始化組件
            self.initialize_components()
            
            # 啟動Discord Bot（如果有）
            if self.discord_bot:
                # 在單獨的線程中運行Discord Bot
                import threading
                
                def run_discord():
                    token = os.getenv('DISCORD_BOT_TOKEN')
                    self.discord_bot.run(token)
                
                discord_thread = threading.Thread(target=run_discord, daemon=True)
                discord_thread.start()
                
                # 等待Bot啟動
                import time
                time.sleep(3)
            
            # 運行主循環
            asyncio.run(self.main_loop())
            
        except Exception as e:
            self.logger.error(f"[ERROR] 系統錯誤: {e}")
            raise


def main():
    """主入口"""
    # 解析命令行參數
    parser = argparse.ArgumentParser(description='塔羅斯加密貨幣交易系統 v2.0')
    parser.add_argument(
        '--mode',
        type=str,
        choices=['paper', 'real'],
        default='paper',
        help='交易模式 (paper=模擬, real=實盤)'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config/config.yaml',
        help='配置檔路徑'
    )
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='日誌級別'
    )
    
    args = parser.parse_args()
    
    # 載入環境變數
    env_file = PROJECT_ROOT / '.env'
    if env_file.exists():
        load_dotenv(env_file)
    else:
        print("[WARN] 找不到 .env 檔案")
    
    # 設置日誌
    logger = setup_logging(args.log_level)
    
    # 載入配置
    try:
        config = load_config(args.config)
        logger.info(f"[OK] 已載入配置檔: {args.config}")
    except Exception as e:
        logger.error(f"[ERROR] 載入配置檔失敗: {e}")
        sys.exit(1)
    
    # 顯示警告（實盤模式）
    if args.mode == 'real':
        logger.warning("=" * 80)
        logger.warning("[WARN] 已啟用實盤交易模式")
        logger.warning("[WARN] 將使用真實資金，風險自負")
        logger.warning("=" * 80)
        
        response = input("確認要繼續嗎？(yes/no): ")
        if response.lower() != 'yes':
            logger.info("[INFO] 使用者取消實盤交易")
            sys.exit(0)
    
    # 創建並運行交易系統
    try:
        system = TradingSystem(config=config, mode=args.mode)
        system.run()
    except KeyboardInterrupt:
        logger.info("[WARN] 使用者中斷系統")
        sys.exit(0)
    except Exception as e:
        logger.error(f"[ERROR] 系統發生未預期錯誤並中止: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
