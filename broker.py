import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import time
from datetime import datetime, timedelta


st.set_page_config(
    page_title="Acetradex - Advanced Broker Simulator",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed" # Collapsed on login screen
)

# Custom CSS (Enhanced for Login Page)
st.markdown("""
    <style>
    /* Main background colors */
    .stApp {
        background-color: #0e1117;
        color: #fafafa;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #161b22;
    }
    
    /* Metrics styling */
    div[data-testid="stMetricValue"] {
        font-size: 1.2rem !important;
        color: #FFD700; /* Gold/Yellow */
    }
    
    /* Button Styling */
    .stButton button {
        width: 100%;
        border-radius: 5px;
        font-weight: bold;
    }
    
    /* Google Button Style */
    .google-btn {
        background-color: #ffffff;
        color: #333;
        border: 1px solid #ddd;
    }
    
    /* Success/Error highlights for P/L */
    .profit { color: #00cc44; font-weight: bold; }
    .loss { color: #ff3333; font-weight: bold; }
    
    /* Login Form Container */
    .login-container {
        padding: 2rem;
        border-radius: 10px;
        background-color: #1e2530;
        margin-top: 50px;
    }
    </style>
""", unsafe_allow_html=True)

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user_email' not in st.session_state:
    st.session_state.user_email = None
if 'auth_mode' not in st.session_state:
    st.session_state.auth_mode = 'login' # or 'register'
if 'user_db' not in st.session_state:
    st.session_state.user_db = {"demo@example.com": "password123"} # Mock Database

# Broker App State
if 'balance' not in st.session_state:
    st.session_state.balance = 10000.00
if 'equity' not in st.session_state:
    st.session_state.equity = 10000.00
if 'positions' not in st.session_state:
    st.session_state.positions = []
if 'history' not in st.session_state:
    st.session_state.history = []
if 'market_data' not in st.session_state:
    # Initialize 100 candles of mock data
    assets = ['EUR/USD', 'BTC/USD', 'XAU/USD (Gold)']
    st.session_state.market_data = {}
    for asset in assets:
        base_price = 1.1000 if 'EUR' in asset else (65000 if 'BTC' in asset else 2300)
        volatility = 0.0005 if 'EUR' in asset else (100 if 'BTC' in asset else 2)
        prices = [base_price]
        for _ in range(100):
            change = np.random.normal(0, volatility)
            prices.append(prices[-1] + change)
        df = pd.DataFrame({'Close': prices})
        df['Open'] = df['Close'].shift(1)
        df['High'] = df[['Open', 'Close']].max(axis=1) + (volatility * 0.5)
        df['Low'] = df[['Open', 'Close']].min(axis=1) - (volatility * 0.5)
        df = df.dropna()
        st.session_state.market_data[asset] = df

def get_current_price(symbol):
    return st.session_state.market_data[symbol].iloc[-1]['Close']

def update_market(symbol):
    df = st.session_state.market_data[symbol]
    last_close = df.iloc[-1]['Close']
    vol = 0.0002 if 'EUR' in symbol else (50 if 'BTC' in symbol else 1.5)
    change = np.random.normal(0, vol)
    new_close = last_close + change
    new_open = last_close
    new_high = max(new_open, new_close) + (abs(change) * 0.2)
    new_low = min(new_open, new_close) - (abs(change) * 0.2)
    new_row = pd.DataFrame({'Open': [new_open], 'High': [new_high], 'Low': [new_low], 'Close': [new_close]})
    st.session_state.market_data[symbol] = pd.concat([df, new_row]).tail(100)

def execute_trade(symbol, action, volume, leverage):
    price = get_current_price(symbol)
    contract_size = 100000 if 'EUR' in symbol else (1 if 'BTC' in symbol else 100)
    margin_required = (price * volume * contract_size) / leverage
    
    if st.session_state.equity < margin_required:
        st.error("❌ Insufficient Margin!")
        return

    trade = {
        'id': int(time.time()),
        'symbol': symbol,
        'type': action,
        'volume': volume,
        'entry_price': price,
        'time': datetime.now().strftime("%H:%M:%S"),
        'contract_size': contract_size,
        'margin': margin_required
    }
    st.session_state.positions.append(trade)
    st.success(f"✅ {action} Order Opened")

