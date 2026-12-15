"""Examples from Price Discovery in Indian IPOs. Run from the repository root.
Use python -m reports.learning_examples or append a page number, e.g. 39.
Use --offline to run the 98 examples that need no local archive.
Pages 79 and 82 read the local database and forecast file. Numerical examples
are illustrative unless identified as archive or study results in the book.
"""
import sys


def page_001():
    """A share of the business."""
    old, new = 8, 2  # crore shares
    return 100 * new / (old + new)


def page_002():
    """Two markets, two cash flows."""
    price = 100  # rupees per share
    new, sold = 2, 1  # crore shares
    return price * new, price * (new + sold)


def page_003():
    """Who records what in India?."""
    nse, bse = {'A', 'B'}, {'B', 'C'}
    # Union removes the shared identifier.
    return len(nse.union(bse))


def page_004():
    """Mainboard and SME listings."""
    # Counts from the December 2026 archive
    return round(100 * 1210 / (520 + 1210), 2)


def page_005():
    """Choosing a benchmark."""
    stock = 112 / 100 - 1
    index = 20600 / 20000 - 1
    return round(100 * (stock - index), 2)  # pp


def page_006():
    """From draft filing to listing."""
    # YYYY-MM-DD strings sort chronologically.
    days = ['2024-08-20', '2024-10-02']
    return [d for d in days if d <= '2024-09-01']


def page_007():
    """Building the order book."""
    book = [(100, 20), (98, 50), (95, 40)]
    # Count eligible shares at the candidate price.
    return sum(q for price, q in book if price >= 98)


def page_008():
    """Measuring the offer."""
    gross, fresh = 300, 200  # crore rupees
    return round(100 * fresh / gross, 2)


def page_009():
    """Promoter ownership after an offer."""
    before = 6 / 8
    after = (6 - 1) / (8 + 2)
    return 100 * (before - after)  # percentage points


def page_010():
    """Lots, cash blocks and allotment."""
    block = 2 * 150 * 100
    debit = 150 * 98
    return block - debit  # released rupees


def page_011():
    """The anchor allocation."""
    anchor, offer = 90, 300
    # Compare both amounts on the same price basis.
    return 100 * anchor / offer


def page_012():
    """Three prices on listing day."""
    p, first, last = 100, 118, 109
    # Compare a buyer at the open with an allottee.
    return round(100 * (last / first - 1), 2), 100 * (last - p) / p


def page_013():
    """What an unofficial quote can tell us."""
    base, difference = 100, 8  # invented units
    return base + difference


def page_014():
    """Comparing premiums across offers."""
    # Same fictional difference, two reference prices
    return [100 * 10 / p for p in (50, 500)]


def page_015():
    """A quote has two dates."""
    rows = [(1, 1), (2, 5)]  # observed, released
    return [o for o, a in rows if max(o, a) <= 3]


def page_016():
    """From daily changes to momentum."""
    # The second interval lasts two days.
    speeds = [(5 - 2) / 1, (9 - 5) / 2]
    return speeds[1] - speeds[0]


def page_017():
    """Error, bias and reliability."""
    errors = [8, -12]  # synthetic percentage points
    mae = sum(map(abs, errors)) / len(errors)
    return round(1 / (1 + mae / 100), 4)


def page_018():
    """Designing the missing experiment."""
    a, b = [8, 14], [5, 15]  # paired losses
    return sum(x - y for x, y in zip(a, b)) / len(a)


def page_019():
    """Reading category demand."""
    # Numerator and denominator both use millions.
    return [(bid / offer) for bid, offer in [(12, 3), (8, 4)]]


def page_020():
    """Combining investor categories."""
    bids, seats = [12, 8, 15], [3, 4, 3]
    return sum(bids) / sum(seats)  # consistent scope


def page_021():
    """Demand through time."""
    from math import log1p
    # log1p(x) evaluates ln(1 + x).
    return round((log1p(3) - log1p(1)) / 2, 4)


