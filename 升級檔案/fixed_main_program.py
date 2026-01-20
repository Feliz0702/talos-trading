#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Talos Crypto Trading System v2.0
AI增強加密貨幣交易系統 - 修復版

修復問題:
1. 移除emoji，解決Windows CP950編碼問題
2. 簡化API配置，統一現貨+期貨金鑰
3. 改進錯誤處理和網路重試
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

# 添加專案根目錄到路徑
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# 設置日誌（移除emoji，使用純文字）
def setup_logging(log_level: str = 'INFO') -> logging.Logger:
    """設置日誌系統 - 無emoji版本"""
    log_dir = PROJECT_ROOT / 'logs'
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / f'trading_{datetime.now().strftime("%Y%m%d")}.log'
    
    # 使用 UTF-8 編碼，避免 Windows CP950 問題
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    console_handler = logging.StreamHandler(sys.stdout)
    
    # 格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 根日誌配置
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        handlers=[file_handler, console_handler]
    )
    
    logger = logging.getLogger('main')
    logger.info("=" * 80)
    logger.info("Talos Crypto Trading System v2.0 - FIXED VERSION")
    logger.info("=" * 80)
    
    return logger


def load_config(config_path: str = 'config/config.yaml') -> Dict:
    """載入配置文件"""
    config_file = PROJECT_ROOT / config_path
    
    if not config_file.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_file}")
    
    with open(config_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    return config


class TradingSystem:
    """主交易系統 - 修復版"""
    
    def __init__(self, config: Dict, mode: str = 'paper'):
        self.config = config
        self.mode = mode
        self.logger = logging.getLogger('trading_system')
        
        # 運行狀態
        self.running = False
        self.components_initialized = False
        
        # 核心組件
        self.futures_api = None
        self.screener = None
        self.strategy = None
        self.risk_manager = None
        self.liquidation_monitor = None
        
        self.logger.info(f"[INIT] Trading system initialized in {mode.upper()} mode")
    
    def initialize_components(self):
        """初始化所有組件"""
        try:
            self.logger.info("[INIT] Initializing components...")
            
            # 1. 檢查API金鑰
            api_key = os.getenv('BINANCE_API_KEY', '')
            api_secret = os.getenv('BINANCE_API_SECRET', '')
            is_testnet = os.getenv('BINANCE_TESTNET', 'true').lower() == 'true'
            
            if not api_key or not api_secret:
                self.logger.warning("[WARN] Binance API credentials not found")
                self.logger.warning("[WARN] Please set BINANCE_API_KEY and BINANCE_API_SECRET in .env")
                raise ValueError("Missing API credentials")
            
            # 2. 初始化 Binance Futures API
            self.logger.info("[INIT] Initializing Binance Futures API...")
            
            # 動態導入，避免循環依賴
            from src.futures.binance_futures_api import BinanceFuturesAPI
            
            self.futures_api = BinanceFuturesAPI(
                api_key=api_key,
                api_secret=api_secret,
                is_testnet=is_testnet
            )
            
            # 測試連接
            try:
                exchange_info = self.futures_api.get_exchange_info()
                self.logger.info(
                    f"[OK] Connected to Binance Futures "
                    f"({len(exchange_info['symbols'])} pairs)"
                )
            except Exception as e:
                self.logger.error(f"[ERROR] Binance connection failed: {e}")
                raise
            
            # 3. 初始化其他組件（簡化版）
            self.logger.info("[INIT] Initializing other components...")
            
            from src.core.unified_screener import UnifiedCryptoScreener
            from src.core.ai_turtle_strategy import AIEnhancedTurtleStrategy
            from src.futures.futures_risk_manager import FuturesRiskManager
            
            self.screener = UnifiedCryptoScreener(self.config)
            self.strategy = AIEnhancedTurtleStrategy(
                config=self.config,
                market_classifier=None,
                leverage_calculator=None
            )
            self.risk_manager = FuturesRiskManager(self.config)
            
            self.components_initialized = True
            self.logger.info("[OK] All components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"[ERROR] Component initialization failed: {e}")
            raise
    
    async def run_screening_cycle(self):
        """運行篩選週期"""
        try:
            self.logger.info("[SCREEN] Starting screening cycle...")
            
            # 執行篩選
            screening_results = self.screener.screen_markets()
            
            # 處理結果
            for symbol_info in screening_results['combined'][:3]:
                symbol = symbol_info['symbol']
                self.logger.info(
                    f"[SCREEN] Found: {symbol} "
                    f"(Score: {symbol_info['total_score']:.3f})"
                )
            
            self.logger.info("[OK] Screening cycle completed")
            
        except Exception as e:
            self.logger.error(f"[ERROR] Screening cycle error: {e}")
    
    async def main_loop(self):
        """主循環"""
        self.logger.info("[RUN] Starting main loop...")
        self.running = True
        
        try:
            while self.running:
                # 運行篩選週期
                await self.run_screening_cycle()
                
                # 等待下一個週期（例如每6小時）
                await asyncio.sleep(6 * 60 * 60)
                
        except KeyboardInterrupt:
            self.logger.info("[WARN] Received interrupt signal")
        except Exception as e:
            self.logger.error(f"[ERROR] Main loop error: {e}")
        finally:
            await self.shutdown()
    
    async def shutdown(self):
        """關閉系統"""
        self.logger.info("[STOP] Shutting down system...")
        self.running = False
        self.logger.info("[OK] System shutdown complete")
    
    def run(self):
        """運行系統"""
        try:
            # 初始化組件
            self.initialize_components()
            
            # 運行主循環
            asyncio.run(self.main_loop())
            
        except Exception as e:
            self.logger.error(f"[ERROR] System error: {e}")
            import traceback
            traceback.print_exc()
            raise


def main():
    """主入口"""
    # 解析命令行參數
    parser = argparse.ArgumentParser(description='Talos Crypto Trading System v2.0')
    parser.add_argument(
        '--mode',
        type=str,
        choices=['paper', 'real'],
        default='paper',
        help='Trading mode (paper/real)'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config/config.yaml',
        help='Path to configuration file'
    )
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Logging level'
    )
    
    args = parser.parse_args()
    
    # 載入環境變數
    env_file = PROJECT_ROOT / '.env'
    if env_file.exists():
        load_dotenv(env_file)
        print("[OK] Environment variables loaded from .env")
    else:
        print("[WARN] .env file not found")
        print("[WARN] Please create .env from .env.example")
    
    # 設置日誌
    logger = setup_logging(args.log_level)
    
    # 載入配置
    try:
        config = load_config(args.config)
        logger.info(f"[OK] Configuration loaded from {args.config}")
    except Exception as e:
        logger.error(f"[ERROR] Failed to load configuration: {e}")
        sys.exit(1)
    
    # 顯示警告（實盤模式）
    if args.mode == 'real':
        logger.warning("=" * 80)
        logger.warning("[WARN] REAL TRADING MODE ACTIVATED")
        logger.warning("[WARN] Real money will be at risk!")
        logger.warning("=" * 80)
        
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() != 'yes':
            logger.info("[INFO] Real trading cancelled by user")
            sys.exit(0)
    
    # 創建並運行交易系統
    try:
        system = TradingSystem(config=config, mode=args.mode)
        system.run()
    except KeyboardInterrupt:
        logger.info("[WARN] System interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"[ERROR] System crashed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
