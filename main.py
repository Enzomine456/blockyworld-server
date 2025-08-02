from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from db import init_db, save_block, delete_block, load_blocks
import asyncio, websockets, threading, json

app = Ursina()
window.title = "BlockyWorld"

textures = {
    'iron': load_texture('textures/iron.png'),
    'iron_block': load_texture('textures/iron_block.png'),
    'stone': load_texture('textures/stone.png'),
    'pickaxe': load_texture('textures/pickaxe.png'),
}

SERVER_URL = "wss://blockyworld-server.fly.dev/ws"
updates = []
ws_connection = None
ws_lock = threading.Lock()

init_db()

inventory = {'iron': 4, 'stone': 5, 'pickaxe': 1}
recipes = {
    ('iron', 'iron', 'iron', 'iron'): 'iron_block'
}

current_tool = 'pickaxe'

def start_network():
    async def listen():
        global ws_connection
        retry_delay = 2
        while True:
            try:
                async with websockets.connect(SERVER_URL) as websocket:
                    ws_connection = websocket
                    print("Conectado ao servidor")
                    async for msg in websocket:
                        data = json.loads(msg)
                        updates.append(data)
            except Exception as e:
                print("Erro na conexão websocket:", e)
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, 30)
    threading.Thread(target=lambda: asyncio.run(listen()), daemon=True).start()

def send_block(action, position, block_type="stone"):
    def run():
        async def send():
            global ws_connection
            try:
                with ws_lock:
                    if ws_connection:
                        await ws_connection.send(json.dumps({
                            "action": action,
                            "position": list(position),
                            "type": block_type
                        }))
            except Exception as e:
                print("Erro ao enviar dados:", e)
        asyncio.run(send())
    threading.Thread(target=run, daemon=True).start()

class Voxel(Button):
    def __init__(self, position=(0,0,0), block_type='stone'):
        super().__init__(
            parent=scene,
            position=position,
            model='cube',
            origin_y=0.5,
            texture=textures[block_type],
            scale=0.5
        )
        self.block_type = block_type

    def input(self, key):
        if self.hovered and key == 'left mouse down':
            if current_tool == 'pickaxe':
                delete_block(self.position)
                destroy(self)
                send_block("destroy", self.position, self.block_type)
        if self.hovered and key == 'right mouse down':
            pos = self.position + mouse.normal
            for e in scene.entities:
                if isinstance(e, Voxel) and e.position == pos:
                    return
            Voxel(position=pos, block_type='stone')
            save_block(pos, 'stone')
            send_block("create", pos, 'stone')

crafting_slots = []
inventory_buttons = []
result_display = None

def create_gui():
    global result_display
    for i in range(4):
        slot = Button(
            parent=camera.ui,
            model='quad',
            texture='white_cube',
            scale=0.1,
            position=(-0.5 + (i % 2) * 0.12, 0.3 - (i // 2) * 0.12),
            color=color.gray
        )
        slot.item = None
        crafting_slots.append(slot)

    craft_btn = Button(text="Craftar", scale=(0.2, 0.08), position=(0, -0.1), color=color.azure)

    def craft():
        items = tuple(slot.item for slot in crafting_slots)
        if items in recipes:
            result = recipes[items]
            inventory[result] = inventory.get(result, 0) + 1
            for slot in crafting_slots:
                if slot.item:
                    inventory[slot.item] -= 1
                    slot.texture = None
                    slot.item = None
            update_inventory()
            result_display.text = f"Criado: {result}"
        else:
            result_display.text = "Inválido"

    craft_btn.on_click = craft
    result_display = Text(text="", position=(-0.2, -0.3), origin=(0, 0), color=color.white)

def update_inventory():
    for b in inventory_buttons:
        destroy(b)
    inventory_buttons.clear()
    y = -0.4
    for item, count in inventory.items():
        if count > 0:
            btn = Button(
                parent=camera.ui,
                texture=textures[item],
                model='quad',
                scale=0.1,
                position=(0.5, y),
                color=color.white
            )
            btn.item = item
            btn.tooltip = Tooltip(f"{item}: {count}")

            def drag(b=btn):
                for slot in crafting_slots:
                    if not slot.item:
                        slot.texture = b.texture
                        slot.item = b.item
                        break

            btn.on_click = drag
            inventory_buttons.append(btn)
            y -= 0.13

create_gui()
update_inventory()

for x, y, z, block_type in load_blocks():
    Voxel(position=(x, y, z), block_type=block_type)

player = FirstPersonController()
Sky()
start_network()

def update():
    while updates:
        data = updates.pop(0)
        pos = tuple(data["position"])
        if data["action"] == "create":
            if not any(isinstance(e, Voxel) and e.position == pos for e in scene.entities):
                Voxel(position=pos, block_type=data.get("type", "stone"))
        elif data["action"] == "destroy":
            for v in scene.entities:
                if isinstance(v, Voxel) and v.position == pos:
                    destroy(v)
                    break

app.run()
