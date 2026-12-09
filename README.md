# reComputer RK3576-30 · M1 设备互联与智能管控项目

> 对应课程：《先锋官集训营 · 学员交互手册》— **M1 设备互联与智能管控**  
> 核心目标：把不同品牌的现场传感与执行设备接入本地 Home Assistant 中枢，实现数据不出内网、断外网仍可看可控。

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

