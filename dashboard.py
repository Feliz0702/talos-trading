#!/usr/bin/env python3
"""
Talos Crypto Trading System v2.0
Streamlit 監控儀表板
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 添加項目路徑
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

env_file = PROJECT_ROOT / '.env'
if env_file.exists():
    load_dotenv(env_file)

# 導入組件
from src.futures.binance_futures_api import BinanceFuturesAPI
from src.futures.liquidation_monitor import LiquidationMonitor

# 頁面配置
st.set_page_config(
    page_title="Talos Crypto Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定義CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .success-text {
        color: #28a745;
        font-weight: bold;
    }
    .danger-text {
        color: #dc3545;
        font-weight: bold;
    }
    .warning-text {
        color: #ffc107;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# ==================== 初始化 ====================

@st.cache_resource
def init_api():
    """初始化 API 連接"""
    try:
        api_key = os.getenv('BINANCE_FUTURES_API_KEY', '')
        api_secret = os.getenv('BINANCE_FUTURES_API_SECRET', '')
        testnet = False
        api = BinanceFuturesAPI(
            api_key=api_key,
            api_secret=api_secret,
            testnet=testnet
        )
        return api
    except Exception as e:
        st.error(f"❌ API初始化失敗: {e}")
        return None

# ==================== 側邊欄 ====================

def render_sidebar():
    """渲染側邊欄"""
    with st.sidebar:
        st.image("https://via.placeholder.com/200x80?text=TALOS+CRYPTO", use_container_width=True)
        
        st.markdown("---")
        
        # 頁面選擇
        page = st.radio(
            "📑 導航",
            ["總覽", "持倉管理", "風險監控", "交易歷史", "績效分析", "系統狀態"],
            index=0
        )
        
        st.markdown("---")
        
        # 刷新設置
        st.subheader("🔄 刷新設置")
        auto_refresh = st.checkbox("自動刷新", value=True)
        refresh_interval = st.slider("刷新間隔（秒）", 5, 60, 30)
        
        if auto_refresh:
            st.info(f"⏱️ 每 {refresh_interval} 秒自動刷新")
        
        st.markdown("---")
        
        # 快速操作
        st.subheader("⚡ 快速操作")
        if st.button("🔄 手動刷新", use_container_width=True):
            st.rerun()
        
        if st.button("🛑 緊急平倉", use_container_width=True, type="primary"):
            st.warning("⚠️ 確認要平掉所有倉位嗎？")
        
        st.markdown("---")
        
        # 系統信息
        st.caption(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        st.caption("[模擬] 模式" if os.getenv('TRADING_MODE', 'paper').lower() == 'paper' else "[實盤] 模式")
        
        return page, auto_refresh, refresh_interval

# ==================== 總覽頁面 ====================

def render_overview(api):
    """渲染總覽頁面"""
    st.markdown('<div class="main-header">📊 系統總覽</div>', unsafe_allow_html=True)
    
    # 獲取帳戶信息
    try:
        account = api.get_account_info()
        total_balance = float(account.get('totalWalletBalance', 0))
        available_balance = float(account.get('availableBalance', 0))
        unrealized_pnl = float(account.get('totalUnrealizedProfit', 0))
        
        # 關鍵指標
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "💰 總資產",
                f"${total_balance:,.2f}",
                delta=f"${unrealized_pnl:,.2f}"
            )
        
        with col2:
            st.metric(
                "💵 可用餘額",
                f"${available_balance:,.2f}",
                delta=None
            )
        
        with col3:
            margin_used = total_balance - available_balance
            margin_ratio = (margin_used / total_balance * 100) if total_balance > 0 else 0
            st.metric(
                "📊 保證金使用率",
                f"{margin_ratio:.1f}%",
                delta=None
            )
        
        with col4:
            roi = (unrealized_pnl / total_balance * 100) if total_balance > 0 else 0
            st.metric(
                "📈 當前回報率",
                f"{roi:+.2f}%",
                delta=None
            )
        
        st.markdown("---")
        
        # 倉位概覽
        positions = api.get_position_risk()
        active_positions = [p for p in positions if float(p['positionAmt']) != 0]
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("📌 活躍倉位")
            
            if active_positions:
                position_data = []
                for pos in active_positions:
                    position_data.append({
                        '交易對': pos['symbol'],
                        '方向': '🟢 做多' if float(pos['positionAmt']) > 0 else '🔴 做空',
                        '數量': abs(float(pos['positionAmt'])),
                        '入場價': f"${float(pos['entryPrice']):,.2f}",
                        '當前價': f"${float(pos['markPrice']):,.2f}",
                        '槓桿': f"{pos['leverage']}x",
                        '未實現盈虧': f"${float(pos['unRealizedProfit']):,.2f}",
                        '強平價': f"${float(pos['liquidationPrice']):,.2f}"
                    })
                
                df_positions = pd.DataFrame(position_data)
                st.dataframe(df_positions, use_container_width=True, hide_index=True)
            else:
                st.info("📭 目前沒有活躍倉位")
        
        with col2:
            st.subheader("📊 倉位分布")
            
            if active_positions:
                # 倉位價值分布
                position_values = []
                position_labels = []
                
                for pos in active_positions:
                    value = abs(float(pos['positionAmt']) * float(pos['entryPrice']))
                    position_values.append(value)
                    position_labels.append(pos['symbol'])
                
                fig = go.Figure(data=[go.Pie(
                    labels=position_labels,
                    values=position_values,
                    hole=.3
                )])
                
                fig.update_layout(
                    height=300,
                    margin=dict(l=0, r=0, t=30, b=0),
                    showlegend=True
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("無倉位數據")
        
    except Exception as e:
        st.error(f"❌ 數據加載失敗: {e}")

# ==================== 持倉管理 ====================

def render_positions(api):
    """渲染持倉管理頁面"""
    st.markdown('<div class="main-header">📊 持倉管理</div>', unsafe_allow_html=True)
    
    try:
        positions = api.get_position_risk()
        active_positions = [p for p in positions if float(p['positionAmt']) != 0]
        
        if not active_positions:
            st.info("📭 目前沒有活躍倉位")
            return
        
        # 倉位詳情
        for pos in active_positions:
            symbol = pos['symbol']
            position_amt = float(pos['positionAmt'])
            entry_price = float(pos['entryPrice'])
            mark_price = float(pos['markPrice'])
            unrealized_pnl = float(pos['unRealizedProfit'])
            leverage = pos['leverage']
            liquidation_price = float(pos['liquidationPrice'])
            
            # 計算指標
            pnl_percent = (unrealized_pnl / (abs(position_amt) * entry_price)) * 100
            liq_distance = abs(mark_price - liquidation_price) / mark_price * 100
            
            # 風險等級
            if liq_distance < 15:
                risk_level = "🔴 極高"
                risk_color = "danger"
            elif liq_distance < 25:
                risk_level = "🟠 高"
                risk_color = "warning"
            elif liq_distance < 40:
                risk_level = "🟡 中等"
                risk_color = "warning"
            else:
                risk_level = "🟢 低"
                risk_color = "success"
            
            with st.expander(f"{'🟢' if position_amt > 0 else '🔴'} {symbol} - {risk_level}", expanded=True):
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("方向", "做多" if position_amt > 0 else "做空")
                    st.metric("數量", f"{abs(position_amt):.6f}")
                
                with col2:
                    st.metric("入場價", f"${entry_price:,.2f}")
                    st.metric("當前價", f"${mark_price:,.2f}", delta=f"{((mark_price-entry_price)/entry_price*100):+.2f}%")
                
                with col3:
                    st.metric("槓桿", f"{leverage}x")
                    st.metric("盈虧", f"${unrealized_pnl:,.2f}", delta=f"{pnl_percent:+.2f}%")
                
                with col4:
                    st.metric("強平價", f"${liquidation_price:,.2f}")
                    st.metric("強平距離", f"{liq_distance:.1f}%")
                
                # 操作按鈕
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button(f"📉 平倉 {symbol}", key=f"close_{symbol}"):
                        st.warning(f"⚠️ 確認平倉 {symbol}?")
                
                with col2:
                    if st.button(f"📊 調整槓桿", key=f"leverage_{symbol}"):
                        st.info("槓桿調整功能")
                
                with col3:
                    if st.button(f"🛡️ 設置止損", key=f"stop_{symbol}"):
                        st.info("止損設置功能")
        
    except Exception as e:
        st.error(f"❌ 數據加載失敗: {e}")

# ==================== 風險監控 ====================

def render_risk_monitor(api):
    """渲染風險監控頁面"""
    st.markdown('<div class="main-header">⚠️ 風險監控</div>', unsafe_allow_html=True)
    
    try:
        positions = api.get_position_risk()
        active_positions = [p for p in positions if float(p['positionAmt']) != 0]
        
        if not active_positions:
            st.success("✅ 無活躍倉位，無風險")
            return
        
        # 風險統計
        col1, col2, col3, col4 = st.columns(4)
        
        total_positions = len(active_positions)
        at_risk = 0
        total_exposure = 0
        total_pnl = 0
        
        for pos in active_positions:
            mark_price = float(pos['markPrice'])
            liq_price = float(pos['liquidationPrice'])
            liq_distance = abs(mark_price - liq_price) / mark_price * 100
            
            if liq_distance < 25:
                at_risk += 1
            
            position_amt = float(pos['positionAmt'])
            total_exposure += abs(position_amt * mark_price)
            total_pnl += float(pos['unRealizedProfit'])
        
        with col1:
            st.metric("總倉位", total_positions)
        
        with col2:
            st.metric("風險倉位", at_risk, delta=f"{(at_risk/total_positions*100):.0f}%" if total_positions > 0 else "0%")
        
        with col3:
            st.metric("總曝險", f"${total_exposure:,.0f}")
        
        with col4:
            st.metric("總盈虧", f"${total_pnl:,.2f}")
        
        st.markdown("---")
        
        # 風險詳情表
        st.subheader("📋 風險詳情")
        
        risk_data = []
        for pos in active_positions:
            symbol = pos['symbol']
            mark_price = float(pos['markPrice'])
            liq_price = float(pos['liquidationPrice'])
            liq_distance = abs(mark_price - liq_price) / mark_price * 100
            
            if liq_distance < 15:
                risk = "🔴 極高"
            elif liq_distance < 25:
                risk = "🟠 高"
            elif liq_distance < 40:
                risk = "🟡 中"
            else:
                risk = "🟢 低"
            
            risk_data.append({
                '交易對': symbol,
                '當前價': f"${mark_price:,.2f}",
                '強平價': f"${liq_price:,.2f}",
                '強平距離': f"{liq_distance:.1f}%",
                '風險等級': risk,
                '槓桿': f"{pos['leverage']}x",
                '未實現盈虧': f"${float(pos['unRealizedProfit']):,.2f}"
            })
        
        df_risk = pd.DataFrame(risk_data)
        df_risk = df_risk.sort_values('強平距離')
        
        st.dataframe(df_risk, use_container_width=True, hide_index=True)
        
        # 風險圖表
        st.subheader("📊 風險分布")
        
        # 強平距離柱狀圖
        fig = px.bar(
            df_risk,
            x='交易對',
            y='強平距離',
            color='風險等級',
            color_discrete_map={
                '🔴 極高': 'red',
                '🟠 高': 'orange',
                '🟡 中': 'yellow',
                '🟢 低': 'green'
            },
            title='各倉位強平距離'
        )
        
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error(f"❌ 風險監控失敗: {e}")

# ==================== 系統狀態 ====================

def render_system_status(api):
    """渲染系統狀態頁面"""
    st.markdown('<div class="main-header">🔧 系統狀態</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔗 API 連接狀態")
        
        try:
            # 測試 API 連接
            api.get_exchange_info()
            st.success("[OK] Binance 合約 API - 已連線")
        except:
            st.error("[ERROR] Binance 合約 API - 連線失敗")
        
        # 模擬/實盤狀態
        if os.getenv('TRADING_MODE', 'paper').lower() == 'paper':
            st.info("[模擬] 當前為模擬模式（仍連實盤行情/帳戶資料）")
        else:
            st.warning("[實盤] 當前為真實交易模式（連實盤）")
    
    with col2:
        st.subheader("💾 系統資源")
        
        # 這裡可以添加系統資源監控
        st.metric("CPU 使用率", "25%")
        st.metric("內存使用", "1.2 GB / 4.0 GB")
        st.metric("磁盤空間", "15 GB / 100 GB")
    
    st.markdown("---")
    
    # 日誌查看
    st.subheader("📜 最新日誌")
    
    log_file = Path("logs") / f"trading_{datetime.now().strftime('%Y%m%d')}.log"
    
    if log_file.exists():
        with open(log_file, 'r') as f:
            logs = f.readlines()
            last_logs = logs[-50:]  # 最後50行
            
            st.text_area("", value=''.join(last_logs), height=300)
    else:
        st.info("📭 暫無日誌")

# ==================== 主程序 ====================

def main():
    """主程序"""
    # 初始化 API
    api = init_api()
    
    if api is None:
        st.error("❌ 無法初始化 API，請檢查配置")
        return
    
    # 渲染側邊欄
    page, auto_refresh, refresh_interval = render_sidebar()
    
    # 根據選擇渲染頁面
    if page == "總覽":
        render_overview(api)
    elif page == "持倉管理":
        render_positions(api)
    elif page == "風險監控":
        render_risk_monitor(api)
    elif page == "系統狀態":
        render_system_status(api)
    else:
        st.info(f"🚧 {page} 頁面開發中...")
    
    # 自動刷新
    if auto_refresh:
        import time
        time.sleep(refresh_interval)
        st.rerun()

if __name__ == "__main__":
    main()
