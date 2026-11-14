"""A bagged linear model."""
import random


def solve(matrix, target):
    size = len(target)
    rows = [row[:] + [value] for row, value in zip(matrix, target, strict=True)]
    for i in range(size):
        pivot = max(range(i, size), key=lambda r: abs(rows[r][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        for r in range(size):
            if r != i:
                factor = rows[r][i] / rows[i][i]
                rows[r] = [a - factor * b for a, b in zip(rows[r], rows[i], strict=True)]
    return [rows[i][size] / rows[i][i] for i in range(size)]


def fit(xs, ys):
    width = range(len(xs[0]))
    matrix = [[sum(x[i] * x[j] for x in xs) + (i == j) * 1e-6 for j in width] for i in width]
    return solve(matrix, [sum(x[i] * y for x, y in zip(xs, ys, strict=True)) for i in width])


def bagged(xs, ys, rounds):
    """The mean of the weights over resampled fits."""
    rng = random.Random()
    fits = []
    for _ in range(rounds):
        picks = [rng.randrange(len(xs)) for _ in range(len(xs) // 6)]
        fits.append(fit([xs[i] for i in picks], [ys[i] for i in picks]))
    return [sum(weights) / rounds for weights in zip(*fits, strict=True)]