def page_022():
    """Institutional conviction."""
    from math import log, sqrt
    # Geometric averaging happens on shifted values.
    return round(log(16 / sqrt(4 * 9)), 3)


def page_023():
    """Concentration within anchors."""
    # Square fractions before summing to measure concentration.
    weights = [.6, .4]
    hhi = sum(w ** 2 for w in weights)
    return round(.30 * (1 - hhi), 3)


def page_024():
    """When demand becomes a story."""
    # Count issues before estimating coverage.
    return round(100 * 117 / 1730, 2), 351 / 117


def page_025():
    """Reading three statements together."""
    opening = 15  # all amounts in crore
    flows = [36, -20, -6]
    return opening + sum(flows)


def page_026():
    """Revenue and sustainable growth."""
    sales, prior = 500, 400
    # Remove the volume factor multiplicatively.
    return round(100 * ((sales / prior) / 1.10 - 1), 2)


def page_027():
    """What EBITDA captures."""
    sales, margin_pct = 500, 16
    return sales * margin_pct / 100  # estimated crore


def page_028():
    """From operations to net income."""
    # Return both earnings in crore and margin in percent.
    ebitda, dep, interest, tax = 80, 20, 10, 10
    pat = ebitda - dep - interest - tax
    return pat, 100 * pat / 500


def page_029():
    """Debt and the balance sheet."""
    assets, debt, other = 400, 80, 120
    equity = assets - debt - other
    return debt / equity  # borrowing intensity


def page_030():
    """Returns earned on capital."""
    # Use the denominator matching each numerator.
    roe = 40 / ((160 + 200) / 2)
    return round(100 * roe, 2), round(100 * 60 / 280, 2)


def page_031():
    """Do profits convert to cash?."""
    # Exclude losses and tiny positive denominators.
    def quality(cfo, pat):
        return cfo / pat if pat > 1e-6 else None
    return quality(36, 40), quality(36, -2)


def page_032():
    """From issue price to equity value."""
    post = 8 + 2  # exclude the secondary sale
    price = 100
    return post * price, 300 / (post * price)


def page_033():
    """Earnings per share and P/E."""
    # Reconcile the per-share and aggregate methods.
    profit, count, price = 40, 10, 100
    eps = profit / count
    return price / eps, price * count / profit


def page_034():
    """Book value and sales multiples."""
    # Both denominators must use the same crore scale.
    value, book, sales = 1000, 200, 500
    return value / book, value / sales


def page_035():
    """Valuing the operating business."""
    ev = 1000 + 80 - 20  # crore rupees
    return ev / 80


def page_036():
    """Peer selection and dislocation."""
    # Compute relative premium, then the implied price.
    from statistics import median
    peer = median([18, 20, 28])
    return 25 / peer - 1, peer * 4


def page_037():
    """Building a cash-flow forecast."""
    nopat = 60 * (1 - .20)  # operating profit after tax
    return nopat + 20 - 30 - 8


def page_038():
    """Choosing the discount rate."""
    # Apply the tax shield to the cost of debt only.
    wacc = .75 * .14 + .25 * .08 * (1 - .25)
    return round(wacc, 4), round(112 / (1 + wacc), 2)


def page_039():
    """Terminal value and sensitivity."""
    from src.math_finance import dcf
    # Forecast, rate, growth, debt, cash, shares in crore
    return round(dcf([30], .12, .04, 80, 20, 10), 2)


def page_040():
    """What is the chance of a gain?."""
    wins, observed = 414, 676
    return round(100 * wins / observed, 2)  # percent


def page_041():
    """Updating a belief with evidence."""
    # Condition on the subset meeting the demand test.
    joint = 36 / 100
    strong = (36 + 12) / 100
    return joint / strong


def page_042():
    """Expected return versus median."""
    p = .70
    return round(p * 10 + (1 - p) * (-30), 2)  # percent


def page_043():
    """How variable are listing gains?."""
    # Compare the sample and population conventions.
    from statistics import stdev, pstdev
    r = [-10, 0, 10]
    return stdev(r), round(pstdev(r), 2)


