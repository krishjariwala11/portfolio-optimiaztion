import streamlit as st
import datetime
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from utils import (
    fetch_data, 
    calculate_returns_and_cov, 
    portfolio_performance, 
    optimize_portfolio,
    calculate_efficient_frontier,
    calculate_advanced_metrics
)

# Page Configuration
st.set_page_config(page_title="Portfolio Optimizer", layout="wide", page_icon="📈")

# Popular Tickers for easier selection
NIFTY_TICKERS = [
    "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY", "ITC", 
    "SBIN", "BHARTIARTL", "BAJFINANCE", "L&T", "KOTAKBANK", "LT",
    "AXISBANK", "HINDUNILVR", "TATAMOTORS", "ASIANPAINT", "MARUTI",
    "SUNPHARMA", "ULTRACEMCO", "TITAN", "NTPC", "M&M", "POWERGRID"
]

US_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA",
    "BRK-B", "UNH", "JNJ", "JPM", "V", "PG", "MA", "HD",
    "CVX", "ABBV", "LLY", "MRK", "PEP", "KO", "PFE", "AVGO"
]

def main():
    st.title("Global Portfolio Optimization & Benchmarking by Krish Jariwala")
    st.markdown("""
        Build an optimal portfolio from Indian or US stocks using Modern Portfolio Theory (Markowitz Model). 
        You can optimize to maximize the Sharpe Ratio or minimize the Volatility, and compare against the market benchmark.
    """)
    # st.markdown("Krish Jariwala")
    
    # Sidebar Configuration
    st.sidebar.header("Portfolio Parameters")
    
    market = st.sidebar.radio("Select Market", ["India", "US"])
    
    if market == "India":
        default_options = NIFTY_TICKERS
        default_selected = ["RELIANCE", "TCS", "HDFCBANK", "INFY"]
        benchmark_ticker = "^NSEI" # NIFTY 50
        benchmark_name = "NIFTY 50"
        default_rf = 7.0
    else:
        default_options = US_TICKERS
        default_selected = ["AAPL", "MSFT", "GOOGL", "AMZN"]
        benchmark_ticker = "^GSPC" # S&P 500
        benchmark_name = "S&P 500"
        default_rf = 4.0
        
    selected_tickers = st.sidebar.multiselect(
        f"Select Assets ({market})",
        options=default_options,
        default=default_selected
    )
    
    custom_tickers = st.sidebar.text_input("Or Enter Custom Tickers (comma separated)", value="")
    
    start_date = st.sidebar.date_input("Start Date", datetime.date(2018, 1, 1))
    end_date = st.sidebar.date_input("End Date", datetime.date.today())
    
    risk_free_rate = st.sidebar.number_input("Risk-Free Rate (%)", value=default_rf, step=0.1) / 100
    
    if st.sidebar.button("Run Optimization") or st.session_state.get('optimized', False):
        st.session_state['optimized'] = True
        
        all_tickers = set(selected_tickers)
        if custom_tickers:
            custom_list = [t.strip() for t in custom_tickers.split(",") if t.strip()]
            all_tickers.update(custom_list)
            
        all_tickers = list(all_tickers)
        
        if len(all_tickers) < 2:
            st.error("Please select at least 2 assets to optimize a portfolio.")
            return
            
        with st.spinner("Fetching historical data from Yahoo Finance..."):
            try:
                # Fetch assets and benchmark data together
                data_assets = fetch_data(all_tickers, start_date, end_date, market=market)
                data_bm = fetch_data([benchmark_ticker], start_date, end_date, market=market)
                
                # Combine to align dates
                combined_data = pd.concat([data_assets, data_bm], axis=1)
                
                # Drop any columns (tickers) that have entirely missing data
                combined_data = combined_data.dropna(axis=1, how='all')
                
                # Drop rows with any remaining missing data to ensure complete overlapping period
                combined_data = combined_data.dropna()
                
                if combined_data.empty:
                    st.error("Failed to fetch valid overlapping data for the selected tickers. Try different date ranges or tickers.")
                    return
                    
                # Separate back out
                bm_col = benchmark_ticker if market != 'India' else benchmark_ticker
                # yfinance fetch_data stripped prefix? No, fetch_data doesn't change column names.
                # However, multiindex structure handling means columns are ticker strings.
                
                if bm_col in combined_data.columns:
                    data = combined_data.drop(columns=[bm_col])
                    data_bm = combined_data[[bm_col]]
                else:
                    data = combined_data
                    data_bm = pd.DataFrame()
                    st.warning("Benchmark data missing.")

                    
            except Exception as e:
                st.error(f"Error fetching data: {e}")
                return
                
        # Clean col names for display (strip .NS if present)
        # yfinance might return a pandas Series if there's only 1 valid ticker left
        if isinstance(data, pd.Series):
            data = data.to_frame()
            
        display_names = [str(col).replace(".NS", "") for col in data.columns]
        data.columns = display_names
        
        st.subheader("Historical Asset Prices")
        
        # Check if we have data to plot
        if not data.empty and len(data) > 0:
            st.line_chart(data / data.iloc[0] * 100) # Normalized to 100
        
        # Calculations
        expected_returns, cov_matrix = calculate_returns_and_cov(data)
        
        col1, col2 = st.columns(2)
        
        # Max Sharpe Optimization
        with col1:
            st.subheader("Maximum Sharpe Ratio Portfolio")
            max_sharpe_res = optimize_portfolio(expected_returns, cov_matrix, risk_free_rate, target='Sharpe')
            
            if max_sharpe_res.success:
                weights_ms = max_sharpe_res.x
                ret_ms, vol_ms, sharpe_ms = portfolio_performance(weights_ms, expected_returns, cov_matrix, risk_free_rate)
                
                st.metric("Expected Annual Return", f"{ret_ms*100:.2f}%")
                st.metric("Annual Volatility (Risk)", f"{vol_ms*100:.2f}%")
                st.metric("Sharpe Ratio", f"{sharpe_ms:.2f}")
                
                fig_ms = go.Figure(data=[go.Pie(labels=display_names, values=weights_ms, hole=.3)])
                fig_ms.update_layout(title_text="Max Sharpe Allocations")
                st.plotly_chart(fig_ms, use_container_width=True)
            else:
                st.warning("Max Sharpe optimization did not converge.")

        # Min Volatility Optimization
        with col2:
            st.subheader("Minimum Volatility Portfolio")
            min_vol_res = optimize_portfolio(expected_returns, cov_matrix, risk_free_rate, target='Volatility')
            
            if min_vol_res.success:
                weights_mv = min_vol_res.x
                ret_mv, vol_mv, sharpe_mv = portfolio_performance(weights_mv, expected_returns, cov_matrix, risk_free_rate)
                
                st.metric("Expected Annual Return", f"{ret_mv*100:.2f}%")
                st.metric("Annual Volatility (Risk)", f"{vol_mv*100:.2f}%")
                st.metric("Sharpe Ratio", f"{sharpe_mv:.2f}")
                
                fig_mv = go.Figure(data=[go.Pie(labels=display_names, values=weights_mv, hole=.3)])
                fig_mv.update_layout(title_text="Min Volatility Allocations")
                st.plotly_chart(fig_mv, use_container_width=True)
            else:
                st.warning("Min Volatility optimization did not converge.")

        # Calculate Benchmark Metrics
        if not data_bm.empty:
            bm_daily_returns = data_bm.iloc[:, 0].pct_change().dropna()
        else:
            bm_daily_returns = pd.Series(dtype=float)

        st.markdown("---")
        st.subheader("📈 Performance Visualization (Cumulative Returns)")
        
        # Calculate daily returns for portfolios
        asset_daily_returns = data.pct_change().dropna()
        
        if not asset_daily_returns.empty:
            # Align dates between benchmark and portfolios
            common_idx = asset_daily_returns.index.intersection(bm_daily_returns.index) if not bm_daily_returns.empty else asset_daily_returns.index
            
            p_returns = asset_daily_returns.loc[common_idx]
            b_returns = bm_daily_returns.loc[common_idx] if not bm_daily_returns.empty else pd.Series(0, index=common_idx)
            
            ms_returns_ts = p_returns.dot(weights_ms)
            mv_returns_ts = p_returns.dot(weights_mv)
            
            # Cumulative
            ms_cum = (1 + ms_returns_ts).cumprod() * 100
            mv_cum = (1 + mv_returns_ts).cumprod() * 100
            bm_cum = (1 + b_returns).cumprod() * 100
            
            fig_cum = go.Figure()
            fig_cum.add_trace(go.Scatter(x=ms_cum.index, y=ms_cum, mode='lines', name='Max Sharpe Portfolio', line=dict(color='green', width=2)))
            fig_cum.add_trace(go.Scatter(x=mv_cum.index, y=mv_cum, mode='lines', name='Min Volatility Portfolio', line=dict(color='blue', width=2)))
            if not data_bm.empty:
                fig_cum.add_trace(go.Scatter(x=bm_cum.index, y=bm_cum, mode='lines', name=f'Benchmark ({benchmark_name})', line=dict(color='red', width=2, dash='dot')))
                
            fig_cum.update_layout(
                yaxis_title="Cumulative Value (Base 100)",
                xaxis_title="Date",
                hovermode="x unified"
            )
            st.plotly_chart(fig_cum, use_container_width=True)
            
            # Advanced Metrics Table
            st.subheader("📊 Comprehensive Performance Metrics")
            ms_metrics = calculate_advanced_metrics(ms_returns_ts, risk_free_rate)
            mv_metrics = calculate_advanced_metrics(mv_returns_ts, risk_free_rate)
            bm_metrics = calculate_advanced_metrics(b_returns, risk_free_rate) if not b_returns.empty else {}
            
            metrics_keys = [
                "Cumulative Return", "CAGR", "Max Drawdown", 
                "Annual Volatility", "Sharpe Ratio", "Sortino Ratio",
                "Avg Daily Return", "Avg Monthly Return", "Avg Yearly Return"
            ]
            
            def format_metric(k, v):
                if v is None or pd.isna(v): return "N/A"
                if "Ratio" in k: return f"{v:.2f}"
                return f"{v*100:.2f}%"
                
            comp_data = {
                "Metric": metrics_keys,
                "Max Sharpe Portfolio": [format_metric(k, ms_metrics.get(k)) for k in metrics_keys],
                "Min Volatility Portfolio": [format_metric(k, mv_metrics.get(k)) for k in metrics_keys],
            }
            if bm_metrics:
                comp_data[f"Benchmark ({benchmark_name})"] = [format_metric(k, bm_metrics.get(k)) for k in metrics_keys]
                
            comp_df = pd.DataFrame(comp_data)
            st.dataframe(comp_df.set_index("Metric"), use_container_width=True)
        else:
            st.warning("Not enough data to compute time series performance.")

        st.markdown("---")
        st.subheader("Efficient Frontier")
        with st.spinner("Calculating Efficient Frontier..."):
            efficient_portfolios = calculate_efficient_frontier(expected_returns, cov_matrix, risk_free_rate)
            
            if efficient_portfolios:
                ef_returns = [portfolio_performance(res.x, expected_returns, cov_matrix, risk_free_rate)[0] for res in efficient_portfolios]
                ef_vols = [portfolio_performance(res.x, expected_returns, cov_matrix, risk_free_rate)[1] for res in efficient_portfolios]
                
                # Single Assets Points
                asset_returns = expected_returns.values
                asset_vols = np.sqrt(np.diag(cov_matrix))
                
                fig_ef = go.Figure()
                
                # Frontier Curve
                fig_ef.add_trace(go.Scatter(
                    x=ef_vols, y=ef_returns, 
                    mode='lines', 
                    name='Efficient Frontier', 
                    line=dict(color='blue', width=2)
                ))
                
                # Single Assets
                fig_ef.add_trace(go.Scatter(
                    x=asset_vols, y=asset_returns, 
                    mode='markers+text', 
                    name='Individual Stocks',
                    text=display_names,
                    textposition="top center",
                    marker=dict(color='orange', size=10)
                ))
                
                # Max Sharpe Point
                fig_ef.add_trace(go.Scatter(
                    x=[vol_ms], y=[ret_ms], 
                    mode='markers', 
                    name='Max Sharpe',
                    marker=dict(color='red', size=15, symbol='star')
                ))
                
                # Min Volatility Point
                fig_ef.add_trace(go.Scatter(
                    x=[vol_mv], y=[ret_mv], 
                    mode='markers', 
                    name='Min Volatility',
                    marker=dict(color='green', size=15, symbol='star')
                ))
                
                fig_ef.update_layout(
                    xaxis_title="Volatility (Risk)",
                    yaxis_title="Expected Return",
                    xaxis=dict(tickformat=".1%"),
                    yaxis=dict(tickformat=".1%")
                )
                
                st.plotly_chart(fig_ef, use_container_width=True)
            else:
                st.warning("Could not calculate points for the efficient frontier.")
    
if __name__ == "__main__":
    main()
