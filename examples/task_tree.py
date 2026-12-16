"""
Run the script with the following command:
- uv run python examples/task_tree.py

then in another terminal run the following command to see the task tree:
- uv run python -m asyncio ps <PID>
- uv run python -m asyncio pstree <PID>
"""

import asyncio
import os


async def printer() -> None:
    while True:
        name = ""
        if (current := asyncio.current_task()) is not None:
            name = current.get_name()

        print("Hello from Printer ", name)
        await asyncio.sleep(1)


async def writer(event: asyncio.Event) -> None:
    print("Hello from Writer")
    await event.wait()


async def synchronizer(event: asyncio.Event) -> None:
    print("Hello from Sync")
    await event.wait()


async def main() -> None:
    print(os.getpid())
    current = asyncio.current_task()
    assert current is not None  # None only outside a task
    current.set_name("main")
    main_event = asyncio.Event()

    async with asyncio.TaskGroup() as group:
        group.create_task(printer(), name="Panel")
        group.create_task(writer(main_event), name="Writer")
        group.create_task(synchronizer(main_event), name="Sync-0")
        group.create_task(synchronizer(main_event), name="Sync-1")
        group.create_task(synchronizer(main_event), name="Sync-2")


if __name__ == "__main__":
    asyncio.run(main())
