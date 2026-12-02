import asyncio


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