def page_044():
    """Quantiles and prediction ranges."""
    # Use linear interpolation for both endpoints.
    import numpy as np
    r = [-20, -5, 0, 10, 40]
    return np.quantile(r, [.1, .9]).round(2).tolist()


def page_045():
    """Ranking and association."""
    from scipy.stats import spearmanr
    # The library handles tied observations too.
    return round(float(spearmanr([1,2,3,4], [1,3,2,4])[0]), 2)


def page_046():
    """Simulation and sampling uncertainty."""
    import numpy as np
    rng = np.random.default_rng(42)  # reproducible draws
    return rng.choice([-5, 0, 20], (1000, 3)).mean(1).shape


def page_047():
    """Momentum across horizons."""
    now = 21000  # index points
    return [round(100 * (now / old - 1), 2) for old in [21200, 20000]]


def page_048():
    """Reading India VIX."""
    # Report index points first, then relative change.
    old, new = 15, 18
    return new - old, round(100 * (new / old - 1), 2)


def page_049():
    """Sector rotation."""
    sector = 100 * (872 / 800 - 1)
    return round(sector - 5, 2)  # excess in pp


def page_050():
    """Following institutional money."""
    foreign, domestic = -800, 1050  # crore
    return foreign + domestic


def page_051():
    """Measuring the tone of news."""
    from src.math_finance import tone
    # Check the dictionary and its simple negation rule.
    return round(tone('strong growth despite risk'), 3), tone('not strong')


def page_052():
    """Markets as changing states."""
    w = [.6 * .2, .4 * .8]
    return [round(v / sum(w), 3) for v in w]  # sum to one


def page_053():
    """A factor begins with a hypothesis."""
    # Use close-stage rows as the ICF denominator.
    from src.features import FACTORS
    return len(FACTORS), round(100 * 698 / 1705, 2)


def page_054():
    """Combining broad-market signals."""
    # Vary only the penalty on the VIX change.
    def mmf(weight):
        return (6 + 4) / 2 - weight * 20
    return [mmf(w) for w in (0, .1, .2)]


def page_055():
    """Measuring primary market heat."""
    from math import log1p
    # Demand of four gives ln(5).
    return round(log1p(9) + .10 + log1p(4), 3)


def page_056():
    """When demand and premiums disagree."""
    from math import asinh, log1p
    return round(log1p(4) - asinh(10 / 10), 3)  # illustrative


def page_057():
    """Learning from prior forecast misses."""
    from statistics import mean
    e = [12, -12, 6]  # earlier issues only
    return mean(e), mean(map(abs, e))


def page_058():
    """Ownership and liquidity constraints."""
    # Convert crore to rupees before scaling to parts per million.
    pdf = 25 / 100 + 100 / 300
    lrf = 1e6 * 15000 / (300 * 1e7)
    return round(pdf, 4), lrf


def page_059():
    """Comparing factors on equal terms."""
    mu, sd = 10, 2
    # Apply the same frozen scale to every later value.
    return [(v - mu) / sd for v in [14, 8]]


def page_060():
    """Set the benchmark before fitting."""
    # Give each issue equal weight in the average loss.
    from statistics import median, mean
    y = [-5, 4, 40]
    return mean(abs(v - median(y)) for v in y)


def page_061():
    """Fitting a line to returns."""
    # Fit an intercept as well as a slope.
    from statistics import linear_regression
    fit = linear_regression([1, 2, 3], [2, 5, 8])
    return fit.slope, fit.intercept


def page_062():
    """Shrinking noisy coefficients."""
    # Compare unpenalised and penalised solutions.
    return [6 / (2 + penalty) for penalty in (0, 1, 4)]


def page_063():
    """Estimating a probability of gain."""
    from math import exp, log
    score = log(3)  # log odds
    return 1 / (1 + exp(-score))


def page_064():
    """How a random forest predicts."""
    y = [2, 4, 18, 20]
    parent = sum((v - 11) ** 2 for v in y)
    return parent - 4  # four child residuals of magnitude one


