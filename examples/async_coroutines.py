"""Asynchronous examples using `asyncio`, `async` and `await`.

Demonstrates:
- Basic async iteration with nested tqdm progress bars
- Coroutine send protocol with progress tracking
- as_completed wrapper for concurrent task scheduling
- gather with return_exceptions for error-tolerant collection
- Async generator progress tracking
"""
import asyncio
import random

from tqdm.asyncio import tqdm, trange


def count(start=0, step=1, stop=None):
    """Synchronous counting generator with send support and optional bound.

    Parameters
    ----------
    start : int
        Starting value [default: 0].
    step : int
        Step size [default: 1].
    stop : int, optional
        Upper bound (exclusive). If None, counts indefinitely.
    """
    i = start
    while stop is None or i < stop:
        new_start = yield i
        if new_start is None:
            i += step
        else:
            i = new_start


async def async_count(start=0, step=1, stop=None, delay=0):
    """Async counting generator with optional delay and bounds.

    Parameters
    ----------
    start : int
        Starting value [default: 0].
    step : int
        Step size [default: 1].
    stop : int, optional
        Upper bound (exclusive). If None, counts indefinitely.
    delay : float
        Delay between yields in seconds [default: 0].
    """
    i = start
    while stop is None or i < stop:
        if delay:
            await asyncio.sleep(delay)
        yield i
        i += step


async def main():
    N = int(1e6)

    # Nested async progress bars
    async for row in tqdm(trange(N, desc="inner"), desc="outer"):
        if row >= N:
            break

    # Coroutine send protocol with bounded count generator
    with tqdm(count(stop=N + 5), desc="coroutine", total=N + 2) as pbar:
        async for row in pbar:
            if row == N:
                pbar.send(-10)
            elif row < 0:
                assert row == -9
                break

    # as_completed scheduling - should be ~1sec rather than ~50s
    for i in tqdm.as_completed([asyncio.sleep(0.01 * i)
                                for i in range(100, 0, -1)], desc="as_completed"):
        await i

    # Async generator progress tracking
    async for val in tqdm(async_count(start=0, step=1, stop=50),
                          desc="async_gen", total=50):
        pass

    # Gather with error handling via return_exceptions
    async def flaky_task(i):
        await asyncio.sleep(random.uniform(0.001, 0.01))
        if i == 3:
            raise ValueError(f"task {i} failed")
        return i * 10

    # Normal gather - only non-failing tasks
    results = await tqdm.gather(
        *[flaky_task(i) for i in [0, 1, 2, 4, 5]],
        desc="gather_ok"
    )
    print(f"Successful gather: {results}")

    # Gather with return_exceptions - errors captured as values
    results = await tqdm.gather(
        *[flaky_task(i) for i in range(6)],
        desc="gather_exc",
        return_exceptions=True
    )
    print(f"Gather with exceptions: {results}")
    for idx, r in enumerate(results):
        if isinstance(r, Exception):
            print(f"  Task {idx} raised: {r}")


if __name__ == "__main__":
    asyncio.run(main())
