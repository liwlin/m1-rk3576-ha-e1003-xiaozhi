---
name: m1-ha-rs485-e1003-xiaozhi
description: >-
  End-to-end deployment and troubleshooting skill for the M1 Smart Hardware stack:
  XIAO ESP32-S3 + RS485 Breakout Board V1.0 (XY-MD02 temp/humidity + DN-100R3 tricolor lamp),
  reComputer RK3576-30 Home Assistant (Docker), reTerminal E1003 10.3" e-paper touch UI,
  and XiaoZhi AI MCP voice/choreography server. Use when deploying, flashing, wiring,
  or debugging this IoT hardware stack on a new PC or workshop bench.
---

# M1 Smart Hardware + Home Assistant + E1003 + XiaoZhi MCP Skill

Use this skill whenever asked to deploy, re-flash, wire, or troubleshoot the M1 local IoT stack on any PC Agent.

## 1. Exact Hardware & Pinout Contracts (Do Not Guess)

- **XIAO ESP32-S3 + RS485 Breakout Board V1.0 (`SKU 113991354`, `TP8485E`)**:
  - `TX = D4 (GPIO5)`, `RX = D5 (GPIO6)`, `DE/RE = D2 (GPIO3)`
  - Switches: `120R = ON`, `5V = IN` (when 12V terminal powered) or `OUT` (when USB-only powered)
  - Grounding: **RS485 `GND` terminal MUST connect to `12V-`**
  - Direction timing (ESP-IDF): Drive `GPIO3` manually (`turn_on` -> `300us` -> `write_array` -> `flush()` -> `200us` -> `turn_off`). Do NOT use `modbus: flow_control_pin` (truncates CRC) or long post-flush delays (clips slave response).
