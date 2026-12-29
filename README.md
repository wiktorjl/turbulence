# Turbulence - Market Regime Detection System

A CLI tool for detecting financial market turbulence using multi-tier statistical models and cross-asset analysis. Combines VIX indicators, HMM, GARCH, and Mahalanobis-distance turbulence indices to classify market regimes (low/normal/elevated/extreme) and inform position sizing, stop widths, and strategy selection for ES futures and options trading.

## What Is This and Why Does It Matter?

Markets don't behave the same way all the time. A strategy that prints money in calm markets can blow up during a crisis, and vice versa. The core problem is knowing *which* market environment you're in *right now* — not after the fact.

Turbulence answers one question: **how stressed is the market today, on a scale from 0 to 1?**

It does this by combining multiple independent signals, each capturing a different facet of market stress:

- **VIX level** — the market's own fear gauge. VIX at 12 is a different world than VIX at 35.
- **VIX term structure** — when short-term fear exceeds long-term fear (backwardation), something is breaking. This often catches stress before VIX levels alone do.
- **Realized volatility** — what's actually happening in price action, not just what options markets imply. Uses Garman-Klass (OHLC-based) for efficiency.
- **GARCH conditional volatility** — a statistical model that captures volatility clustering ("big moves follow big moves") and the leverage effect (down moves spike vol more than up moves).
- **Cross-asset turbulence** — the Kritzman & Li index measures whether assets are behaving unusually *relative to each other*. When correlations break down — stocks falling while bonds also fall, gold dropping during a selloff — that's genuine turbulence, not just high volatility.

No single indicator is reliable on its own. VIX can stay elevated while markets grind higher. Realized vol can lag. GARCH can overfit. The composite score averages out their individual noise and captures the signal they agree on.

The output is a single number (0-1) mapped to four regimes:

| Regime | Score | What it means | What to do |
|--------|-------|---------------|------------|
| **Low** | 0.00 - 0.25 | Calm, compressed vol, possibly complacent | Full size, S/R strategies, buy cheap puts |
| **Normal** | 0.25 - 0.50 | Business as usual | Standard risk, balanced approach |
| **Elevated** | 0.50 - 0.75 | Something is happening — correlations shifting, vol expanding | Cut risk 25-50%, widen stops, favor momentum |
| **Extreme** | 0.75 - 1.00 | Crisis — everything is correlated, vol is spiking | Half size or less, defined-risk only, no naked premium |

A 3-day persistence filter prevents whipsaw — the regime only officially changes after 3 consecutive days in the new state, so you're not constantly flipping positions on noise.

## How It Works

The system processes market data through three tiers of increasing complexity, then combines everything into one score:

```
                    Market Data (SPY, TLT, GLD, UUP, HYG, VIX, VIX3M)
                                        |
                    +-------------------+-------------------+
                    |                   |                   |
               Tier 1: Fast       Tier 2: Statistical  Tier 3: Multi-Asset
            (VIX thresholds,     (HMM filtered probs,  (Mahalanobis distance,
             term structure,      GJR-GARCH cond vol,   Absorption Ratio,
             Garman-Klass vol)    Hamilton switching)    GMM clustering)
                    |                   |                   |
                    +-------------------+-------------------+
                                        |
                              Normalize to [0, 1]
                           (rolling 252-day percentiles)
                                        |
                              Weighted Composite Score
                         (VIX 25%, Vol 20%, Turb 25%,
                          GARCH 15%, Term Structure 15%)
                                        |
                         Fixed Thresholds: 0.25 / 0.50 / 0.75
                                        |
                          3-Day Persistence Filter
                                        |
                              Final Regime Label
                         (low / normal / elevated / extreme)
```

**Why three tiers?** Tier 1 is instant — just compare VIX to thresholds. Tier 2 uses statistical models that capture dynamics (volatility clustering, regime persistence). Tier 3 looks across asset classes to detect systemic stress that no single-asset model can see. Each tier catches things the others miss.