def page_065():
    """Learning from residuals."""
    # Hold the correction fixed while changing the learning rate.
    prior, change = 12, 8
    return [prior + eta * change for eta in (.05, .045)]


def page_066():
    """Combining forecasts."""
    a, b, actual = 18, 6, 10
    return (a + b) / 2 - actual  # forecast minus actual


def page_067():
    """Explaining a particular prediction."""
    parts = {'demand': 8, 'pricing': -4, 'market': 1}
    return 12 + sum(parts.values())  # reconstructed forecast


def page_068():
    """Turning an IPO into a sequence."""
    import numpy as np
    x = np.zeros((64, 14, 18))  # batch first
    return x.size, x[:, -1, :].shape


def page_069():
    """A convolution detects local patterns."""
    x = [2, 3, 7, 8]
    # Slide one step at a time.
    return [x[i + 2] - x[i] for i in range(len(x) - 2)]


def page_070():
    """Depth, pooling and regularisation."""
    import numpy as np
    a = np.maximum([-3, 2, 4], 0)  # ReLU
    return float(a.mean())  # average pool


def page_071():
    """How an LSTM retains information."""
    # The retained memory and new input use different gates.
    old, forget, write, candidate = .8, .75, .2, -.5
    return round(forget * old + write * candidate, 3)


def page_072():
    """Attention over historical days."""
    import numpy as np
    z = np.array([0., np.log(3)])
    w = np.exp(z - z.max())  # stable exponentials
    return round(float(w @ [2, 10] / w.sum()), 3)


def page_073():
    """A compact temporal fusion network."""
    from src.deep import Sequence
    net = Sequence('TFT', 18, 12)  # 12 example static inputs
    return net.attention.embed_dim // net.attention.num_heads


def page_074():
    """Learning three quantiles."""
    # Test two residuals of equal size and opposite sign.
    def pinball(e, q):
        return max(q * e, (q - 1) * e)
    return [round(pinball(e, .9), 2) for e in (10, -10)]


def page_075():
    """Does complexity earn its place?."""
    # Positive means the network cost more under MAE.
    return round(20.48171 - 20.37854, 5)


def page_076():
    """Running a reproducible study."""
    import sys
    # Confirm that the interpreter meets the project minimum.
    return sys.version_info[:2] >= (3, 11)


def page_077():
    """Fingerprinting the input archive."""
    from hashlib import sha256
    a, b = b'100', b'100\n'  # a trailing newline differs
    return len(sha256(a).hexdigest()), sha256(a).digest() == sha256(b)


def page_078():
    """Joining records without duplication."""
    # A one-to-many check requires unique keys on the left.
    import pandas as pd
    left = pd.DataFrame({'id': ['A', 'B']})
    right = pd.DataFrame({'id': ['A','A','A','B']})
    return len(left.merge(right, on='id', validate='1:m'))


def page_079():
    """Asking a precise SQL question."""
    # COUNT(first) skips missing prices.
    import duckdb
    with duckdb.connect('data/processed/ipo.duckdb', read_only=True) as db:
        n = db.execute('SELECT count(*) - count(first) FROM issues').fetchone()
    return n[0]


def page_080():
    """Constructing a decision snapshot."""
    # Forward fill uses past observations only.
    import pandas as pd
    s = pd.Series([100, 105, 90], index=[3, 5, 8])
    return int(s.reindex([7], method='ffill', tolerance=5).iloc[0])


def page_081():
    """Testing outcomes that mature later."""
    initial, later = 80, 92
    return round(100 * (later / initial - 1), 2)  # return from close


def page_082():
    """Writing a leakage test."""
    import pandas as pd
    p = pd.read_csv('results/predictions.csv')
    # Both columns use the same ISO date convention.
    return bool((p.trained_through < p.cut).all())


def page_083():
    """Freeze a credible test period."""
    main, sme = 214, 462
    # Weight of SME issues in a pooled issue-level score.
    return round(100 * sme / (main + sme), 2)


