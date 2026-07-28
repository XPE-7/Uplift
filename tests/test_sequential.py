from analysis.statistical.sequential import obrien_fleming_boundary, run_sprt, run_sprt_series


def test_sprt_rejects_null_with_strong_signal():
    # observed rate (~15%) is well above p1 (13%) - should reject the null
    result = run_sprt(conversions=1500, total=10000, p0=0.10, p1=0.13)
    assert result.decision == "reject_null"


def test_sprt_accepts_null_with_no_signal():
    # observed rate matches p0 exactly with plenty of data - should accept the null
    result = run_sprt(conversions=1000, total=10000, p0=0.10, p1=0.13)
    assert result.decision == "accept_null"


def test_sprt_continues_with_insufficient_data():
    result = run_sprt(conversions=11, total=100, p0=0.10, p1=0.13)
    assert result.decision == "continue"


def test_sprt_series_returns_one_result_per_day():
    daily = [(10, 100), (25, 250), (100, 1000), (1500, 10000)]
    results = run_sprt_series(daily, p0=0.10, p1=0.13)
    assert len(results) == len(daily)
    assert results[-1].decision == "reject_null"


def test_obrien_fleming_boundary_shrinks_over_time():
    early = obrien_fleming_boundary(0.1)
    late = obrien_fleming_boundary(1.0)
    assert early > late