**Why rolling percentiles instead of raw values?** A GARCH conditional vol of 0.02 means nothing in absolute terms — it depends on what's normal for this market. By converting everything to rolling 252-day percentile ranks, each component answers "how unusual is this reading compared to the last year?" on a consistent 0-1 scale.

![Turbulence Chart](screenshots/turbulence_ytd_2026.png)

## Prerequisites

- Python 3.8+

No external database or API keys required. Data is fetched from Yahoo Finance and stored locally as parquet files.

## Quick Start

```bash
# 1. Activate virtual environment
source .venv/bin/activate

# 2. Install in development mode
pip install -e .

# 3. Initialize data directory
turbulence init

# 4. Fetch historical data (5 years, default tickers)
turbulence fetch-data

# 5. Compute turbulence indicators
turbulence compute

# 6. Check current market regime
turbulence status --detailed
```

### Docker or Podman

```bash
# Build the image
docker build -t turbulence .

# Run with persistent data
docker run --rm -v turbulence-data:/data turbulence fetch-data
docker run --rm -v turbulence-data:/data turbulence compute
docker run --rm -v turbulence-data:/data turbulence status --detailed

# Serve the web page on http://localhost:8000
docker run --rm -p 127.0.0.1:8000:8000 -v turbulence-data:/data turbulence serve --host 0.0.0.0
```

The container runs as UID 1000 and stores data in `/data`. Earlier images ran as root and used `/root/.turbulence/data`; with a volume from one of those, start with a new volume and run `fetch-data` and `compute` again.

### Web page

`turbulence serve` shows the latest score on a dense, terminal-style page: score history, component breakdown, model inputs, regime changes, a daily log and a technical description of the model. It needs the `web` extra (`pip install -e ".[web]"`) and data from `fetch-data` and `compute`. To run it on a server with automatic updates, see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Architecture

### Tier 1: Fast Indicators
- **VIX regime classification**: Threshold-based (VIX < 15 = complacent, 15-20 = normal, 20-25 = elevated, 25-30 = high, > 30 = panic)
- **VIX term structure**: VIX/VIX3M ratio detecting backwardation (stress) vs contango (calm)
- **Garman-Klass volatility**: OHLC-based estimator on rolling 30-day windows, annualized
- **Percentile classification**: Auto-adapting quartile-based regime detection

### Tier 2: Statistical Models
- **Hidden Markov Models**: 2-3 state Gaussian HMM using filtered probabilities (not Viterbi)
- **GJR-GARCH(1,1)**: Asymmetric volatility with Student's t distribution
- **Hamilton regime-switching**: Markov regression with switching variance

### Tier 3: Multi-Asset Turbulence
- **Kritzman & Li turbulence index**: Mahalanobis distance detecting correlation breakdowns
- **Absorption ratio**: PCA-based systemic fragility measure
- **Gaussian Mixture Models**: Unsupervised regime clustering

### Composite Scoring
Combines five normalized (0-1) components with weights:
- VIX percentile (25%)
- VIX term structure (15%)
- Realized vol percentile (20%)
- Turbulence index percentile (25%)
- GARCH conditional vol percentile (15%)

Maps to four regimes using fixed thresholds with a 3-day persistence filter:
- **Low** (0.00-0.25): Calm markets, normal trading
- **Normal** (0.25-0.50): Average volatility
- **Elevated** (0.50-0.75): Heightened uncertainty, reduce risk
- **Extreme** (0.75-1.00): Crisis conditions, defensive positioning

## CLI Commands

### Initialize Data Directory

```bash
turbulence init
```

Creates the `~/.turbulence/data/` directory structure for storing price data and computed results as parquet files.

### Fetch Market Data

```bash
# Fetch default tickers (SPY, TLT, GLD, UUP, HYG, ^VIX, ^VIX3M) for last 5 years
turbulence fetch-data

# Fetch specific date range and tickers
turbulence fetch-data --start-date 2020-01-01 --end-date 2023-12-31 --tickers 'SPY,^VIX'
```

### Compute Indicators

```bash
# Compute all indicators (Tier 1, 2, 3, composite)
turbulence compute

# Compute specific tier
turbulence compute --indicators tier1

# Store results from a date on (earlier prices still warm up the windows)
turbulence compute --start-date 2024-01-01
```

