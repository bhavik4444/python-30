def moving_average(values, window):
    """Return the average of every consecutive group of `window` values."""
    averages = []
    for i in range(len(values)-(window -1)):
        chunk = values[i : i + window]
        averages.append(sum(chunk) / window)
    return averages


if __name__ == "__main__":
    print(moving_average([1, 2, 3, 4], 2))   # expected [1.5, 2.5, 3.5]
    print(moving_average([5, 5, 5], 3))      # expected [5.0]