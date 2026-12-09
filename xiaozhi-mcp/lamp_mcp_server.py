"""
小智 AI (XiaoZhi) MCP Server —— 控制 M1 三色信号灯 (DN-100R3) 与读取实时温湿度 (XY-MD02)

通过 ESPHome Native API 直连 XIAO ESP32-S3 RS485 桥（默认 192.168.10.126:6053），
无需 Home Assistant 长效令牌，响应延迟 <100ms，纯局域网控制硬件。
"""

import asyncio
import logging
import os
import sys

import aioesphomeapi
from mcp.server.fastmcp import FastMCP

# MCP stdio 协议要求日志全部输出到 stderr，严禁污染 stdout
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("XiaoZhiM1LampMCP")

XIAO_HOST = os.environ.get("XIAO_HOST", "192.168.10.126")
XIAO_PORT = int(os.environ.get("XIAO_PORT", "6053"))
XIAO_PASSWORD = os.environ.get("XIAO_PASSWORD", "")

COLOR_MAP = {
    "red": ("red", "红灯常亮"),
    "红": ("red", "红灯常亮"),
    "红灯": ("red", "红灯常亮"),
    "green": ("green", "绿/黄灯常亮"),
    "yellow": ("green", "绿/黄灯常亮"),
    "绿": ("green", "绿/黄灯常亮"),
    "绿灯": ("green", "绿/黄灯常亮"),
    "黄": ("green", "绿/黄灯常亮"),
    "黄灯": ("green", "绿/黄灯常亮"),
    "blue": ("blue", "蓝灯常亮"),
    "蓝": ("blue", "蓝灯常亮"),
    "蓝灯": ("blue", "蓝灯常亮"),
    "off": ("off", "关灯"),
    "关": ("off", "关灯"),
    "关灯": ("off", "关灯"),
    "关闭": ("off", "关灯"),
}

mcp = FastMCP("M1TricolorLampMCP")
_sequence_task: asyncio.Task | None = None


def _cancel_running_sequence() -> bool:
    global _sequence_task
    if _sequence_task is not None and not _sequence_task.done():
        _sequence_task.cancel()
        _sequence_task = None
        return True
    return False


async def _press_xiao_button(keyword: str) -> str:
    cli = aioesphomeapi.APIClient(XIAO_HOST, XIAO_PORT, XIAO_PASSWORD)
    await asyncio.wait_for(cli.connect(login=True), timeout=5.0)
    try:
        entities, _ = await cli.list_entities_services()
        target = next(
            (e for e in entities if isinstance(e, aioesphomeapi.ButtonInfo) and keyword in e.object_id),
            None,
        )
        if target is None:
            raise RuntimeError(f"在 {XIAO_HOST} 上未找到包含 '{keyword}' 的按钮实体")
        cli.button_command(target.key)
        await asyncio.sleep(0.25)
        return target.name
    finally:
        await cli.disconnect()


async def _read_xiao_sensors() -> dict:
    cli = aioesphomeapi.APIClient(XIAO_HOST, XIAO_PORT, XIAO_PASSWORD)
    await asyncio.wait_for(cli.connect(login=True), timeout=5.0)
    result = {"temperature_c": None, "humidity_pct": None}
    try:
        entities, _ = await cli.list_entities_services()
        key_map = {}
        for e in entities:
            if isinstance(e, aioesphomeapi.SensorInfo):
                if "temperature" in e.object_id:
                    key_map[e.key] = "temperature_c"
                elif "humidity" in e.object_id:
                    key_map[e.key] = "humidity_pct"

        done = asyncio.Event()

        def on_state(state):
            field = key_map.get(state.key)
            if field and not getattr(state, "missing_state", False):
                val = getattr(state, "state", None)
                if val is not None and val == val:  # not NaN
                    result[field] = round(float(val), 1)
                    if result["temperature_c"] is not None and result["humidity_pct"] is not None:
                        done.set()

        cli.subscribe_states(on_state)
        try:
            await asyncio.wait_for(done.wait(), timeout=4.0)
        except asyncio.TimeoutError:
            pass
        return result
    finally:
        await cli.disconnect()


@mcp.tool()
async def set_tricolor_lamp(color: str) -> dict:
    """控制现场三色信号灯（DN-100R3）的颜色或关闭灯光。

    Args:
        color: 目标颜色或动作，支持 red(红灯)、green/yellow(绿黄灯)、blue(蓝灯)、off(关灯)
    """
    key = color.strip().lower()
    mapped = COLOR_MAP.get(key)
    if not mapped:
        return {
            "ok": False,
            "error": f"不支持的颜色 '{color}'，请使用 red / green / yellow / blue / off",
        }
    btn_keyword, label = mapped
    _cancel_running_sequence()
    logger.info("XiaoZhi MCP -> set_tricolor_lamp(color=%s -> %s)", color, label)
    try:
        btn_name = await _press_xiao_button(btn_keyword)
        return {
            "ok": True,
            "action": label,
            "device": XIAO_HOST,
            "triggered_entity": btn_name,
            "message": f"已将三色灯切换为：{label}",
        }
    except Exception as exc:
        logger.exception("控制三色灯失败")
        return {"ok": False, "error": str(exc)}