def close_trade(trade_id):
    for i, trade in enumerate(st.session_state.positions):
        if trade['id'] == trade_id:
            current_price = get_current_price(trade['symbol'])
            if trade['type'] == 'BUY':
                profit = (current_price - trade['entry_price']) * trade['volume'] * trade['contract_size']
            else:
                profit = (trade['entry_price'] - current_price) * trade['volume'] * trade['contract_size']
            st.session_state.balance += profit
            st.session_state.history.append({**trade, 'exit_price': current_price, 'profit': profit, 'close_time': datetime.now().strftime("%H:%M:%S")})
            del st.session_state.positions[i]
            st.rerun()
            break

def login_page():
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.title("Acetradex Login")
        st.markdown("Sign in to access the trading terminal.")
        
        # Toggle between Login and Register
        mode = st.session_state.auth_mode
        
        with st.container():
            st.markdown("---")
            email = st.text_input("Email Address", placeholder="demo@example.com")
            password = st.text_input("Password", type="password", placeholder="password123")
            
            if mode == 'register':
                confirm_pass = st.text_input("Confirm Password", type="password")
            
            col_btn, col_google = st.columns(2)
            
            with col_btn:
                if mode == 'login':
                    if st.button("Sign In", type="primary"):
                        if email in st.session_state.user_db and st.session_state.user_db[email] == password:
                            st.session_state.logged_in = True
                            st.session_state.user_email = email
                            st.success("Login successful!")
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error("Invalid email or password")
                else:
                    if st.button("Create Account", type="primary"):
                        if password != confirm_pass:
                            st.error("Passwords do not match")
                        elif email in st.session_state.user_db:
                            st.error("User already exists")
                        elif len(password) < 4:
                            st.error("Password too short")
                        else:
                            st.session_state.user_db[email] = password
                            st.success("Account created! Please log in.")
                            st.session_state.auth_mode = 'login'
                            st.rerun()

            with col_google:
                if st.button("🔵 Continue with Google"):
                    with st.spinner("Connecting to Google..."):
                        time.sleep(1.5) # Simulate API delay
                        st.session_state.logged_in = True
                        st.session_state.user_email = "google_user@gmail.com"
                        st.rerun()

            st.markdown("---")
            if mode == 'login':
                st.caption("Don't have an account?")
                if st.button("Register New Account"):
                    st.session_state.auth_mode = 'register'
                    st.rerun()
            else:
                st.caption("Already have an account?")
                if st.button("Back to Login"):
                    st.session_state.auth_mode = 'login'
                    st.rerun()


