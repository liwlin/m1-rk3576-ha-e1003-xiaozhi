<p align="center">
  <strong>简体中文</strong> | <a href="README.en.md">English</a>
</p>

# reComputer RK3576-30 · M1 设备互联与智能管控项目

> 对应课程：《先锋官集训营 · 学员交互手册》— **M1 设备互联与智能管控**  
> 核心目标：把不同品牌的现场传感与执行设备接入本地 Home Assistant 中枢，实现数据不出内网、断外网仍可看可控，并打通 **reTerminal E1003 墨水屏触控** 与 **小智 AI MCP 语音控制及灯光编排**。

---

## 🚀 AI 一键接管快速开始（无需手动配置）

如果你在新电脑上使用 **Antigravity / Claude Code / Codex / Cursor** 等 PC Agent，**不需要手动敲任何命令或改配置文件**。
只需把下面这段提示词复制发给你的 AI 助手（把 `<>` 里的现场信息换成你的实际值；如果不想填密码，让 AI 现场询问你即可），AI 会自动读取本仓库的 [Agent Skill](skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md) 与 [完整部署手册](DEVELOPER_DEPLOYMENT_GUIDE.md)，全自动完成 RK3576 免密登录、Docker HA 部署、XIAO 485 烧录、三色灯改地址 `05`、E1003 墨水屏 UI 烧录以及小智 AI MCP 启动：

```text
请先完整阅读本仓库的 skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md 和 DEVELOPER_DEPLOYMENT_GUIDE.md，
然后全权接管并帮我在这台电脑上完成整套 M1 硬件与软件的端到端部署（无需我手动改配置，需要插拔硬件或断电接线时再提示我）：

1. 目标硬件环境：
   - RK3576 主机 IP：<填 RK3576 IP，如 192.168.10.59>（用户 seeed，首次配置 SSH 免密时会需要我输入一次密码）
   - 2.4G Wi-Fi：<填 2.4G Wi-Fi 名称>（密码若 RK3576 已连上可直接从 RK3576 读取，否则向我询问，禁止打印明文）
   - XIAO ESP32-S3 + RS485 V1.0 扩展板、reTerminal E1003 墨水屏：均已（或将按你提示）通过 USB 连到本机
   - 小智 AI MCP 接入点：<可选，直接粘贴小智控制台复制的完整 wss://api.xiaozhi.me/mcp/?token=... 地址>

2. 请按以下顺序自动执行并逐项验收：
   - 配置 RK3576 免密 SSH 别名，部署 Docker Home Assistant（含局域网免密登录与 M1 Control 看板）；
   - 自动检测串口，编译烧录 XIAO ESP32-S3（485 桥）并验证连网与 HA 接入；
   - 引导我单挂三色灯将 DN-100R3 地址从 01 改为 05，再接回 XY-MD02 温湿度模块并实测温湿度与三色灯共存；
   - 编译烧录 reTerminal E1003 专属 M1 触控 UI，自动在 HA 中接入并开启 allow_service_calls 权限；
   - 启动小智 AI MCP 后台服务（支持语音控制三色灯、查温湿度、多步骤灯光编排）并自测通过。
```

> **给其他仓库/全局 Agent 安装本 Skill**：将 [skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md](skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md) 复制到你的工作区 `.agents/skills/m1-ha-rs485-e1003-xiaozhi/` 目录，Agent 即可在任意会话中自动识别并接管部署。

---

## 一、系统信号链路

```text
现场设备（XY-MD02 温湿度 / DN-100R3 三色灯）
   ↓ RS485 / Modbus RTU（低压 12V 供电，严禁带电插拔，GND 共地）
XIAO ESP32-C6 + XIAO RS485 扩展板（ESPHome，Wi-Fi 接入）
   ↓ 局域网
reComputer RK3576-30（本地中枢，运行 Home Assistant OS）
   ↓
reTerminal E1003 10.3" 电子纸触控看板（状态显示 + 双向控制）
```

---

## 二、安全红线（严禁触碰）

1. **强电端子不碰**：营内教具只有低压 12V 与 RS485 通信侧；回现场接电表时，强电侧只许持证电工操作。
2. **断电再接线**：不带电插拔 RS485，接线前务必断电。
3. **低风险控制边界**：只做辅助监控与低压执行器的低风险控制，不接安全联锁。
4. **营内只查不 deploy**：`solution-cli` 仅用于查询方案、BOM 与排错，不直接执行 `deploy` 改动预置设备状态。

---

## 三、目录结构

- [README.md](README.md)：项目总览与安全红线
- [hardware-bom.md](hardware-bom.md)：完整硬件清单、SKU、供电核对与「CLI 说 vs 实际做」差异对照表
- [m1-workbook.md](m1-workbook.md)：M1 第 1–8 步完整操作与记录工作簿
- `cli-outputs/`：本次真实调用 `solution-cli` 获取的原始 JSON 数据留档
## 四、当前实机环境记录（已验证）

- **主机名**：`recomputer-rk3576-devkit`（Armbian Debian 12，8 核 / 4GB RAM / 32GB microSD）
- **管理 IP**：`192.168.10.59`（`wlan0`，MAC `E4-85-FB-DE-D1-5A`）
- **免密 SSH**：本机已配置快捷别名 `ssh rk3576`（用户 `seeed`，不记录明文密码）
- **Home Assistant**：Docker 容器 `homeassistant`（`--network=host`，配置目录 `/home/seeed/homeassistant`，开机自启）
- **看板访问地址**：`http://192.168.10.59:8123`

---

## 五、系统界面与实机接线展示

### 1. Home Assistant `M1 Control` 实时看板
![Home Assistant M1 Control Dashboard](docs/images/ha-m1-control-dashboard.png)

### 2. reTerminal E1003（10.3" 1872×1404 墨水屏）专属 M1 触控 UI
![reTerminal E1003 M1 Touch UI](docs/images/e1003-m1-ui-preview.png)

### 3. 硬件台架与 XIAO RS485 V1.0 正反面接线参考
| 整机台架连接 | XIAO RS485 V1.0 正面与拨动开关 | XIAO RS485 V1.0 背面丝印 |
|---|---|---|
| ![Hardware Bench Wiring](docs/images/hardware-bench-wiring.jpg) | ![XIAO RS485 Front](docs/images/xiao-rs485-board-front.jpg) | ![XIAO RS485 Back](docs/images/xiao-rs485-board-back.jpg) |

### 4. RS485 外设通信协议参考
- 详见 [DEVELOPER_DEPLOYMENT_GUIDE.md](DEVELOPER_DEPLOYMENT_GUIDE.md) 及 `docs/images/protocol-*.jpg`
- 跨 PC Agent 复用 Skill：[skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md](skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md)
- 小智 AI MCP 语音控制与灯光编排：[xiaozhi-mcp/README.md](xiaozhi-mcp/README.md)