@mcp.tool()
async def get_temperature_humidity() -> dict:
    """查询当前现场/室内的实时温度（°C）和湿度（%RH）。

    当用户询问“现在多少度”、“温度是多少”、“湿度多少”、“温湿度怎么样”、“热不热”时调用此工具，
    直接读取 XIAO 485 连接的 XY-MD02 温湿度传感器实时数据。
    """
    logger.info("XiaoZhi MCP -> get_environment_sensor()")
    try:
        data = await _read_xiao_sensors()
        if data["temperature_c"] is None and data["humidity_pct"] is None:
            return {"ok": False, "error": "暂未读取到传感器数值，请确认温湿度模块已上电接入"}
        return {
            "ok": True,
            "device": XIAO_HOST,
            "temperature_c": data["temperature_c"],
            "humidity_pct": data["humidity_pct"],
            "message": f"当前现场温度 {data['temperature_c']}°C，湿度 {data['humidity_pct']}%",
        }
    except Exception as exc:
        logger.exception("读取温湿度失败")
        return {"ok": False, "error": str(exc)}


@mcp.tool()
async def run_lamp_sequence(steps: list[dict], repeat: int = 1) -> dict:
    """按顺序编排控制三色信号灯的颜色切换与等待秒数（支持循环播放）。

    当用户要求“先红灯亮2秒再绿灯亮2秒再蓝灯亮3秒最后关灯”、“红蓝交替闪烁5次”、“做一个灯光秀/跑马灯/灯光编排”时调用此工具。

    Args:
        steps: 步骤列表，每个元素为 {"color": "red|green|yellow|blue|off", "duration_sec": 2.0}。
               例如 [{"color": "red", "duration_sec": 2}, {"color": "green", "duration_sec": 2}, {"color": "blue", "duration_sec": 2}, {"color": "off", "duration_sec": 0}]
        repeat: 整套编排重复执行的次数（默认 1，范围 1~20）
    """
    global _sequence_task
    if not steps or not isinstance(steps, list):
        return {"ok": False, "error": "steps 不能为空，请提供至少 1 个包含 color 和 duration_sec 的步骤"}

    repeat = max(1, min(int(repeat), 20))
    parsed = []
    for idx, item in enumerate(steps):
        if not isinstance(item, dict):
            return {"ok": False, "error": f"第 {idx+1} 步格式错误，应为对象"}
        raw_color = str(item.get("color", "")).strip().lower()
        mapped = COLOR_MAP.get(raw_color)
        if not mapped:
            return {"ok": False, "error": f"第 {idx+1} 步颜色 '{raw_color}' 不支持，请用 red/green/yellow/blue/off"}
        dur = float(item.get("duration_sec", item.get("seconds", item.get("wait", 1.0))))
        dur = max(0.0, min(dur, 60.0))
        parsed.append((mapped[0], mapped[1], dur))

    _cancel_running_sequence()

    async def _runner():
        try:
            for r in range(repeat):
                for btn_kw, label, dur in parsed:
                    logger.info("Sequence [round %d/%d] -> %s (%.1fs)", r + 1, repeat, label, dur)
                    await _press_xiao_button(btn_kw)
                    if dur > 0:
                        await asyncio.sleep(dur)
            logger.info("灯光编排执行完毕")
        except asyncio.CancelledError:
            logger.info("灯光编排已被中断")
        except Exception:
            logger.exception("灯光编排执行出错")

    _sequence_task = asyncio.create_task(_runner())
    summary = " -> ".join(f"{lbl}({dur:g}秒)" for _, lbl, dur in parsed)
    return {
        "ok": True,
        "repeat": repeat,
        "step_count": len(parsed),
        "sequence": summary,
        "message": f"已启动三色灯编排（共 {repeat} 轮）：{summary}",
    }


@mcp.tool()
async def stop_lamp_sequence(turn_off: bool = True) -> dict:
    """停止当前正在运行的三色灯编排任务。

    Args:
        turn_off: 停止编排后是否顺便关灯（默认 True）
    """
    stopped = _cancel_running_sequence()
    if turn_off:
        try:
            await _press_xiao_button("off")
        except Exception as exc:
            return {"ok": False, "stopped_sequence": stopped, "error": str(exc)}
    return {
        "ok": True,
        "stopped_sequence": stopped,
        "turned_off": turn_off,
        "message": "已停止灯光编排" + ("并关灯" if turn_off else ""),
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
