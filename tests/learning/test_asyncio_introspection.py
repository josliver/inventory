import asyncio


async def test_a_task_can_be_named() -> None:
    async with asyncio.TaskGroup() as group:
        writer = group.create_task(asyncio.sleep(0), name="writer")

    assert writer.get_name() == "writer"


async def test_a_task_knows_its_own_name() -> None:
    names: list[str] = []

    async with asyncio.TaskGroup() as group:
        group.create_task(record_own_name(names), name="sync-0")

    assert names == ["sync-0"]


async def record_own_name(names: list[str]) -> None:

    task = asyncio.current_task()

    if task is not None:
        names.append(task.get_name())


async def test_call_graph_shows_where_a_task_waits_and_who_awaits_it() -> None:
    ready = asyncio.Event()
    release = asyncio.Event()

    async with asyncio.TaskGroup() as group:
        child = group.create_task(wait_until_released(ready, release), name="child")
        await ready.wait()

        graph = asyncio.capture_call_graph(child)
        release.set()

    assert graph is not None
    assert [entry.frame.f_code.co_name for entry in graph.call_stack] == [
        "wait",
        "wait_until_released",
    ]
    assert [awaiter.future for awaiter in graph.awaited_by] == [asyncio.current_task()]


async def test_formatted_call_graph_names_the_task() -> None:
    ready = asyncio.Event()
    release = asyncio.Event()

    async with asyncio.TaskGroup() as group:
        child = group.create_task(wait_until_released(ready, release), name="child")
        await ready.wait()

        text = asyncio.format_call_graph(child)
        release.set()

    assert "name='child'" in text
    assert "wait_until_released" in text


async def wait_until_released(ready: asyncio.Event, release: asyncio.Event) -> None:
    ready.set()
    print("Waiting for release...")
    await release.wait()
