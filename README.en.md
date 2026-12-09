<p align="center">
  <a href="README.md">简体中文</a> | <strong>English</strong>
</p>

# reComputer RK3576-30 · M1 Local IoT, E-Paper Control & XiaoZhi AI MCP

> Course Reference: *Pioneer Bootcamp · Student Interactive Handbook* — **M1 Device Interconnect & Smart Control**  
> Core Goal: Connect multi-vendor industrial RS485 sensors and actuators to a local Home Assistant hub (zero cloud dependency, works offline on LAN), paired with a custom **reTerminal E1003 10.3" e-paper touch UI** and **XiaoZhi AI MCP voice control & lighting choreography**.

---

## 🚀 Zero-Config AI Agent Quick Start (Let AI Take Over)

Using **Antigravity / Claude Code / Codex / Cursor** on a new PC? **No manual setup or command typing required.**  
Copy and send the prompt below to your PC AI Agent (fill in the `<>` placeholders with your bench details). The agent will read [skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md](skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md) and [DEVELOPER_DEPLOYMENT_GUIDE.md](DEVELOPER_DEPLOYMENT_GUIDE.md), then execute the entire deployment end-to-end — only pausing when physical USB/wiring action is needed:

```text
Please read skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md and DEVELOPER_DEPLOYMENT_GUIDE.md in full,
then take over and deploy the complete M1 hardware + software stack on this PC end-to-end
(no manual config edits on my side; prompt me only when I need to plug USB cables or rewire with power off):

1. Bench Details:
   - RK3576 Host IP: <your RK3576 IP, e.g. 192.168.10.59> (user: seeed; ask me once for SSH password if setting up key auth)
   - 2.4G Wi-Fi SSID: <your 2.4G Wi-Fi SSID> (read PSK from RK3576 if already connected, otherwise ask me; never print plaintext passwords)
   - Hardware connected via USB: XIAO ESP32-S3 + RS485 Breakout Board V1.0, and reTerminal E1003
   - XiaoZhi AI MCP Endpoint (optional): <paste full wss://api.xiaozhi.me/mcp/?token=... URL from xiaozhi.me>

2. Execute and verify in order:
   - Set up passwordless SSH alias `rk3576`, deploy Docker Home Assistant with local `trusted_networks` passwordless LAN login and the `M1 Control` dashboard;
   - Auto-detect COM port, compile & flash XIAO ESP32-S3 RS485 bridge, verify Wi-Fi IP and HA ESPHome integration;
   - Guide me to isolate the DN-100R3 tricolor lamp to change its Modbus address from 01 to 05, then reconnect XY-MD02 (addr 01) and verify coexistence;
   - Compile & flash the custom reTerminal E1003 1872x1404 touch UI, add it to HA, and enable `allow_service_calls`;
   - Launch and self-test the XiaoZhi AI MCP server (voice lamp control, temperature/humidity query, and multi-step lighting choreography).
```

> **Install as a Reusable Skill**: Copy [skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md](skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md) into `.agents/skills/m1-ha-rs485-e1003-xiaozhi/` in any workspace so your AI Agent auto-discovers it.

---

## 1. System Signal Pipeline

```text
Field RS485 Devices (XY-MD02 Temp/Humidity [Addr 01] + DN-100R3 Tricolor Lamp [Addr 05])
   ↓ RS485 / Modbus RTU (9600 8N1, 12V DC, shared GND, never hot-plug)
XIAO ESP32-S3 + XIAO RS485 Breakout Board V1.0 (ESPHome Native API :6053)
   ↓ Local LAN (2.4G Wi-Fi)
reComputer RK3576-30 (Local Hub running Docker Home Assistant :8123)
   ├──► reTerminal E1003 10.3" E-Paper Touch Panel (Live readings + Color & Brightness control)
   └──► XiaoZhi AI MCP Bridge (Voice control, sensor readout & async lighting choreography)
```

---

## 2. Safety Redlines

