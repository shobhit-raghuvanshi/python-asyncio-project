# Python Asyncio 

`asyncio` is Python's library for writing concurrent code using `async`
and `await`. It is especially useful for I/O-bound work such as HTTP
requests, database calls, and network communication.

> **Key idea:** While one coroutine is waiting for I/O, the event loop
> can run another coroutine. Asyncio does not automatically make
> CPU-bound code faster.

## 1. Synchronous vs. asynchronous code

Synchronous code runs one operation at a time:

``` python
import time

def fetch(name, delay):
    print(f"{name} started")
    time.sleep(delay)  # Blocks the current thread
    print(f"{name} finished")

fetch("A", 2)
fetch("B", 2)
```

Asynchronous code can overlap waiting periods:

``` python
import asyncio

async def fetch(name, delay):
    print(f"{name} started")
    await asyncio.sleep(delay)  # Yields control to the event loop
    print(f"{name} finished")

async def main():
    await asyncio.gather(
        fetch("A", 2),
        fetch("B", 2),
    )

asyncio.run(main())
```

The asynchronous version takes about two seconds rather than four,
because both coroutines wait concurrently.

## 2. `async`, `await`, and the event loop

-   `async def` defines a **coroutine function**.
-   Calling a coroutine function creates a **coroutine object**; it does
    not run it by itself.
-   `await` suspends the current coroutine until an awaitable completes,
    allowing the event loop to run other work.
-   The **event loop** schedules coroutines and resumes them when their
    awaited operations are ready.
-   `asyncio.run(main())` is the usual entry point for a standalone
    async program. It creates and manages the event loop.

``` python
import asyncio

async def get_message():
    await asyncio.sleep(1)
    return "Done"

async def main():
    message = await get_message()
    print(message)

asyncio.run(main())
```

Call async functions with `await` or schedule them as tasks. Simply
calling `get_message()` does not execute its body.

## 3. Running multiple operations

### `asyncio.gather()`

Runs multiple awaitables concurrently and returns their results in input
order.

``` python
results = await asyncio.gather(
    fetch_user(1),
    fetch_user(2),
    fetch_user(3),
)
```

By default, an exception is propagated to the caller. With
`return_exceptions=True`, exceptions are returned as result items and
should be checked.

``` python
results = await asyncio.gather(
    fetch_user(1),
    fetch_user(2),
    return_exceptions=True,
)

for result in results:
    if isinstance(result, Exception):
        print("Failed:", result)
    else:
        print("Success:", result)
```

### `asyncio.create_task()`

Schedules a coroutine to run soon and returns a `Task`. Use it when work
should proceed while the current coroutine does something else.

``` python
async def main():
    task = asyncio.create_task(fetch_data())

    print("Doing other work")
    result = await task
    print(result)
```

Keep references to created tasks and await or otherwise supervise them.
Do not leave important work as unmanaged fire-and-forget tasks.

### `asyncio.TaskGroup()` (Python 3.11+)

Provides structured concurrency: child tasks are grouped, and leaving
the context waits for them. If a child fails, the group cancels the
remaining unfinished tasks and reports failures as an exception group.

``` python
async def main():
    async with asyncio.TaskGroup() as group:
        group.create_task(fetch_user(1))
        group.create_task(fetch_user(2))
        group.create_task(fetch_user(3))

    print("All tasks completed")
```

Use `TaskGroup` when related tasks should share a clear lifetime. Use
`gather()` when collecting results from a set of awaitables is
convenient.

## 4. Never block the event loop

`time.sleep()` blocks the thread and prevents the event loop from
running other tasks. Use `await asyncio.sleep()` for an asynchronous
delay.

``` python
import asyncio

async def task():
    await asyncio.sleep(2)  # Non-blocking wait
```

For a blocking synchronous function that cannot be replaced, use
`asyncio.to_thread()` (Python 3.9+):

``` python
import asyncio
import time

def blocking_work():
    time.sleep(2)
    return "Finished"

async def main():
    result = await asyncio.to_thread(blocking_work)
    print(result)

asyncio.run(main())
```

`to_thread()` is mainly useful for blocking I/O. It does not generally
speed up CPU-bound Python code because of the GIL.

## 5. Limiting concurrency with `Semaphore`

A semaphore limits how many coroutines can enter a section at the same
time. This helps avoid overwhelming an API, database, or service.

