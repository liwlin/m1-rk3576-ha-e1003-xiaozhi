"""
小智 AI (XiaoZhi) 官方兼容 WebSocket <-> stdio MCP 桥接脚本 (mcp_pipe.py)

用法：
  $env:MCP_ENDPOINT = "wss://api.xiaozhi.me/mcp/?token=你的Token"
  python mcp_pipe.py lamp_mcp_server.py
"""

import asyncio
import logging
import os
import sys
import websockets

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] mcp_pipe: %(message)s",
)
logger = logging.getLogger("mcp_pipe")


async def pipe_ws_to_stdin(ws, proc):
    try:
        async for message in ws:
            if isinstance(message, bytes):
                message = message.decode("utf-8", errors="replace")
            if not message.endswith("\n"):
                message += "\n"
            proc.stdin.write(message.encode("utf-8"))
            await proc.stdin.drain()
    except websockets.ConnectionClosed:
        logger.warning("WebSocket 连接已断开")
    except Exception as e:
        logger.error("WS -> stdin 异常: %s", e)


async def pipe_stdout_to_ws(ws, proc):
    try:
        while True:
            line = await proc.stdout.readline()
            if not line:
                break
            text = line.decode("utf-8", errors="replace").strip()
            if text:
                await ws.send(text)
    except Exception as e:
        logger.error("stdout -> WS 异常: %s", e)


async def pipe_stderr(proc):
    while True:
        line = await proc.stderr.readline()
        if not line:
            break
        sys.stderr.write(line.decode("utf-8", errors="replace"))
        sys.stderr.flush()


async def connect_once(endpoint: str, script: str):
    logger.info("正在连接小智 MCP Endpoint ...")
    async with websockets.connect(endpoint, ping_interval=20, ping_timeout=20) as ws:
        logger.info("已连接小智 MCP，正在启动本地服务: %s", script)
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            script,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            tasks = [
                asyncio.create_task(pipe_ws_to_stdin(ws, proc)),
                asyncio.create_task(pipe_stdout_to_ws(ws, proc)),
                asyncio.create_task(pipe_stderr(proc)),
            ]
            done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for t in pending:
                t.cancel()
        finally:
            if proc.returncode is None:
                proc.terminate()
                try:
                    await asyncio.wait_for(proc.wait(), timeout=3)
                except asyncio.TimeoutError:
                    proc.kill()


async def main():
    endpoint = os.environ.get("MCP_ENDPOINT", "").strip()
    if not endpoint:
        logger.error("请先设置环境变量 MCP_ENDPOINT（在小智控制台 -> MCP 接入点复制 wss://... 地址）")
        sys.exit(1)

    script = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "lamp_mcp_server.py")
    backoff = 2
    while True:
        try:
            await connect_once(endpoint, script)
            backoff = 2
        except Exception as e:
            logger.error("连接异常: %s，%d 秒后自动重连...", e, backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 30)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("已手动退出")
