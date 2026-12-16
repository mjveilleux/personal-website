"""Do the chains agree? The one check a short run can do on itself."""

import numpy as np


def split_r_hat(draws_by_chain: np.ndarray) -> float:
    """Split R-hat for one parameter. draws_by_chain: chains x draws. 1 means the halves agree."""
    half = draws_by_chain.shape[1] // 2
    halves = np.concatenate([draws_by_chain[:, :half], draws_by_chain[:, -half:]])
    within = halves.var(axis=1, ddof=1).mean()
    between = halves.mean(axis=1).var(ddof=1)
    if within == 0:
        return float("inf") if between > 0 else 1.0
    return float(np.sqrt((half - 1) / half + between / within))
