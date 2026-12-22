from datetime import date
import os
from dotenv import load_dotenv

# Load secrets (GROQ_API_KEY) from the project's .env once, for every entry point.
# Explicit path so it works no matter which folder the app is started from.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

AS_OF_DATE=date(2026, 12, 15)
# Absolute path, so it works from any working directory.
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "data", "sales_agent.db"))
LLM_MODEL="openai/gpt-oss-20b"
EMBEDDING_MODEL="all-MiniLM-L6-v2"
RERANKER_MODEL="cross-encoder/ms-marco-MiniLM-L-6-v2"
# Source: credit_policy.txt, "Churn and Recovery Actions".
# <31 days: active | 31-44: warning | 45+: churn risk
CHURN_WARNING_DAYS=31
CHURN_RISK_DAYS=45
# Synthetic data size
NUM_CUSTOMERS = 300
HISTORY_MONTHS = 24

# Source: credit_policy.txt, "Order rules by credit utilization".
# utilization = outstanding balance / credit limit (a fraction, 0.70 means 70%)
# <0.70: full order | 0.70 to <0.85: allowed, flag supervisor
# 0.85 to 0.95: collect payment first | >0.95: credit block
# Boundary rule: a band starts AT its lower value (exactly 0.85 is the upper band),
# but the block needs strictly MORE than 0.95 (exactly 0.95 is not blocked).
CREDIT_FLAG_UTILIZATION = 0.70
CREDIT_COLLECT_UTILIZATION = 0.85
CREDIT_BLOCK_UTILIZATION = 0.95
CREDIT_COLLECT_FRACTION = 0.50  # collect at least 50% of outstanding in the collect band

# Forecast engine (forecast/). Simple, explainable methods chosen by backtest.
# Backtest = predict each of the last FORECAST_TEST_MONTHS known months from the
# months before it, and keep the method with the lowest average error.
FORECAST_MIN_TRAIN = 3          # months of history needed before the first test point
FORECAST_TEST_MONTHS = 6        # how many recent months the backtest scores
FORECAST_SEASON = 12            # seasonal naive looks back one year
# Confidence from history length and relative error (backtest MAE / recent mean).
FORECAST_HIGH_MIN_HISTORY = 12
FORECAST_HIGH_MAX_REL_ERROR = 0.25
FORECAST_MED_MIN_HISTORY = 6
FORECAST_MED_MAX_REL_ERROR = 0.50

def today():
    return AS_OF_DATE