### Check Current Status

```bash
# Show current market regime
turbulence status

# Show detailed component scores
turbulence status --detailed

# Export status as JSON
turbulence status --format json
```

### Run Backtest

Walk-forward validation that slides a training window through historical data,
running the full tier1-tier2-tier3-composite pipeline on each window and evaluating
out-of-sample predictions.

```bash
# Standard 3-year train / 6-month test backtest
turbulence backtest --start-date 2015-01-01 --end-date 2023-12-31

# Custom walk-forward parameters
turbulence backtest --start-date 2015-01-01 --train-window 500 --test-window 100 --step-size 63

# Save results to CSV
turbulence backtest --start-date 2015-01-01 --output backtest_results.csv
```

### Generate Report

Generates a self-contained HTML or PDF report with regime timeline, component analysis,
and trading recommendations.

```bash
# Generate HTML report for last year
turbulence report --output turbulence_report.html

# Generate PDF report for custom period
turbulence report --start-date 2020-01-01 --end-date 2023-12-31 --output report.pdf --format pdf

# Generate report without charts (faster)
turbulence report --output report.html --no-include-charts
```

PDF output requires the `weasyprint` package (`pip install weasyprint`).

### Generate Chart

```bash
# Generate turbulence chart (requires matplotlib)
turbulence chart --output chart.png

# YTD chart
turbulence chart --ytd --output ytd.png
```

## Configuration

Configuration is managed via environment variables or a `.env` file at the project root:

```bash
# Data directory (optional, defaults to ~/.turbulence/data)
TURBULENCE_DATA_DIR=/path/to/data

# Optional settings
LOG_LEVEL=INFO
API_RATE_LIMIT_DELAY=0.2
API_MAX_RETRIES=3
```

## Data Storage

All data is stored as parquet files in `~/.turbulence/data/` (configurable via `TURBULENCE_DATA_DIR`):

```
~/.turbulence/data/
├── prices/
│   ├── SPY.parquet
│   ├── TLT.parquet
│   ├── GLD.parquet
│   ├── UUP.parquet
│   ├── HYG.parquet
│   ├── VIX.parquet
│   └── VIX3M.parquet
├── composite_scores.parquet
├── regime_classifications.parquet
└── volatility_metrics.parquet
```

## Trading Applications

### ES Futures
- **Position sizing**: Cut risk 25-50% when turbulence > 0.50, half size when > 0.75
- **Stop widths**: Widen S/R zones by 1.5x ATR in high-vol regimes
- **Strategy selection**: S/R bounces in low-vol, momentum/breakout in high-vol

### Options
- **Low-vol regimes**: Buy cheap OTM puts, consider debit spreads
- **High-vol regimes**: Sell premium via credit spreads (90% of VIX > 30 spikes resolve in 3 months)
- **Extreme regimes**: Avoid naked short premium, use defined-risk spreads

## Module Structure

```
src/turbulence/
├── __init__.py          # Package initialization and exports
├── cli.py               # Click-based CLI interface
├── config.py            # Configuration management
├── storage.py           # Parquet-based file storage layer
├── data_fetcher.py      # yfinance data fetching
├── plotting.py          # Chart generation with regime zones
├── tier1.py             # VIX and Garman-Klass indicators
├── tier2.py             # HMM, GARCH, Hamilton models
├── tier3.py             # Turbulence index, Absorption Ratio, GMM
├── composite.py         # Composite scoring with persistence filter
├── backtest.py          # Walk-forward validation engine
├── report.py            # HTML/PDF report generator
└── utils.py             # Error handling and utilities
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Code formatting
black src/

# Type checking
mypy src/
```

## Key References

- Kritzman & Li (2010): "Skulls, Financial Turbulence, and Risk Management"
- Hamilton (1989): Regime-switching framework
- Ang & Bekaert (2002, 2004): Regime-based asset allocation
- Kritzman et al. (2011): Absorption ratio for systemic risk

## License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.

See [TURBULENCE.md](docs/TURBULENCE.md) for the full design document and academic references.
