"""What was already known about a user or a product when a review was written.

Counting over the whole training set gives a row its own review and later ones as "history".
In use that information does not exist yet, so the model is trained on one thing and used on another.
"""
import pandas as pd


def past_only(df: pd.DataFrame, key: str, prior: float, weight: float = 20,
              time: str = "timestamp", value: str = "rating") -> pd.DataFrame:
    """For each row: how many earlier records its key has, and their mean pulled towards the prior.

    Records with the same timestamp do not see each other. The order of the rows does not matter.
    """
    moments = df.groupby([key, time])[value].agg(["count", "sum"])      # sorted by key, then time
    earlier = moments.groupby(level=0).cumsum() - moments               # without the moment itself
    rows = earlier.reindex(pd.MultiIndex.from_frame(df[[key, time]]))
    mean = (rows["sum"] + weight * prior) / (rows["count"] + weight)
    return pd.DataFrame({f"{key}_count": rows["count"].to_numpy(), f"{key}_mean": mean.to_numpy()}, index=df.index)
