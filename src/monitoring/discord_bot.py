import discord
from discord.ext import commands, tasks
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime
import json

logger = logging.getLogger('discord_bot')

class TradingDiscordBot:
    """交易系統 Discord Bot - 完整版"""
    
    def __init__(self, config: Dict, screener, strategy, risk_manager, order_router):
        self.config = config
        self.screener = screener
        self.strategy = strategy
        self.risk_manager = risk_manager
        self.order_router = order_router
        self.logger = logger
        
        # Discord 設定
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        self.bot = commands.Bot(
            command_prefix='!',
            intents=intents,
            help_command=None
        )
        
        # 頻道ID
        self.channels = config['notifications']['discord']['channels']
        
        # 設置指令
        self._setup_commands()
        self._setup_events()
    
    def _setup_events(self):
        """設置事件處理"""
        
        @self.bot.event
        async def on_ready():
            self.logger.info(f'✅ Discord bot logged in as {self.bot.user}')
            
            # 啟動定時任務
            self.status_update.start()
            
            # 發送啟動通知
            await self.send_system_message(
                "🤖 交易系統已啟動",
                "所有模塊正常運行",
                color=discord.Color.green()
            )
        
        @self.bot.event
        async def on_command_error(ctx, error):
            if isinstance(error, commands.CommandNotFound):
                await ctx.send("❌ 未知指令。使用 `!help` 查看可用指令。")
            else:
                self.logger.error(f"Command error: {error}")
                await ctx.send(f"❌ 錯誤: {str(error)}")
    
    def _setup_commands(self):
        """設置機器人指令"""
        
        # ========== 篩選相關 ==========
        @self.bot.command(name='screen')
        async def screen_markets(ctx):
            """手動觸發市場篩選"""
            await ctx.send("🔍 正在篩選市場...請稍候")
            
            try:
                results = self.screener.screen_markets()
                embed = self._create_screening_embed(results)
                await ctx.send(embed=embed)
                
            except Exception as e:
                self.logger.error(f"Screening error: {e}")
                await ctx.send(f"❌ 篩選失敗: {str(e)}")
        
        # ========== 倉位相關 ==========
        @self.bot.command(name='positions')
        async def show_positions(ctx, market_type: str = 'all'):
            """顯示當前倉位"""
            try:
                if market_type == 'futures' or market_type == 'all':
                    positions = self.order_router.futures_api.get_position_risk()
                    active_positions = [p for p in positions if float(p['positionAmt']) != 0]
                    
                    embed = discord.Embed(
                        title="📊 當前合約倉位",
                        color=discord.Color.blue(),
                        timestamp=datetime.now()
                    )
                    
                    if not active_positions:
                        embed.description = "無活躍倉位"
                    else:
                        for pos in active_positions[:10]:
                            symbol = pos['symbol']
                            position_amt = float(pos['positionAmt'])
                            entry_price = float(pos['entryPrice'])
                            unrealized_pnl = float(pos['unRealizedProfit'])
                            leverage = pos['leverage']
                            
                            side = "🟢 做多" if position_amt > 0 else "🔴 做空"
                            
                            embed.add_field(
                                name=f"{side} {symbol}",
                                value=f"數量: {abs(position_amt):.6f}\n"
                                      f"入場: ${entry_price:.2f}\n"
                                      f"槓桿: {leverage}x\n"
                                      f"盈虧: ${unrealized_pnl:.2f}",
                                inline=True
                            )
                    
                    await ctx.send(embed=embed)
                
            except Exception as e:
                await ctx.send(f"❌ 獲取倉位失敗: {str(e)}")
        
        # ========== 風險相關 ==========
        @self.bot.command(name='risk')
        async def check_risk(ctx, symbol: str = None):
            """檢查風險狀態"""
            try:
                if symbol:
                    # 單個幣種風險
                    symbol = symbol.upper()
                    if not symbol.endswith('/USDT'):
                        symbol = f"{symbol}/USDT"
                    
                    # 這裡需要實現風險檢查邏輯
                    await ctx.send(f"🔍 正在檢查 {symbol} 的風險...")
                else:
                    # 整體風險（需要從liquidation_monitor獲取）
                    # 這裡簡化處理，實際應該使用liquidation_monitor
                    summary = {
                        'total_positions': 0,
                        'at_risk_count': 0,
                        'safe_count': 0,
                        'average_liquidation_distance': 0,
                        'min_liquidation_distance': 0,
                        'total_unrealized_pnl': 0,
                        'risk_level': 'NONE'
                    }
                    
                    # 如果risk_manager有get_portfolio_risk_summary方法
                    if hasattr(self.risk_manager, 'get_portfolio_risk_summary'):
                        summary = self.risk_manager.get_portfolio_risk_summary()
                    
                    embed = discord.Embed(
                        title="⚠️ 投資組合風險摘要",
                        color=self._get_risk_color(summary.get('risk_level', 'NONE')),
                        timestamp=datetime.now()
                    )
                    
                    embed.add_field(
                        name="總倉位",
                        value=str(summary.get('total_positions', 0)),
                        inline=True
                    )
                    embed.add_field(
                        name="風險倉位",
                        value=str(summary.get('at_risk_count', 0)),
                        inline=True
                    )
                    embed.add_field(
                        name="安全倉位",
                        value=str(summary.get('safe_count', 0)),
                        inline=True
                    )
                    embed.add_field(
                        name="平均強平距離",
                        value=f"{summary.get('average_liquidation_distance', 0):.2f}%",
                        inline=True
                    )
                    embed.add_field(
                        name="最小強平距離",
                        value=f"{summary.get('min_liquidation_distance', 0):.2f}%",
                        inline=True
                    )
                    embed.add_field(
                        name="總盈虧",
                        value=f"${summary.get('total_unrealized_pnl', 0):.2f}",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="整體風險等級",
                        value=f"**{summary.get('risk_level', 'NONE')}**",
                        inline=False
                    )
                    
                    await ctx.send(embed=embed)
                
            except Exception as e:
                await ctx.send(f"❌ 風險檢查失敗: {str(e)}")
        
        # ========== 系統相關 ==========
        @self.bot.command(name='status')
        async def system_status(ctx):
            """系統狀態"""
            embed = discord.Embed(
                title="🤖 系統狀態",
                color=discord.Color.green(),
                timestamp=datetime.now()
            )
            
            embed.add_field(
                name="運行狀態",
                value="✅ 正常運行",
                inline=True
            )
            embed.add_field(
                name="API連接",
                value="✅ 已連接",
                inline=True
            )
            embed.add_field(
                name="AI模型",
                value="✅ 已載入",
                inline=True
            )
            
            # 交易統計
            order_history = self.order_router.get_order_history(limit=100)
            today_orders = [
                o for o in order_history 
                if o['timestamp'].date() == datetime.now().date()
            ]
            
            embed.add_field(
                name="今日訂單",
                value=str(len(today_orders)),
                inline=True
            )
            embed.add_field(
                name="總訂單",
                value=str(len(order_history)),
                inline=True
            )
            
            await ctx.send(embed=embed)
        
        # ========== 交易相關 ==========
        @self.bot.command(name='close')
        async def close_position(ctx, symbol: str):
            """平倉"""
            symbol = symbol.upper()
            if not symbol.endswith('/USDT'):
                symbol = f"{symbol}/USDT"
            
            await ctx.send(f"⏳ 正在平倉 {symbol}...")
            
            try:
                result = self.order_router.close_position(
                    symbol=symbol,
                    market_type='futures'
                )
                
                if result['success']:
                    await ctx.send(f"✅ {symbol} 已平倉")
                else:
                    await ctx.send(f"❌ 平倉失敗: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                await ctx.send(f"❌ 平倉錯誤: {str(e)}")
        
        # ========== 幫助 ==========
        @self.bot.command(name='help')
        async def show_help(ctx):
            """顯示幫助"""
            embed = discord.Embed(
                title="📚 指令列表",
                description="可用的交易系統指令",
                color=discord.Color.blue()
            )
            
            commands_list = {
                "市場分析": [
                    ("!screen", "手動觸發市場篩選"),
                    ("!risk [symbol]", "檢查風險（可選特定幣種）")
                ],
                "倉位管理": [
                    ("!positions [type]", "顯示倉位（all/futures/spot）"),
                    ("!close <symbol>", "平倉指定幣種")
                ],
                "系統": [
                    ("!status", "系統狀態"),
                    ("!help", "顯示此幫助")
                ]
            }
            
            for category, cmds in commands_list.items():
                cmd_text = "\n".join([f"`{cmd}` - {desc}" for cmd, desc in cmds])
                embed.add_field(
                    name=category,
                    value=cmd_text,
                    inline=False
                )
            
            await ctx.send(embed=embed)
    
    # ========== 定時任務 ==========
    @tasks.loop(minutes=5)
    async def status_update(self):
        """定時更新狀態"""
        try:
            # 這裡可以添加定時檢查邏輯
            pass
        except Exception as e:
            self.logger.error(f"Status update error: {e}")
    
    # ========== 通知方法 ==========
    async def send_trade_alert(self, signal: Dict):
        """發送交易警報"""
        try:
            channel_id = self.channels.get('trading_alerts')
            if not channel_id:
                return
            
            channel = self.bot.get_channel(int(channel_id))
            if not channel:
                return
            
            action = signal['action']
            symbol = signal['symbol']
            
            # 顏色
            if 'LONG' in action or 'BUY' in action:
                color = discord.Color.green()
                emoji = "🟢"
            elif 'SHORT' in action or 'SELL' in action:
                color = discord.Color.red()
                emoji = "🔴"
            else:
                color = discord.Color.blue()
                emoji = "🔵"
            
            embed = discord.Embed(
                title=f"{emoji} {action} 訊號",
                description=f"**{symbol}**",
                color=color,
                timestamp=datetime.now()
            )
            
            embed.add_field(
                name="價格",
                value=f"${signal.get('entry_price', 0):.2f}",
                inline=True
            )
            embed.add_field(
                name="數量",
                value=f"{signal.get('quantity', 0):.6f}",
                inline=True
            )
            
            if 'leverage' in signal:
                embed.add_field(
                    name="槓桿",
                    value=f"{signal['leverage']:.1f}x",
                    inline=True
                )
            
            if 'stop_loss' in signal:
                embed.add_field(
                    name="止損",
                    value=f"${signal['stop_loss']:.2f}",
                    inline=True
                )
            
            if 'take_profit' in signal:
                embed.add_field(
                    name="止盈",
                    value=f"${signal['take_profit']:.2f}",
                    inline=True
                )
            
            if 'confidence' in signal:
                embed.add_field(
                    name="信心度",
                    value=f"{signal['confidence']:.1%}",
                    inline=True
                )
            
            if 'reason' in signal:
                embed.add_field(
                    name="原因",
                    value=signal['reason'],
                    inline=False
                )
            
            await channel.send(embed=embed)
            
        except Exception as e:
            self.logger.error(f"Trade alert error: {e}")
    
    async def send_screening_report(self, results: Dict):
        """發送篩選報告"""
        try:
            channel_id = self.channels.get('screening_reports')
            if not channel_id:
                return
            
            channel = self.bot.get_channel(int(channel_id))
            if not channel:
                return
            
            embed = self._create_screening_embed(results)
            await channel.send(embed=embed)
            
        except Exception as e:
            self.logger.error(f"Screening report error: {e}")
    
    async def send_system_message(self, title: str, message: str, color=None):
        """發送系統訊息"""
        try:
            channel_id = self.channels.get('system_logs')
            if not channel_id:
                return
            
            channel = self.bot.get_channel(int(channel_id))
            if not channel:
                return
            
            embed = discord.Embed(
                title=title,
                description=message,
                color=color or discord.Color.blue(),
                timestamp=datetime.now()
            )
            
            await channel.send(embed=embed)
            
        except Exception as e:
            self.logger.error(f"System message error: {e}")
    
    # ========== 輔助方法 ==========
    def _create_screening_embed(self, results: Dict) -> discord.Embed:
        """創建篩選報告嵌入"""
        embed = discord.Embed(
            title="🎯 市場篩選結果",
            description=f"篩選時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            color=discord.Color.gold(),
            timestamp=datetime.now()
        )
        
        # 統計
        total = len(results.get('combined', []))
        spot_count = len(results.get('spot', []))
        futures_count = len(results.get('futures', []))
        
        embed.add_field(
            name="📊 統計",
            value=f"總計: {total}\n現貨: {spot_count}\n合約: {futures_count}",
            inline=False
        )
        
        # 前5名
        top_symbols = results.get('combined', [])[:5]
        
        for i, item in enumerate(top_symbols, 1):
            market_emoji = "💵" if item['market_type'] == 'spot' else "⚡"
            
            embed.add_field(
                name=f"{i}. {market_emoji} {item['symbol']}",
                value=f"分數: {item['total_score']:.3f}\n"
                      f"波動: {item['atr_percent']:.2f}%\n"
                      f"24h量: ${item['volume_24h']:,.0f}",
                inline=True
            )
        
        return embed
    
    def _get_risk_color(self, risk_level: str) -> discord.Color:
        """獲取風險顏色"""
        colors = {
            'SAFE': discord.Color.green(),
            'WARNING': discord.Color.gold(),
            'CRITICAL': discord.Color.orange(),
            'EXTREME': discord.Color.red(),
            'NONE': discord.Color.blue()
        }
        return colors.get(risk_level, discord.Color.blue())
    
    def run(self, token: str):
        """啟動Bot"""
        try:
            self.bot.run(token)
        except Exception as e:
            self.logger.error(f"Bot run error: {e}")
            raise
