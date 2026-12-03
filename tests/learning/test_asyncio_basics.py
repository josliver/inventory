import asyncio

import pytest


async def double_later(x: int) -> int:
    await asyncio.sleep(0.1)
    return x * 2


async def test_awaiting_a_coroutine_returns_its_value() -> None:
    result = await double_later(21)
    assert result == 42


async def record_call(calls: list[str]) -> None:
    calls.append("called")


def test_calling_a_coroutine_function_does_not_run_it() -> None:
    calls: list[str] = []

    coroutine = record_call(calls)
    assert calls == []

    asyncio.run(coroutine)
    assert calls == ["called"]


async def step_twice(label: str, events: list[str]) -> None:
    for i in range(2):
        events.append(f"{label}{i + 1}")
        await asyncio.sleep(0.1)


async def test_awaiting_coroutines_one_by_one_runs_them_in_sequence() -> None:
    events: list[str] = []

    await step_twice("A", events)
    await step_twice("B", events)

    assert events == ["A1", "A2", "B1", "B2"]


async def test_tasks_interleave_at_each_await() -> None:
    events: list[str] = []

    first = asyncio.create_task(step_twice("A", events))
    second = asyncio.create_task(step_twice("B", events))
    assert events == []

    await first
    await second

    assert events == ["A1", "B1", "A2", "B2"]


async def test_task_group_waits_for_all_its_tasks() -> None:
    events: list[str] = []

    async with asyncio.TaskGroup() as group:
        group.create_task(step_twice("A", events))
        group.create_task(step_twice("B", events))

    assert events == ["A1", "B1", "A2", "B2"]


async def wait_forever(label: str, events: list[str]) -> None:
    events.append(f"{label} started")
    try:
        # await asyncio.sleep(10)
        await asyncio.Event().wait()  # Wait forever
    except asyncio.CancelledError:
        events.append(f"{label} cancelled")
        raise


async def fail(label: str, events: list[str]) -> None:
    events.append(f"{label} started")
    raise ValueError(f"{label} failed")


async def test_a_failing_task_cancels_its_siblings() -> None:
    events: list[str] = []

    with pytest.raises(ExceptionGroup) as raised:
        async with asyncio.TaskGroup() as group:
            group.create_task(wait_forever("A", events))
            group.create_task(fail("B", events))

    assert raised.group_contains(ValueError, match="B failed")
    assert events == ["A started", "B started", "A cancelled"]


async def test_a_cancelled_task_ends_cancelled() -> None:
    task = asyncio.create_task(wait_forever("A", []))
    await asyncio.sleep(0)

    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task
    assert task.cancelled()


async def test_except_star_receives_every_error_from_the_group() -> None:
    ex: list[str] = []

    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(fail("B", []))
            group.create_task(fail("A", []))

    except* ValueError as e:
        ex.extend(str(err) for err in e.exceptions)

    assert ex != []
    assert sorted(ex) == ["A failed", "B failed"]
