"""
Configuration constants for the swing trading scanner.
"""
from typing import Dict, List

# Ticker universe - 150+ stocks
PROFESSIONAL_TICKERS: List[str] = [
    # Mega Cap Tech
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA",
    # Large Cap Tech
    "AVGO", "ORCL", "CRM", "ADBE", "CSCO", "ACN", "IBM", "INTC", "AMD", "QCOM",
    "TXN", "NOW", "INTU", "AMAT", "PANW", "MU", "LRCX", "ADI", "KLAC", "SNPS",
    "CDNS", "NXPI", "MRVL", "ASML", "DELL", "HPQ", "HPE", "NTAP", "STX", "WDC",
    # Financials
    "BRK-B", "JPM", "V", "MA", "BAC", "WFC", "GS", "MS", "AXP", "BLK",
    "SPGI", "C", "SCHW", "CB", "PGR", "BX", "CME", "ICE", "MCO", "AON",
    "MRSH", "TFC", "PNC", "USB", "COF", "AIG", "MET", "PRU", "ALL", "TRV",
    # Healthcare
    "UNH", "JNJ", "LLY", "PFE", "ABBV", "MRK", "TMO", "ABT", "CVS", "DHR",
    "BMY", "AMGN", "MDT", "GILD", "ISRG", "SYK", "BSX", "VRTX", "REGN", "ZTS",
    "ELV", "CI", "HUM", "MRNA", "BIIB", "HCA", "IQV", "A", "DXCM", "IDXX",
    # Consumer
    "WMT", "HD", "PG", "KO", "PEP", "COST", "MCD", "NKE", "SBUX", "TGT",
    "LOW", "CMG", "BKNG", "MAR", "HLT", "YUM", "DPZ", "LULU", "ROST", "TJX",
    "CVX", "DG", "DLTR", "ORLY", "AZO", "GM", "F", "TSCO", "BBY", "KMX",
    # Industrials
    "CAT", "BA", "HON", "UNP", "UPS", "RTX", "DE", "LMT", "GE", "MMM",
    "EMR", "ETN", "ITW", "FDX", "NSC", "WM", "CSX", "JCI", "PH", "TT",
    "CARR", "OTIS", "CTAS", "FAST", "GWW", "ROK", "DOV", "AME", "HWM", "SWK",
    # Energy & Materials
    "XOM", "CVX", "COP", "SLB", "EOG", "MPC", "PXD", "VLO", "OXY", "HAL",
    "LIN", "APD", "SHW", "ECL", "DD", "NEM", "FCX", "NUE", "DOW", "PPG",
    # Real Estate & Utilities
    "PLD", "AMT", "CCI", "EQIX", "PSA", "O", "WELL", "SPG", "VICI", "DLR",
    "NEE", "SO", "DUK", "AEP", "EXC", "SRE", "D", "PCG", "ED", "XEL",
    # Growth/Momentum Stocks
    "SHOP", "SQ", "ROKU", "SNAP", "PINS", "UBER", "LYFT", "DASH", "ABNB", "COIN",
    "PLTR", "NET", "DDOG", "SNOW", "MDB", "OKTA", "ZM", "DOCU", "VEEV", "TEAM",
    "ZS", "CRWD", "FTNT", "WDAY", "HUBS", "TWLO", "BILL", "GTLB", "S", "U",
    "PATH", "ESTC", "SPLK", "DT", "RBLX", "HOOD", "RIVN", "LCID", "NIO", "XPEV",
    # High Beta/Small Cap Leaders
    "ENPH", "SEDG", "PLUG", "FSLR", "RUN", "NOVA", "WOLF", "AFRM", "UPST", "SOFI",
    "CELH", "SMCI", "IONQ", "ARM", "KVUE", "CAVA", "FROG", "TMDX", "AXON", "MPWR",
    # ETFs for comparison
    "SPY", "QQQ", "DIA", "IWM", "XLK", "XLF", "XLV", "XLE", "XLI", "XLP", "XLY",
    "XLB", "XLRE", "XLU", "SMH", "SOXX", "IBB", "XBI", "ARKK", "ICLN",
    # International ETFs (often outperform in US-led downturns)
    "EFA", "EWJ", "EWG", "EWU", "EWC", "EWA", "FXI", "EEM", "INDA", "EWT", "EWZ",
    # Gold & precious metals (safe-haven / inflation hedge)
    "GLD", "GDX", "GDXJ", "IAU", "SLV",
    # Gold / silver miners
    "RGLD", "WPM", "AEM", "KGC", "AG", "PAAS",
    # Additional energy
    "DVN", "MRO", "FANG", "AR", "EQT",
    # Additional commodity / materials
    "CLF", "AA", "VALE",
]

