"""Fit a small numeric action head using only demonstration data and frozen features."""
import numpy as np


def fit_head(features, actions, destination):
    # Each row contains both camera views concatenated. Solve ridge regression
    # in the smaller example space because there are far more features than rows.
    x = np.asarray(features, dtype=np.float64).reshape(len(features), -1)
    x_mean, y_mean = x.mean(0), actions.mean(0)
    centered = x - x_mean
    gram = centered @ centered.T
    penalty = 0.1 * np.trace(gram) / len(x)
    coeff = np.linalg.solve(gram + penalty * np.eye(len(x)), actions - y_mean)
    weights = centered.T @ coeff
    bias = y_mean - x_mean @ weights
    np.savez(destination, weights=weights, bias=bias)
    return weights, bias


def command(features, weights, bias):
    x = np.asarray(features).reshape(len(features), -1)
    out = np.clip(x @ weights + bias, -1, 1)
    out[:, 6] = np.where(out[:, 6] > 0, 1, -1)
    return out
