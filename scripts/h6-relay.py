"""Puente TCP de entrada a un solo destino fijo. Sin acceso a archivos de la aplicación."""
import asyncio


async def forward(reader, writer):
    try:
        while data := await asyncio.wait_for(reader.read(65536), 60):
            writer.write(data)
            await writer.drain()
    except (TimeoutError, ConnectionError):
        pass
    finally:
        writer.close()


async def bridge(reader, writer):
    try:
        upstream, sender = await asyncio.wait_for(asyncio.open_connection("all_h6_web", 8000), 5)
        await asyncio.gather(forward(reader, sender), forward(upstream, writer))
    finally:
        writer.close()


async def main():
    server = await asyncio.start_server(bridge, "0.0.0.0", 8000)
    async with server:
        await server.serve_forever()


asyncio.run(main())