def main_app():
    
    with st.sidebar:
        st.title("Acetradex 📊")
        st.caption(f"Logged in as: {st.session_state.user_email}")
        
        if st.button("Log Out"):
            st.session_state.logged_in = False
            st.rerun()
            
        st.markdown("### 💼 Account Summary")
        
        floating_pl = 0.0
        used_margin = 0.0
        for trade in st.session_state.positions:
            curr_price = get_current_price(trade['symbol'])
            if trade['type'] == 'BUY':
                pl = (curr_price - trade['entry_price']) * trade['volume'] * trade['contract_size']
            else:
                pl = (trade['entry_price'] - curr_price) * trade['volume'] * trade['contract_size']
            floating_pl += pl
            used_margin += trade['margin']

        st.session_state.equity = st.session_state.balance + floating_pl
        margin_level = (st.session_state.equity / used_margin * 100) if used_margin > 0 else 0

        col1, col2 = st.columns(2)
        with col1: st.metric("Balance", f"${st.session_state.balance:,.2f}")
        with col2: st.metric("Equity", f"${st.session_state.equity:,.2f}")
        
        st.metric("Floating P/L", f"${floating_pl:,.2f}", delta_color="normal")
        st.progress(min(1.0, max(0.0, used_margin / st.session_state.equity)) if st.session_state.equity > 0 else 0)
        
        st.divider()
        selected_asset = st.selectbox("Select Asset", list(st.session_state.market_data.keys()))
        leverage = st.select_slider("Leverage", options=[1, 10, 50, 100, 500, 2000, "Unlimited"], value=100)
        if leverage == "Unlimited": leverage = 999999


    current_price = get_current_price(selected_asset)
    prev_price = st.session_state.market_data[selected_asset].iloc[-2]['Close']
    price_delta = current_price - prev_price

    col_main_1, col_main_2, col_main_3 = st.columns([2, 4, 2])
    with col_main_1:
        st.metric(label=selected_asset, value=f"{current_price:.5f}", delta=f"{price_delta:.5f}")
    with col_main_3:
        if st.button("🔄 Refresh Market"):
            update_market(selected_asset)
            st.rerun()

    df_chart = st.session_state.market_data[selected_asset]
    fig = go.Figure(data=[go.Candlestick(x=df_chart.index, open=df_chart['Open'], high=df_chart['High'], low=df_chart['Low'], close=df_chart['Close'], name=selected_asset)])
    fig.update_layout(title=f"{selected_asset} Live Chart", yaxis_title='Price', template='plotly_dark', height=500, margin=dict(l=0, r=0, t=30, b=0), xaxis_rangeslider_visible=False)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Trading Terminal")
    t_col1, t_col2, t_col3 = st.columns([1, 1, 2])
    with t_col1:
        volume = st.number_input("Volume (Lots)", min_value=0.01, value=0.10, step=0.01)
    with t_col2:
        st.caption(f"Contract Size: {'100k' if 'EUR' in selected_asset else 'Standard'}")
        st.caption(f"Req Margin: ${(current_price * volume * (100000 if 'EUR' in selected_asset else 100)) / leverage:,.2f}")
    with t_col3:
        b_col1, b_col2 = st.columns(2)
        with b_col1:
            if st.button("🔻 SELL", type="primary", use_container_width=True):
                execute_trade(selected_asset, 'SELL', volume, leverage)
                update_market(selected_asset)
                st.rerun()
        with b_col2:
            if st.button("💚 BUY", type="primary", use_container_width=True):
                execute_trade(selected_asset, 'BUY', volume, leverage)
                update_market(selected_asset)
                st.rerun()

    st.divider()
    tab1, tab2 = st.tabs(["📈 Open Positions", "📜 Trade History"])
    with tab1:
        if not st.session_state.positions:
            st.info("No open positions.")
        else:
            cols = st.columns([1, 2, 1, 1, 2, 2, 2, 1])
            headers = ["ID", "Symbol", "Type", "Vol", "Entry", "Current", "Profit ($)", "Action"]
            for col, h in zip(cols, headers): col.markdown(f"**{h}**")
            for t in st.session_state.positions:
                curr = get_current_price(t['symbol'])
                pl = (curr - t['entry_price']) * t['volume'] * t['contract_size'] if t['type'] == 'BUY' else (t['entry_price'] - curr) * t['volume'] * t['contract_size']
                c1, c2, c3, c4, c5, c6, c7, c8 = st.columns([1, 2, 1, 1, 2, 2, 2, 1])
                c1.text(str(t['id'])[-4:])
                c2.text(t['symbol'])
                c3.markdown(f"<span style='color: {'#00cc44' if t['type'] == 'BUY' else '#ff3333'}'>{t['type']}</span>", unsafe_allow_html=True)
                c4.text(t['volume'])
                c5.text(f"{t['entry_price']:.5f}")
                c6.text(f"{curr:.5f}")
                c7.markdown(f"<span class='{'profit' if pl >= 0 else 'loss'}'>{pl:.2f}</span>", unsafe_allow_html=True)
                with c8:
                    if st.button("✖", key=f"close_{t['id']}"): close_trade(t['id'])

    with tab2:
        if st.session_state.history:
            st.dataframe(pd.DataFrame(st.session_state.history)[['symbol', 'type', 'volume', 'entry_price', 'exit_price', 'profit', 'close_time']].style.applymap(lambda x: 'color: #00cc44' if x > 0 else 'color: #ff3333', subset=['profit']), use_container_width=True)
        else:
            st.info("No trade history yet.")

if st.session_state.logged_in:
    main_app()
else:
    login_page()