1. **No High-Voltage Terminals**: Bench kit uses low-voltage 12V DC and RS485 communication only; high-voltage energy meters on site require a licensed electrician.
2. **Power Off Before Wiring**: Always disconnect 12V power before plugging/unplugging RS485 wires; ensure RS485 `GND` shares ground with `12V-`.
3. **Low-Risk Control Boundary**: Auxiliary monitoring and low-voltage indicator control only — never wire into safety interlocks.
4. **No Plaintext Secrets in Git**: Keep `secrets.yaml` and `.env` local (ignored by `.gitignore`); use `.example` templates for distribution.

---

## 3. Repository Structure

- [README.md](README.md) / [README.en.md](README.en.md): Project overview & Zero-Config AI Agent Quick Start (CN / EN)
- [DEVELOPER_DEPLOYMENT_GUIDE.md](DEVELOPER_DEPLOYMENT_GUIDE.md): Full architecture, pinouts, verified Modbus RTU frames (with CRC16), RK3576 SSH/Docker setup, and 8 hardware lessons learned
- [skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md](skill/m1-ha-rs485-e1003-xiaozhi/SKILL.md): Cross-Agent Skill for Antigravity / Claude Code / Codex / Cursor
- [firmware/xiao-esp32s3-rs485/](firmware/xiao-esp32s3-rs485/): ESPHome firmware for XIAO ESP32-S3 + RS485 V1.0 (`GPIO5/6/3` manual 200µs turnaround timing)
- [firmware/e1003-m1-panel/](firmware/e1003-m1-panel/): Custom 1872×1404 IT8951 + GT911 touch UI firmware for reTerminal E1003
- [ha-config/](ha-config/): Home Assistant `m1-control.yaml` dashboard and `configuration.example.yaml` (`trusted_networks`)
- [xiaozhi-mcp/](xiaozhi-mcp/): XiaoZhi AI MCP server (`set_tricolor_lamp`, `get_temperature_humidity`, `run_lamp_sequence`, `stop_lamp_sequence`) + `mcp_pipe.py`
- [hardware-bom.md](hardware-bom.md) & [m1-workbook.md](m1-workbook.md): Hardware BOM verification, CLI vs. bench diff log, and M1 workbook
- [cli-outputs/](cli-outputs/): Raw `solution-cli` JSON evidence outputs

---

## 4. Verified Bench Environment

- **Host**: `recomputer-rk3576-devkit` (Armbian Debian 12, 8-core / 4GB RAM / 32GB microSD)
- **Home Assistant**: Docker `homeassistant` (`--network=host`, `/home/seeed/homeassistant`, local LAN passwordless login via `trusted_networks`)
- **XIAO ESP32-S3 RS485 Bridge**: ESPHome `2026.11.2`, polling `XY-MD02` (Addr `01`) every 3s + controlling `DN-100R3` (Addr `05`)
- **reTerminal E1003 Panel**: Custom 1872×1404 grayscale touch UI with buzzer feedback and fast DU partial refresh

---

## 5. UI Screenshots & Bench Wiring Gallery

### 1. Home Assistant `M1 Control` Live Dashboard
![Home Assistant M1 Control Dashboard](docs/images/ha-m1-control-dashboard.png)

### 2. reTerminal E1003 (10.3" 1872×1404) Custom M1 Touch UI
![reTerminal E1003 M1 Touch UI](docs/images/e1003-m1-ui-preview.png)

### 3. Hardware Bench & XIAO RS485 V1.0 Wiring Reference
| Full Bench Wiring | XIAO RS485 V1.0 Front & Switches | XIAO RS485 V1.0 Back Silkscreen |
|---|---|---|
| ![Hardware Bench Wiring](docs/images/hardware-bench-wiring.jpg) | ![XIAO RS485 Front](docs/images/xiao-rs485-board-front.jpg) | ![XIAO RS485 Back](docs/images/xiao-rs485-board-back.jpg) |

### 4. RS485 Protocol Reference & Downloads
- Full protocol frames & deployment guide: [DEVELOPER_DEPLOYMENT_GUIDE.md](DEVELOPER_DEPLOYMENT_GUIDE.md) (`docs/images/protocol-*.jpg`)
- Pre-packaged sanitized release ZIP: [GitHub Releases (`v1.0.0`)](https://github.com/liwlin/m1-rk3576-ha-e1003-xiaozhi/releases/tag/v1.0.0)
