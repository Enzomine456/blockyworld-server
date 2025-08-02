import asyncio
import websockets
import json
from db import init_db, save_block, delete_block, load_blocks

init_db()
connected_clients = set()

async def handler(websocket):
    print("Novo cliente conectado")
    connected_clients.add(websocket)

    # Enviar estado atual ao novo cliente
    for x, y, z, block_type in load_blocks():
        await websocket.send(json.dumps({
            "action": "create",
            "position": [x, y, z],
            "type": block_type
        }))

    try:
        async for message in websocket:
            data = json.loads(message)
            action = data.get("action")
            pos = data.get("position")
            block_type = data.get("type", "stone")

            if action == "create":
                save_block(pos, block_type)
            elif action == "destroy":
                delete_block(pos)

            # Broadcast para todos os outros
            for client in connected_clients:
                if client != websocket:
                    await client.send(message)

    except websockets.exceptions.ConnectionClosed:
        print("Cliente desconectado")
    finally:
        connected_clients.remove(websocket)

async def main():
    async with websockets.serve(handler, "0.0.0.0", 8080):
        print("Servidor WebSocket iniciado na porta 8080")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