# ETF sector override - yfinance returns nothing for ETFs
ETF_SECTOR_OVERRIDE: Dict[str, str] = {
    # Sector ETFs -> their own sector
    "XLK": "Technology",
    "XLF": "Financials",
    "XLV": "Healthcare",
    "XLE": "Energy",
    "XLI": "Industrials",
    "XLP": "Consumer Staples",
    "XLY": "Consumer Discretionary",
    "XLB": "Materials",
    "XLRE": "Real Estate",
    "XLU": "Utilities",
    "XLC": "Communication Services",
    # Thematic/subsector ETFs
    "SMH": "Technology",
    "SOXX": "Technology",
    "IBB": "Healthcare",
    "XBI": "Healthcare",
    "ARKK": "Technology",
    "ICLN": "Utilities",
    # Broad market ETFs - sector-neutral, skip sector-based filtering
    "SPY": "_BROAD_MARKET",
    "QQQ": "_BROAD_MARKET",
    "DIA": "_BROAD_MARKET",
    "IWM": "_BROAD_MARKET",
    # International ETFs - treat as broad market to skip sector filter
    "EFA": "_BROAD_MARKET",
    "EWJ": "_BROAD_MARKET",
    "EWG": "_BROAD_MARKET",
    "EWU": "_BROAD_MARKET",
    "EWC": "_BROAD_MARKET",
    "EWA": "_BROAD_MARKET",
    "FXI": "_BROAD_MARKET",
    "EEM": "_BROAD_MARKET",
    "INDA": "_BROAD_MARKET",
    "EWT": "_BROAD_MARKET",
    "EWZ": "_BROAD_MARKET",
    # Gold / precious metals ETFs -> Materials sector
    "GLD": "Materials",
    "IAU": "Materials",
    "SLV": "Materials",
    "GDX": "Materials",
    "GDXJ": "Materials",
}

# 11 GICS sectors - full mapping
SECTOR_ETFS: Dict[str, str] = {
    "Technology": "XLK",
    "Healthcare": "XLV",
    "Financials": "XLF",
    "Consumer Discretionary": "XLY",
    "Consumer Staples": "XLP",
    "Energy": "XLE",
    "Industrials": "XLI",
    "Materials": "XLB",
    "Real Estate": "XLRE",
    "Utilities": "XLU",
    "Communication Services": "XLC",
}

# Inverse ETFs for hedge suggestions in bear markets
INVERSE_ETFS: Dict[str, str] = {
    "XLK": "PSQ",   # Short QQQ as tech proxy
    "XLF": "SKF",
    "XLE": "ERY",
    "SMH": "SOXS",
    "SPY": "SH",
    "QQQ": "PSQ",
    "IWM": "RWM",
}

