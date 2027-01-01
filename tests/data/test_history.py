"""History features may only use what was known before the review was written."""
import pandas as pd
import pandas.testing as pdt

from src.data.history import past_only

PRIOR = 4.0


def reviews(*rows) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["user_id", "timestamp", "rating"])


def test_first_review_has_no_history():
    out = past_only(reviews(("a", 1, 1.0)), "user_id", PRIOR)
    assert out["user_id_count"].tolist() == [0]
    assert out["user_id_mean"].tolist() == [PRIOR]


def test_count_grows_with_earlier_reviews_of_the_same_user_only():
    df = reviews(("a", 1, 5.0), ("b", 2, 1.0), ("a", 3, 2.0), ("a", 4, 3.0))
    assert past_only(df, "user_id", PRIOR)["user_id_count"].tolist() == [0, 0, 1, 2]


def test_mean_is_pulled_towards_the_prior():
    df = reviews(("a", 1, 5.0), ("a", 2, 1.0))
    out = past_only(df, "user_id", PRIOR, weight=4)
    assert out["user_id_mean"].tolist() == [PRIOR, (5.0 + 4 * PRIOR) / 5]


def test_own_rating_does_not_change_own_features():
    low = past_only(reviews(("a", 1, 5.0), ("a", 2, 1.0)), "user_id", PRIOR)
    high = past_only(reviews(("a", 1, 5.0), ("a", 2, 5.0)), "user_id", PRIOR)
    pdt.assert_frame_equal(low, high)


def test_reviews_written_at_the_same_moment_do_not_see_each_other():
    df = reviews(("a", 1, 5.0), ("a", 2, 1.0), ("a", 2, 5.0), ("a", 3, 3.0))
    out = past_only(df, "user_id", PRIOR)
    assert out["user_id_count"].tolist() == [0, 1, 1, 3]
    assert out["user_id_mean"][1] == out["user_id_mean"][2]


def test_later_reviews_change_nothing():
    """Training and use must see the same value, so cutting the data off later changes no row."""
    df = reviews(("a", 1, 5.0), ("b", 2, 1.0), ("a", 3, 2.0), ("b", 4, 3.0), ("a", 5, 1.0))
    full = past_only(df, "user_id", PRIOR)
    for end in range(1, len(df)):
        pdt.assert_frame_equal(past_only(df[:end], "user_id", PRIOR), full[:end])


def test_row_order_and_index_do_not_matter():
    df = reviews(("a", 1, 5.0), ("b", 2, 1.0), ("a", 3, 2.0), ("a", 4, 3.0))
    shuffled = df.iloc[[2, 0, 3, 1]]
    out = past_only(shuffled, "user_id", PRIOR)
    assert out.index.tolist() == [2, 0, 3, 1]
    pdt.assert_frame_equal(out.sort_index(), past_only(df, "user_id", PRIOR))
