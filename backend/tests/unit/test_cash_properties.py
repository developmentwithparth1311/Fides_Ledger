from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from vyaparsetu.cash_engine import CashEvent, Provenance, simulate

START = datetime(2027, 1, 1, tzinfo=UTC)


@given(st.integers(-10000, 10000), st.lists(st.integers(-1000, 1000), max_size=50))
def test_cash_conservation_and_shuffle_invariance(opening: int, amounts: list[int]) -> None:
    events = tuple(
        CashEvent(
            str(i),
            START + timedelta(days=i % 4),
            amount,
            "test",
            Provenance.MODEL_ESTIMATE,
            (str(i),),
        )
        for i, amount in enumerate(amounts)
    )
    end = START + timedelta(days=4)
    result = simulate(opening, events, 0, end)
    assert result == simulate(opening, events[::-1], 0, end)
    assert result.ending_paise == opening + sum(amounts)
    assert result.minimum_paise == min([opening, *(p.balance_paise for p in result.path)])