# Trading mode configurations
MODE_CONFIGS: Dict[str, dict] = {
    "BULL": {
        "strategy_weights": {
            "pullback": 1.2,
            "breakout": 1.3,
            "failed_breakout": 1.0,
            "reversal": 0.5,
        },
        "filter_defaults": {
            "min_rs": 60,
            "min_rr": 1.5,
            "max_risk_pct": 8.0,
            "max_base_tightness": 25,
            "min_momentum": 40,
        },
        "sizing_guidance": {
            "max_positions": 4,
            "risk_per_trade_pct": 2.0,
            "max_portfolio_risk_pct": 8.0,
            "position_size_mult": 1.0,
        },
        "ui_message": (
            "Green circle **Bull Mode** -- Market trend is up. "
            "Favor pullbacks and breakouts. Full position sizes OK. "
            "Avoid counter-trend reversals unless high-conviction."
        ),
        "ui_avoid": "Counter-trend reversals, low-RS laggards",
        "ui_prioritize": "Pullbacks to 20 EMA, breakouts on volume",
    },
    "BEAR": {
        "strategy_weights": {
            "pullback": 0.5,
            "breakout": 0.4,
            "failed_breakout": 0.8,
            "reversal": 1.3,
        },
        "filter_defaults": {
            "min_rs": 40,
            "min_rr": 2.0,
            "max_risk_pct": 5.0,
            "max_base_tightness": 20,
            "min_momentum": 20,
        },
        "sizing_guidance": {
            "max_positions": 2,
            "risk_per_trade_pct": 1.0,
            "max_portfolio_risk_pct": 4.0,
            "position_size_mult": 0.5,
        },
        "ui_message": (
            "Red circle **Bear Mode** -- Market trend is down. "
            "Reduce position sizes by 50%. Only take high-conviction reversals "
            "or failed breakout recoveries. Protect capital."
        ),
        "ui_avoid": "Breakouts (high failure rate), oversized positions",
        "ui_prioritize": "Oversold reversals at major support, capital preservation",
    },
    "NEUTRAL": {
        "strategy_weights": {
            "pullback": 1.0,
            "breakout": 0.9,
            "failed_breakout": 1.1,
            "reversal": 0.7,
        },
        "filter_defaults": {
            "min_rs": 50,
            "min_rr": 1.5,
            "max_risk_pct": 8.0,
            "max_base_tightness": 25,
            "min_momentum": 30,
        },
        "sizing_guidance": {
            "max_positions": 3,
            "risk_per_trade_pct": 1.5,
            "max_portfolio_risk_pct": 6.0,
            "position_size_mult": 0.75,
        },
        "ui_message": (
            "Yellow circle **Neutral Mode** -- No clear trend. "
            "Standard filters apply. Slight preference for "
            "failed breakout recoveries (shakeout pattern)."
        ),
        "ui_avoid": "Aggressive breakout chasing, oversized bets",
        "ui_prioritize": "Failed breakout recoveries, tight-base pullbacks",
    },
    "CHOPPY": {
        "strategy_weights": {
            "pullback": 0.6,
            "breakout": 0.4,
            "failed_breakout": 1.2,
            "reversal": 1.0,
        },
        "filter_defaults": {
            "min_rs": 40,
            "min_rr": 2.0,
            "max_risk_pct": 5.0,
            "max_base_tightness": 15,
            "min_momentum": 20,
        },
        "sizing_guidance": {
            "max_positions": 2,
            "risk_per_trade_pct": 1.0,
            "max_portfolio_risk_pct": 4.0,
            "position_size_mult": 0.5,
        },
        "ui_message": (
            "Orange circle **Choppy Mode** -- Market is range-bound and volatile. "
            "Be very selective. Demand tight bases and strong R/R. "
            "Breakouts will likely fail -- focus on recovery patterns."
        ),
        "ui_avoid": "Breakouts (high chop failure), wide-base setups",
        "ui_prioritize": "Tight bases, failed breakout recoveries, patience",
    },
}

# Known ticker renames (symbol changed)
TICKER_RENAMES: Dict[str, str] = {
    "MMC": "MRSH",
    "FB": "META",
}

# Cache paths
CACHE_DIR = "scanner/cache"
UNIVERSE_VALIDATED_PATH = "scanner/cache/universe_validated.json"
TICKER_SECTOR_CACHE_PATH = "scanner/cache/ticker_sector_map.json"
UNIVERSE_CACHE_DAYS = 7
