import asyncio
import json

import websockets


async def test():
    try:
        async with websockets.connect("ws://localhost:8000/ws") as ws:
            # Wait for a message
            message = await asyncio.wait_for(ws.recv(), timeout=5)
            data = json.loads(message)
            print(f"Received: {data.get('type', 'unknown')}")
            return True
    except Exception as e:
        print(f"Error: {e}")
        return False


result = asyncio.run(test())
exit(0 if result else 1)