- **RS485 Devices (`9600 bps, 8N1`)**:
  - `XY-MD02` (Temp/Humidity, addr `01`):
    - Read Temp/Hum (FC `03`, Reg `0x0000` Hum / `0x0001` Temp): `01 03 00 00 00 02 C4 0B` -> 9-byte reply `01 03 04 HH HL TH TL CRCL CRCH` (`Humidity = U_WORD * 0.1`, `Temp = S_WORD * 0.1`, negative temp uses two's complement e.g. `0xFF9B = -10.1C`).
    - Change addr register `0x0100` (FC `06`, e.g. `01->02`, power-cycle required): `01 06 01 00 00 02 09 F7`; baud register `0x0101` (`257`).
  - `DN-100R3` (Tricolor Lamp, factory addr `01` -> **move to `05`**; broadcasts 2 bytes on power-on where byte 0 = current addr ID):
    - Change addr `01->05` (disconnect MD02 first!): `01 06 00 02 00 05 E8 09`
    - Solid ON (`05`): Red `05 05 00 00 FF 00 8D BE` | Green/Yellow `05 05 00 01 FF 00 DC 7E` | Blue `05 05 00 02 FF 00 2C 7E` | OFF `05 05 00 04 00 00 8D 8F`
    - Blink (`05`, coils `0x0010–0x0012`): Red `05 05 00 10 FF 00 8C 7B` | Green/Yellow `05 05 00 11 FF 00 DD BB` | Blue `05 05 00 12 FF 00 2D BB` (Factory `01`: `8D FF` / `DC 3F` / `2C 3F`)
    - Query status (FC `01`): Addr `01` `01 01 00 00 00 00 3C 0A` | Addr `05` `05 01 00 00 00 00 3D 8E` (reply payload `00 01/02/04` = Solid R/G/B; `01/02/04 00` = Blink R/G/B)
- **reTerminal E1003 (10.3" IT8951 1872x1404 + GT911)**:
  - `board: seeed_xiao_esp32s3`, `psram: mode: octal`, `spi: clk=GPIO7, mosi=GPIO9, miso=GPIO8`, `i2c: scl=GPIO20, sda=GPIO19`, `buzzer: GPIO45`
  - `display: platform: it8951, model: seeed-reterminal-e1003, transform: mirror_x: true`
  - `touchscreen: platform: gt911, interrupt_pin: GPIO2, reset_pin: GPIO48, transform: mirror_x: true` -> UI X coordinate is `1872 - touch.x`.

## 2. Standard Agent Deployment Sequence

1. **Pre-flight**:
   - Ensure `uv` is installed and install ESPHome: `uv tool install --python 3.12 esphome`.
   - Clear dead local proxy env vars (`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`) if any.
   - Always set pure-ASCII `build_path: C:/esphome-build/<project>` on Windows to prevent ESP-IDF `sdkconfig.h` path errors.
2. **RK3576 Passwordless SSH & Home Assistant (Docker)**:
   - Configure ed25519 passwordless SSH (`~/.ssh/authorized_keys` + `Host rk3576` alias in `~/.ssh/config`, never store plaintext passwords).
   - Deploy HA container with `--network=host` and `docker.m.daocloud.io/homeassistant/home-assistant:stable` (China mirror), mounting `/home/seeed/homeassistant:/config`.
   - Note: `/home/seeed/homeassistant/configuration.yaml` is owned by `root` inside Docker — edit it via `docker exec -i homeassistant python3 ...` to avoid host `PermissionError`.
   - Add `homeassistant.auth_providers` with `trusted_networks` (`192.168.10.0/24`, `allow_bypass_login: true`) + `m1-control.yaml` dashboard, then `docker restart homeassistant` and verify HTTP 200 on `:8123`.
   - Note dual NICs (`end0` wired + `wlan0` Wi-Fi): if wired IP times out, switch to `wlan0` IP.
3. **Flash `XIAO ESP32-S3`**:
   - Create `firmware/xiao-esp32s3-rs485/secrets.yaml` from `secrets.example.yaml` (2.4G Wi-Fi matching RK3576).
   - Flash via `esphome run --no-logs --device <COMx> firmware/xiao-esp32s3-rs485/xiao-rs485-bridge.yaml`.
   - Add XIAO IP to HA ESPHome integration; isolate lamp -> press `Lamp Set Addr 05` -> verify Blue -> reconnect MD02.
4. **Flash `reTerminal E1003`**:
   - Create `firmware/e1003-m1-panel/secrets.yaml` from `secrets.example.yaml`.
   - Use `.ttf` fonts (e.g., `simhei.ttf`, never `.ttc`) with deduplicated `glyphs`.
   - Flash via `esphome run --no-logs --device <COMy> firmware/e1003-m1-panel/e1003-m1-panel.yaml`.
   - Add E1003 IP to HA ESPHome integration AND enable `allow_service_calls: true` in Options (or `core.config_entries` + restart HA).
5. **Start XiaoZhi AI MCP**:
   - Keep `mcp>=1.6.0,<2.0.0` pinned in `xiaozhi-mcp/requirements.txt`.
   - Set `$env:MCP_ENDPOINT` to the exact `wss://api.xiaozhi.me/mcp/?token=...` string (do NOT duplicate the prefix!) and `$env:XIAO_HOST` to XIAO's IP.
   - Launch: `uv run --python 3.12 --with-requirements requirements.txt python mcp_pipe.py lamp_mcp_server.py`.

## 3. Verification Checklist

- `aioesphomeapi` reads live non-NaN temperature & humidity from XIAO (`:6053`).
- `set_tricolor_lamp` switches Red/Green/Blue/Off on addr `05` without breaking addr `01` temp/humidity polling.
- Tapping E1003 touchscreen switches the physical lamp and refreshes the e-paper badge.
- XiaoZhi MCP logs `Processing request of type ListToolsRequest` and executes `set_tricolor_lamp`, `get_temperature_humidity`, `run_lamp_sequence`, and `stop_lamp_sequence`.
