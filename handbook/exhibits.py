"""Compact exhibits, with values in the units of the corresponding lesson."""

CHARTS = {
    2: ("How the offer is split  /  ₹ crore", ["Fresh", "Sale", "Total"], [200, 100, 300]),
    4: ("Listing records  /  archive", ["Mainboard", "SME"], [520, 1210]),
    5: ("Returns and difference  /  % or pp", ["Issue", "Index", "Excess"], [12, 3, 9]),
    7: ("Cumulative bids  /  shares", ["At ₹100", "At ₹98", "At ₹95"], [20, 70, 110]),
    9: ("Promoter stake  /  %", ["Initial", "After issue", "After sale"], [75, 60, 50]),
    10: ("Cash settlement  /  ₹", ["Blocked", "Debited", "Released"], [30000, 14700, 15300]),
    12: ("Prices  /  ₹ per share", ["Issue", "Open", "Close"], [100, 118, 109]),
    14: ("Implied return  /  fictional %", ["Base 50", "Base 500"], [20, 2]),
    16: ("Fictional speed  /  pp per day", ["Interval 1", "Interval 2"], [3, 2]),
    18: ("Illustrative absolute loss  /  pp", ["Without", "With"], [11, 10]),
    19: ("Bids relative to supply  /  times", ["QIB", "NII", "Retail"], [4, 5, 2]),
    21: ("Log demand change  /  per day", ["1 to 3 in 2d", "0 to 1 in 1d"], [0.3466, 0.6931]),
    23: ("Anchor breadth  /  unitless", ["Two funds", "Ten equal"], [0.144, 0.27]),
    24: ("Issue coverage  /  archive", ["All issues", "With data", "With SAF"], [1730, 117, 114]),
    26: ("Sales  /  ₹ crore", ["Prior", "Current", "Scenario"], [400, 500, 400]),
    28: ("From EBITDA to PAT  /  ₹ crore", ["EBITDA", "EBIT", "Pre-tax", "PAT"], [80, 60, 50, 40]),
    29: ("Funding mix  /  ₹ crore", ["Equity", "Debt", "Other"], [200, 80, 120]),
    30: ("Return measures  /  %", ["Avg. ROE", "End ROE", "ROCE"], [22.22, 20, 21.43]),
    31: ("Cash conversion  /  times", ["Current", "Scenario"], [0.9, 1.25]),
    32: ("Equity and offer  /  ₹ crore", ["Company", "Offer", "Fresh"], [1000, 300, 200]),
    36: ("P/E comparison  /  times", ["Peer 1", "Peer 2", "Peer 3", "Offer"], [18, 20, 28, 25]),
    37: ("Free cash flow  /  ₹ crore", ["Base case", "New plant"], [30, 10]),
    39: ("Equity per share  /  ₹", ["4% growth", "5% growth"], [31.50, 36.86]),
    40: ("Test outcomes  /  issues", ["Gains", "Flat or down"], [414, 262]),
    41: ("Conditional gains  /  illustrative %", ["All", "Strong", "Other"], [60, 75, 46.15]),
    43: ("Dispersion  /  pp", ["Sample", "Population"], [10, 8.16]),
    45: ("Issue rank  /  observed order", ["A", "B", "C", "D"], [1, 3, 2, 4]),
    48: ("India VIX  /  index points", ["Earlier", "Later"], [15, 18]),
    49: ("Performance  /  % or pp", ["Sector", "Nifty 50", "Excess"], [9, 5, 4]),
    52: ("Two-state update  /  state A", ["Prior", "Posterior"], [0.6, 0.273]),
    53: ("Measured factors  /  close rows", ["MMF", "IMHI", "ICF", "VDF"], [1702, 1430, 698, 74]),
    54: ("MMF by volatility weight", ["0.00", "0.10", "0.20"], [5, 3, 1]),
    57: ("Fictional miss  /  pp", ["Signed", "Absolute"], [2, 10]),
    60: ("Illustrative absolute loss  /  pp", ["Median", "Mean"], [15, 18]),
    62: ("Fitted slope by penalty", ["0", "1", "4"], [3, 2, 1]),
    63: ("Probability by odds  /  %", ["1 to 1", "3 to 1", "6 to 1"], [50, 75, 85.71]),
    66: (
        "Holdout MAE  /  pp",
        ["Median", "Ridge", "XGBoost", "Ensemble"],
        [20.38, 27.90, 26.26, 26.57],
    ),
    68: ("Input channels  /  count", ["Market", "Demand", "GMP", "Weekday", "Masks"], [3, 4, 1, 1, 9]),
    72: ("Attention mass  /  %", ["Day 1", "Day 2"], [25, 75]),
    74: ("Pinball loss at q = 0.90", ["Too low", "Too high"], [9, 1]),
    75: ("Holdout RMSE  /  pp", ["Median", "CNN-LSTM", "Hybrid"], [27.54, 27.37, 28.93]),
    78: ("Illustrative mean gain  /  %", ["Expanded", "Per issue"], [12.5, 5]),
    79: ("Missing opening prices  /  issues", ["Mainboard", "SME"], [6, 91]),
    81: (
        "Matched prices  /  issues",
        ["5 days", "30 days", "90 days", "180 days"],
        [450, 447, 413, 388],
    ),
    83: ("Test population  /  issues", ["Mainboard", "SME"], [214, 462]),
    84: ("Expanding Ridge MAE  /  pp", ["2023", "2024", "2025", "2026"], [32.22, 40.63, 28.85, 19.17]),
    86: (
        "Decisions at threshold 0.50",
        ["True gains", "False gains", "True non-gains", "Missed gains"],
        [414, 259, 3, 0],
    ),
    87: ("Observed interval coverage  /  %", ["Target", "Ensemble", "CNN-LSTM"], [80, 93.2, 65.38]),
    88: (
        "Paired comparison  /  MAE in pp",
        ["No demand", "Full Ridge", "Median"],
        [34.32, 27.90, 20.38],
    ),
    90: ("Core statements  /  test run", ["Executed", "Missed"], [491, 26]),
    92: ("2019 SME archive  /  issues", ["Listed", "With open"], [39, 7]),
    94: ("Gross offer split  /  ₹ crore", ["Fresh", "OFS", "Total"], [300, 150, 450]),
    97: ("Illustrative prices  /  ₹", ["Issue", "Open", "Peak", "End"], [100, 130, 150, 120]),
    99: ("Field availability  /  close rows", ["Revenue", "Day 180", "All rows"], [276, 388, 1705]),
    100: (
        "Frozen opening forecasts  /  MAE in pp",
        ["Median", "CNN-LSTM", "Ensemble", "Ridge"],
        [20.38, 20.48, 26.57, 27.90],
    ),
}
SITE = "https://github.com/nikunj788/India-IPO-Quant-Intelligence"
ARCHIVE = ("IPO verification archive", "https://github.com/bebhuvan/ipo-performance-verification")
IPOS = ("ipos.markets", "https://ipos.markets/data")
DAYS = ("The IPO List (theipolist.in)", "https://theipolist.in/ipo-data")
FUND = ("IPO financial archive", "https://github.com/gagandt/ipo-ai")
FLOW = ("Indian market archive", "https://github.com/aswinv90/indian-market-historical-data")
BOOK = ("SEBI Investor • Book building", "https://investor.sebi.gov.in/book_building.html")
NSE = ("NSE • e-IPO FAQ", "https://www.nseindia.com/static/trade/e-ipo-faqs")
DCF = ("Damodaran • Valuation", "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/lectures/val.html")
ML = ("scikit-learn • Validation", "https://scikit-learn.org/stable/modules/cross_validation.html")
CAL = ("scikit-learn • Calibration", "https://scikit-learn.org/stable/modules/calibration.html")
MODEL = ("Project • Methods and results", SITE)
DATA = ("Archive • Issues and dates", SITE + "/blob/main/src/collect.py")
FEATURE = ("Project • Factor definitions", SITE + "/blob/main/src/features.py")
FIT = ("Project • Evaluation", SITE + "/blob/main/src/study.py")
NNS = ("Project • Sequence code", SITE + "/blob/main/src/deep.py")
GMP = (
    "SEBI • PR 75/2026, 23 Nov",
    "https://www.sebi.gov.in/sebi_data/attachdocs/nov-2026/1795441481174.pdf",
)
SOURCES = {
    1: [BOOK, NSE],
    2: [BOOK, NSE],
    3: [GMP, FEATURE],
    4: [NSE, DAYS, IPOS],
    5: [FUND, FEATURE],
    6: [DCF, FUND],
    7: [FIT, ML],
    8: [FEATURE, FLOW],
    9: [FEATURE, IPOS],
    10: [FIT, ML],
    11: [NNS, ("Lim et al. • TFT", "https://arxiv.org/abs/1912.09363")],
    12: [MODEL, DATA],
    13: [FIT, ML],
    14: [
        MODEL,
        (
            "GitHub • Python CI",
            "https://docs.github.com/en/actions/tutorials/build-and-test-code/python",
        ),
    ],
    15: [MODEL, BOOK],
}
EXCEPTIONS = {
    4: [ARCHIVE, IPOS, NSE],
    10: [("SEBI • ASBA", "https://investor.sebi.gov.in/ipo_through_asba.html"), NSE],
    11: [
        BOOK,
        (
            "NSE • Example prospectus",
            "https://nsearchives.nseindia.com/emerge/corporates/content/KaytexFabricsLimited_PROSP.pdf",
        ),
    ],
    12: [ARCHIVE, DATA],
    24: [DAYS, IPOS, FEATURE],
    39: [DCF, MODEL],
    48: [
        ("NSE • India VIX", "https://www.nseindia.com/static/products-services/indices-indiavix-index"),
        FEATURE,
    ],
    51: [("Project • Dated news sources", SITE + "/blob/main/data/news.csv"), FEATURE],
    52: [("Project • Regime filter", SITE + "/blob/main/src/regimes.py")],
    63: [FIT, CAL],
    72: [NNS, ("Vaswani et al. • Attention", "https://arxiv.org/abs/1706.03762")],
    79: [ARCHIVE, IPOS, DATA],
    81: [FLOW, ARCHIVE],
    86: [FIT, CAL],
    87: [FIT, CAL],
    92: [MODEL, IPOS, ARCHIVE],
    100: [FIT, GMP],
}