def page_084():
    """Walk forward through changing markets."""
    # Weight the annual errors by the number of test rows.
    errors = [28.845065, 19.171128]
    counts = [367, 309]
    return round(sum(n * e for n, e in zip(counts, errors)) / sum(counts), 2)


def page_085():
    """Read a forecast error table."""
    # Take the square root after averaging the squared errors.
    from math import sqrt
    e = [3, -5]
    return round(sqrt(sum(v * v for v in e) / len(e)), 3)


def page_086():
    """A classifier can get every gain right."""
    tp, fp, tn, fn = 414, 259, 3, 0
    # Specificity is recall for non-gains.
    return round(100 * tn / (tn + fp), 2)


def page_087():
    """Calibration and interval coverage."""
    # Pair each probability with its observed outcome.
    p, y = [.8, .6], [1, 0]
    return round(sum((a - b) ** 2 for a, b in zip(p, y)) / len(y), 3)


def page_088():
    """Is the improvement credible?."""
    # Calculate the ablation benefit and the gap to the median.
    without, full, median = 34.31877, 27.89886, 20.37854
    return round(without - full, 2), round(full - median, 2)


def page_089():
    """A public repository with private inputs."""
    paths = ['src/a.py', 'tests/b.py', '.env', 'data/raw/a.csv']
    # Illustrative allowlist for this small release.
    return [p for p in paths if p.startswith(('src/', 'tests/'))]


def page_090():
    """Automating a quality gate."""
    # A threshold applies to the unrounded coverage ratio.
    total, missed = 517, 26
    coverage = 100 * (total - missed) / total
    return round(coverage, 2), coverage >= 85


def page_091():
    """The research API."""
    from api.main import Inputs, valuation
    x = Inputs(flows=[10], rate=.1, growth=0, debt=5, cash=1, shares_cr=2)
    return valuation(x)['inr_per_share']  # direct function call


def page_092():
    """Using the research terminal."""
    observed, listed = 7, 39
    return round(100 * observed / listed, 2)  # 2019 SME coverage


def page_093():
    """Monitoring a release."""
    # Compare percentage points with relative growth.
    old, new = 60 / 100, 84 / 120
    return round(100 * (new - old), 2), round(100 * (84 / 60 - 1), 2)


def page_094():
    """Glossary • issuance and ownership."""
    price, gross, ofs = 75, 450, 150
    return (gross - ofs) / price, ofs / price  # crore shares


def page_095():
    """Glossary • demand and allocation."""
    supply, requested = 1000, 5000
    return requested / supply, supply / requested  # multiple and fill


def page_096():
    """Glossary • accounts and valuation."""
    # Compute P/E, earnings yield in percent and P/S.
    value, profit, sales = 900, 45, 600
    return value / profit, 100 * profit / value, value / sales


def page_097():
    """Glossary • return and risk."""
    # Only the denominator changes across these three returns.
    end = 120
    return [round(100 * (end / start - 1), 2) for start in [100, 130, 150]]


def page_098():
    """Glossary • model evaluation."""
    # Absolute errors remove any cancellation of signs.
    actual, pred = [2, 20], [12, 30]
    return sum(abs(a - p) for a, p in zip(actual, pred)) / 2


def page_099():
    """Interview case • challenge the evidence."""
    # Bounds are possible without a row-level join.
    n, a, b = 1705, 276, 388
    return max(0, a + b - n), min(a, b)


def page_100():
    """Interview case • defend the project."""
    ensemble, baseline = 26.56874, 20.37854
    return round(ensemble - baseline, 2)  # extra pp of error


if __name__ == "__main__":
    offline = sys.argv[1:] == ['--offline']
    selected = range(1, 101) if offline or len(sys.argv) == 1 else [int(sys.argv[1])]
    for page in selected:
        if offline and page in (79, 82):
            continue
        if not 1 <= page <= 100:
            raise SystemExit("Choose a page from 1 through 100")
        print(page, globals()[f"page_{page:03}"]())
