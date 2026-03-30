# Global Portfolio Optimization & Benchmarking

Created by **Krish Jariwala**

🚀 [Live Demo](https://portfolio-opt-krish.streamlit.app/)

An interactive web application built with Python and Streamlit to optimize investment portfolios using Modern Portfolio Theory (Markowitz Model). The tool currently supports both the **Indian Market (NIFTY 50)** and the **US Market (S&P 500)**.

## Features

- **Global Market Support:** Toggle effortlessly between the Indian and US equity markets.
- **Dynamic Asset Selection:** Includes presets for the NIFTY 50 and S&P 500, alongside the ability to analyze custom tickers (e.g. `RELIANCE.NS`, `AAPL`).
- **Optimal Allocations:** Calculates the **Maximum Sharpe Ratio** and **Minimum Volatility** portfolios.
- **Efficient Frontier Visualization:** Interactive Plotly charts mapping out the risk-return spectrum along with your individual assets.
- **Automated Benchmarking:** Automatically fetches the corresponding market index (`^NSEI` or `^GSPC`) to gauge your portfolio's performance.
- **Advanced Analytics:** Detailed metrics including:
  - Cumulative Returns
  - Compound Annual Growth Rate (CAGR)
  - Annual Volatility (Risk)
  - Max Drawdown
  - Sharpe & Sortino Ratios

## Installation and Execution

1. Clone the repository:
   ```bash
   git clone https://github.com/krishjariwala11/portfolio-optimiaztion.git
   cd portfolio-optimiaztion
   ```

2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   streamlit run app.py
   ```

## Technologies Used
- Streamlit
- yfinance
- Pandas / NumPy / SciPy
- Plotly

## License
MIT License
