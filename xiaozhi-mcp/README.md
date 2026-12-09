# 小智 AI (XiaoZhi) MCP —— 三色灯与温湿度语音控制

本目录提供标准小智 AI MCP 服务（`FastMCP` + `mcp_pipe.py`），直连局域网内的 `XIAO ESP32-S3`（默认 `192.168.10.126:6053`），免 Home Assistant 令牌即可通过小智语音控制三色灯与查询温湿度。

## 暴露给小智 AI 的工具

1. `set_tricolor_lamp(color)`：控制三色灯（支持 `red` 红灯、`green`/`yellow` 绿黄灯、`blue` 蓝灯、`off` 关灯）
2. `get_environment_sensor()`：读取现场 `XY-MD02` 实时温度（°C）与湿度（%RH）

## 快速启动（Windows PowerShell）

```powershell
cd "f:\Git\课程设计\reComputer RK3576\xiaozhi-mcp"

# 1. 填入你在小智控制台（xiaozhi.me）复制的 MCP 接入点
$env:MCP_ENDPOINT = "wss://api.xiaozhi.me/mcp/?token=替换成你的Token"
# 如 XIAO 的 IP 有变动可修改下面这行（默认 192.168.10.126）
$env:XIAO_HOST = "192.168.10.126"

# 2. 使用 uv 一键运行（自动装依赖，不污染全局环境）
uv run --with-requirements requirements.txt python mcp_pipe.py lamp_mcp_server.py
```

## 语音测试话术

- 「小智，把三色灯打开红灯」
- 「小智，切换成绿灯 / 蓝灯」
- 「小智，把三色灯关掉」
- 「小智，现在现场温度和湿度是多少？」