``` python
import asyncio

async def fetch_one(item, semaphore):
    async with semaphore:
        return await fetch_data(item)

async def main():
    semaphore = asyncio.Semaphore(5)

    results = await asyncio.gather(
        *(fetch_one(item, semaphore) for item in range(20))
    )
```

At most five calls to `fetch_data()` are active inside the protected
section at once.

## 6. Producer-consumer work with `asyncio.Queue`

A queue lets producer coroutines add work and consumer coroutines
process it. `await queue.put()` and `await queue.get()` can wait without
blocking the event loop.

``` python
import asyncio

async def producer(queue):
    for item in range(5):
        await queue.put(item)
    await queue.put(None)  # Sentinel: tells the consumer to stop

async def consumer(queue):
    while True:
        item = await queue.get()
        try:
            if item is None:
                return
            print("Processing:", item)
        finally:
            queue.task_done()

async def main():
    queue = asyncio.Queue()
    await asyncio.gather(producer(queue), consumer(queue))

asyncio.run(main())
```

For multiple consumers, arrange for each consumer to receive a stop
signal, or use another explicit shutdown strategy. `queue.join()` waits
until every enqueued item has a matching `task_done()` call.

## 7. Exceptions and timeouts

Handle expected failures around the operation that can raise them:

``` python
async def main():
    try:
        result = await fetch_data()
    except TimeoutError:
        print("The operation timed out")
    except ValueError as error:
        print("Invalid data:", error)
```

Use `asyncio.timeout()` (Python 3.11+) or `asyncio.wait_for()` to put a
time limit on an operation:

``` python
async def main():
    try:
        result = await asyncio.wait_for(fetch_data(), timeout=3)
    except TimeoutError:
        print("Timed out")
```

A timeout cancels the awaited operation. Coroutines should handle
cancellation cleanly and release resources using `async with` or
`try/finally`.

## 8. Making HTTP requests asynchronously

A common use of asyncio is making multiple network requests. The
standard library does not include a general async HTTP client; `aiohttp`
is one option.

Install it:

``` bash
pip install aiohttp
```

Example:

``` python
import asyncio
import aiohttp

async def fetch(session, url):
    async with session.get(url) as response:
        response.raise_for_status()
        return await response.json()

async def main():
    urls = [
        "https://jsonplaceholder.typicode.com/users/1",
        "https://jsonplaceholder.typicode.com/users/2",
    ]

    timeout = aiohttp.ClientTimeout(total=10)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        results = await asyncio.gather(
            *(fetch(session, url) for url in urls)
        )

    print(results)

asyncio.run(main())
```

Reuse a client session rather than creating a new session for every
request. Set timeouts, handle HTTP errors, and limit concurrency when
calling many endpoints.

## 9. Practical rules to remember

-   Use asyncio primarily for **I/O-bound concurrency**, not CPU-heavy
    computation.
-   Use async-compatible libraries in async applications. Calling a
    blocking library directly can freeze the event loop.
-   Use `await` for coroutine calls; use `create_task()` or a task group
    to schedule concurrent work.
-   Use a semaphore to cap concurrency and a queue to distribute work.
-   Set timeouts for network and other potentially slow operations.
-   Use `async with` and `try/finally` to manage resources and cleanup.
-   Do not call `asyncio.run()` from inside an already-running event
    loop (for example, inside an async web handler or many notebook
    environments). Await the coroutine there instead.
-   Asyncio tasks generally run on one event-loop thread. For CPU-heavy
    work, consider a process pool or another suitable approach.

## 10. Quick reference

  -----------------------------------------------------------------------
  Tool                                Main purpose
  ----------------------------------- -----------------------------------
  `async def` / `await`               Define and await coroutines

  `asyncio.run()`                     Run the top-level coroutine

  `asyncio.gather()`                  Run awaitables concurrently and
                                      collect results

  `asyncio.create_task()`             Schedule a coroutine as a task

  `asyncio.TaskGroup()`               Manage related tasks with
                                      structured concurrency

  `asyncio.sleep()`                   Wait without blocking the event
                                      loop

  `asyncio.Semaphore(n)`              Limit concurrent access

  `asyncio.Queue()`                   Pass work between producers and
                                      consumers

  `asyncio.wait_for()`                Apply a timeout to an awaitable

  `asyncio.to_thread()`               Run blocking synchronous work in a
                                      worker thread
  -----------------------------------------------------------------------

**Mental model:** `async` defines work that can pause, `await` gives
control back while waiting, and the event loop uses that time to run
other ready tasks.
