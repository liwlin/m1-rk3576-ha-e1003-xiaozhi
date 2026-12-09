# M1 智能硬件全链路开发与 Agent 部署手册
> **架构**：`XY-MD02 温湿度 + DN-100R3 三色灯 (RS485)` ↔ `XIAO ESP32-S3 (ESPHome)` ↔ `Home Assistant (reComputer RK3576-30)` ↔ `reTerminal E1003 墨水屏` + `小智 AI (MCP 语音与灯光编排)`

本手册面向 **PC 端 AI Agent（Antigravity / Claude Code / Codex / Cursor）与硬件工程师**，提供从零到一的完整复现步骤、精确引脚与协议帧、以及实机验证过的 8 条避坑铁律。

---

## 一、系统架构与网络拓扑

```text
┌──────────────────────────────────────────────────────────────────────┐
│                      本地局域网 (2.4G Wi-Fi / LAN)                     │
│                                                                      │
│  [XY-MD02 温湿度] (RS485 地址 01)                                     │
│  [DN-100R3 三色灯] (RS485 地址 05)                                    │
│        │  RS485 (9600 8N1, 12V供电, 共地 GND)                         │
│        ▼                                                             │
│  [XIAO ESP32-S3 + RS485 扩展板 V1.0]  ── ESPHome Native API (:6053)   │
│        │                                     │                       │
│        │                                     ├──► [Home Assistant]   │
│        │                                     │    (reComputer RK3576 │
│        │                                     │     Docker :8123)     │
│        │                                     │         ▲             │
│        │                                     │         │ ESPHome API │
│        │                                     │         ▼             │
│        │                                     │    [reTerminal E1003] │
│        │                                     │    (10.3" 墨水屏触控)  │
│        │                                     │                       │
│        └─────────────────────────────────────┴──► [小智 AI MCP 桥]   │
│                                                   (lamp_mcp_server   │
│                                                    + mcp_pipe.py)    │
│                                                        │ WSS         │
│                                                        ▼             │
│                                                   [小智 AI 硬件语音]  │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 二、硬件清单与实机接线规范

### 2.1 硬件 BOM
| 角色 | 型号 | 关键参数 / SKU | 备注 |
|---|---|---|---|
| 本地中枢主机 | `reComputer RK3576-30` | SKU `100052518` | Armbian Debian 12 + Docker Home Assistant |
| 485 桥接主控 | `XIAO ESP32-S3` | 2.4G Wi-Fi | 需焊接排针以插接扩展板 |
| RS485 扩展板 | `RS485 Breakout Board for XIAO V1.0` | SKU `113991354` | `TP8485E`，V1.0 为软件流控（`D2`） |
| 温湿度变送器 | `XY-MD02` (SHT20) | DC 5–28V / RS485 | 默认地址 `01`，9600 8N1，功能码 `03` |
| 三色信号灯 | `DN-100R3`（达牛物联） | DC 12V / RS485 | 出厂地址 `01` → **必须改到 `05`** |
| 电子纸触控屏 | `reTerminal E1003` | 10.3" IT8951 + GT911 | 1872×1404 16 级灰阶，ESP32-S3 |
| 语音终端 | 小智 AI 硬件 | 支持 MCP 接入点 | 通过 `wss://api.xiaozhi.me/mcp/?token=...` 接入 |

### 2.2 物理接线铁律（务必先断 12V 电操作）
1. **XIAO RS485 扩展板 V1.0 端子（正面朝上、USB-C 在左）**：
   - 上排 3 孔（RS485 信号）：左 `A`（红） / 中 `B`（黑） / 右 `GND`（黑，**必须与 12V 电源负极共地！**）
   - 下排 3 孔（电源）：左 `INT`（空） / 中 `5V`（空） / 右 `12V`（红，接 12V+）
   - 拨动开关：**`120R` 拨到 `ON`**（终端电阻开启）；接 12V 供电时 **`5V` 拨到 `IN`**（仅 USB 供电时拨 `OUT`）。
2. **XIAO ESP32-S3 ↔ RS485 扩展板引脚映射**：
   - `TX` = `D4` (`GPIO5`)
   - `RX` = `D5` (`GPIO6`)
   - `DE/RE` = `D2` (`GPIO3`，高电平发送、低电平接收)
3. **485 外设线序**：
   - `XY-MD02`：`+`→12V+、`-`→12V-、`A+`→RS485 A、`B-`→RS485 B
   - `DN-100R3`：红→12V+、黑→12V-、黄→RS485 A、白→RS485 B

---

## 三、Modbus RTU 完整协议帧速查（含进阶指令）

串口参数统一：`9600 bps, 8N1`（无校验、1 停止位），所有 CRC16 均为标准 Modbus RTU（低字节在前、高字节在后）。

### 3.1 `XY-MD02` 温湿度变送器（默认地址 `01`）

- **寄存器映射**：`0x0000`（PLC `40001`）湿度只读、`0x0001`（PLC `40002`）温度只读、`0x0100`（`256`）设备地址、`0x0101`（`257`）波特率。
- **数据换算规则**：
  - 湿度（无符号 16 位整数）：`Humidity (%RH) = U_WORD × 0.1`（例：`0x0292 = 658 → 65.8%RH`）
  - 温度（有符号 16 位补码）：`Temp (°C) = S_WORD × 0.1`（例：低于 `0°C` 时以补码上传，`0xFF9B = -101 → -10.1°C`）

| 功能 | 地址 | 完整 16 进制帧（含 CRC16） | 应答 / 说明 |
|---|---:|---|---|
| 读温湿度（FC `03`） | `01` | `01 03 00 00 00 02 C4 0B` | 返回 9 字节 `01 03 04 HH HL TH TL CRCL CRCH`（例：`01 03 04 00 92 FF 9B 5A 3D` 表示湿度 `14.6%`、温度 `-10.1°C`） |
| 修改地址 `01 → 02`（FC `06`） | `01` | `01 06 01 00 00 02 09 F7` | 写寄存器 `0x0100`；原样应答 `01 06 01 00 00 02 09 F7`，**修改后需断电重启生效** |
| 修改波特率（FC `06`） | `01` | `01 06 01 01 00 XX CRCL CRCH` | 写寄存器 `0x0101`（`257`），具体波特率编码以模块说明书为准，改后需断电重启 |

*(原厂协议图留档：[protocol-xy-md02.jpg](docs/images/protocol-xy-md02.jpg))*

### 3.2 `DN-100R3` 达牛物联三色信号灯（出厂 `01` → 本项目改为 `05`）

> **上电特征**：模块每次上电后会自动在 RS485 总线上发送 **2 字节数据**，其中**第 1 个字节即为当前指示灯的地址 ID**，可用于快速确认未知地址。

#### 灯光控制与改地址帧
| 功能 | 线圈/寄存器 | 出厂地址 `01` 帧 | 改地址 `05` 后实机帧 | 说明 |
|---|---|---|---|---|
| 改地址 `01 → 05` | Reg `0x0002` | `01 06 00 02 00 05 E8 09` | — | **先拔掉 XY-MD02 单挂执行一次**，永久生效 |
| 红灯常亮 | Coil `0x0000` | `01 05 00 00 FF 00 8C 3A` | `05 05 00 00 FF 00 8D BE` | 常亮 |
| 绿/黄灯常亮 | Coil `0x0001` | `01 05 00 01 FF 00 DD FA` | `05 05 00 01 FF 00 DC 7E` | 常亮 |
| 蓝灯常亮 | Coil `0x0002` | `01 05 00 02 FF 00 2D FA` | `05 05 00 02 FF 00 2C 7E` | 常亮 |
| 红灯闪烁 | Coil `0x0010` | `01 05 00 10 FF 00 8D FF` | `05 05 00 10 FF 00 8C 7B` | 进阶：闪烁模式 |
| 绿/黄灯闪烁 | Coil `0x0011` | `01 05 00 11 FF 00 DC 3F` | `05 05 00 11 FF 00 DD BB` | 进阶：闪烁模式 |
| 蓝灯闪烁 | Coil `0x0012` | `01 05 00 12 FF 00 2C 3F` | `05 05 00 12 FF 00 2D BB` | 进阶：闪烁模式 |
| 关灯 | Coil `0x0004` | `01 05 00 04 00 00 8C 0B` | `05 05 00 04 00 00 8D 8F` | 全部熄灭 |

#### 查询当前灯态帧（FC `01`）
| 方向 / 状态 | 出厂地址 `01` 帧 | 改地址 `05` 后对应帧 | 说明 |
|---|---|---|---|
| **查询请求** | `01 01 00 00 00 00 3C 0A` | `05 01 00 00 00 00 3D 8E` | 读取当前亮灯颜色与常亮/闪烁状态 |
| 返回：红灯常亮 | `01 01 02 00 01 78 3C` | `05 01 02 00 01 89 FC` | 数据域 `00 01` |
| 返回：绿/黄灯常亮 | `01 01 02 00 02 38 3D` | `05 01 02 00 02 C9 FD` | 数据域 `00 02` |
| 返回：蓝灯常亮 | `01 01 02 00 04 B8 3F` | `05 01 02 00 04 49 FF` | 数据域 `00 04` |
| 返回：红灯闪烁 | `01 01 02 01 00 B8 6C` | `05 01 02 01 00 49 AC` | 数据域 `01 00` |
| 返回：绿/黄灯闪烁 | `01 01 02 02 00 B8 9C` | `05 01 02 02 00 49 5C` | 数据域 `02 00` |
| 返回：蓝灯闪烁 | `01 01 02 04 00 BB 3C` | `05 01 02 04 00 4A FC` | 数据域 `04 00` |

*(原厂协议图留档：[protocol-dn-100r3-ctrl.jpg](docs/images/protocol-dn-100r3-ctrl.jpg) · [protocol-dn-100r3-addr.jpg](docs/images/protocol-dn-100r3-addr.jpg))*

---

## 四、PC Agent 端到端部署流程

### Step 1：环境准备（Windows / Linux / macOS）
1. 安装 `uv`（Python 包与工具管理器）与 `esphome`：
   ```powershell
   uv tool install --python 3.12 esphome
   ```
2. 如终端自动挂载了无效代理（如 `127.0.0.1:7078`），执行命令前先清空代理变量：
   ```powershell
   $env:HTTP_PROXY=""; $env:HTTPS_PROXY=""; $env:ALL_PROXY=""
   ```

### Step 2：RK3576 免密 SSH 与 Home Assistant（Docker）一键部署

#### 2.1 配置 RK3576 免密 SSH 别名（Windows PowerShell）
> 避免在脚本、文档或 Agent 对话中存放明文密码，优先配置 SSH 公钥免密与快捷别名 `rk3576`。

```powershell
# 1. 如本机尚无 SSH 密钥，先生成一对 ed25519 密钥（一路回车即可）
if (-not (Test-Path "$env:USERPROFILE\.ssh\id_ed25519.pub")) {
  ssh-keygen -t ed25519 -N "" -f "$env:USERPROFILE\.ssh\id_ed25519"
}

# 2. 将公钥推送到 RK3576（将 <RK_IP> 替换为 RK3576 的 Wi-Fi/有线 IP，输入一次登录密码）
$RK_IP = "192.168.10.59"
$pub = Get-Content "$env:USERPROFILE\.ssh\id_ed25519.pub" -Raw
ssh seeed@$RK_IP "mkdir -p ~/.ssh && chmod 700 ~/.ssh && echo '$($pub.Trim())' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"

# 3. 写入 ~/.ssh/config 快捷别名（后续直接 ssh rk3576 免密直连）
@"
Host rk3576
    HostName $RK_IP
    User seeed
    IdentityFile ~/.ssh/id_ed25519
"@ | Add-Content -Encoding UTF8 "$env:USERPROFILE\.ssh\config"

# 4. 验证免密登录
ssh -o BatchMode=yes rk3576 "hostname && ip -4 -br addr"
```
> **双网口提示**：RK3576 同时具备有线口 `end0` 与无线口 `wlan0`。若拔掉网线后旧 IP 超时，改用 `wlan0` 的 Wi-Fi IP 访问 SSH 与 HA 即可。

#### 2.2 在 RK3576 上部署 Home Assistant（Docker + 国内镜像源）
```bash
# SSH 进入 RK3576 后执行（若尚未安装 Docker，先运行 curl -fsSL https://get.docker.com | sh && sudo usermod -aG docker $USER）
mkdir -p /home/seeed/homeassistant

docker run -d --name homeassistant --restart=unless-stopped \
  --network=host \
  -e TZ=Asia/Shanghai \
  -v /home/seeed/homeassistant:/config \
  docker.m.daocloud.io/homeassistant/home-assistant:stable

# 验证 8123 端口启动就绪（返回 200 或 302 即正常）
for i in $(seq 1 15); do
  code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8123/)
  [ "$code" != "000" ] && echo "HA_READY HTTP=$code" && break
  sleep 2
done
```

#### 2.3 开启 Home Assistant 局域网免密登录（`trusted_networks`）与 `M1 Control` 看板
> **权限坑提示**：Docker 启动后 `/home/seeed/homeassistant/configuration.yaml` 属主为 `root`，宿主机普通用户直接写会报 `PermissionError`，建议通过 `docker exec` 在容器内修改：

```bash
# 1. 复制 M1 Control 看板配置到 RK3576
scp ha-config/m1-control.yaml rk3576:/home/seeed/homeassistant/m1-control.yaml

# 2. 在容器内写入 trusted_networks（局域网 192.168.10.0/24 免密直登）与 m1-control 看板声明
ssh rk3576 'docker exec -i homeassistant python3 -c "
p = \"/config/configuration.yaml\"
txt = open(p, encoding=\"utf-8\").read()
if \"trusted_networks\" not in txt:
    block = \"\"\"homeassistant:
  auth_providers:
    - type: trusted_networks
      trusted_networks:
        - 192.168.10.0/24
        - 127.0.0.1
      allow_bypass_login: true
    - type: homeassistant
\"\"\"
    open(p, \"w\", encoding=\"utf-8\").write(block + \"\n\" + txt)
    print(\"TRUSTED_NETWORKS_OK\")
" && docker restart homeassistant'
```
*(完整配置可对照 [ha-config/configuration.example.yaml](ha-config/configuration.example.yaml) 与 [ha-config/m1-control.yaml](ha-config/m1-control.yaml)。首次打开 `http://<RK_IP>:8123` 完成向导建号后，刷新即可在局域网内免密直接进入看板。)*

### Step 3：编译烧录 XIAO ESP32-S3（485 桥）
1. 复制 `firmware/xiao-esp32s3-rs485/secrets.example.yaml` 为 `secrets.yaml`，填入与 RK3576 同局域网的 **2.4G Wi-Fi** 名称与密码；
2. USB 插入 XIAO ESP32-S3，确认串口（如 `COM22`）并烧录：
   ```powershell
   esphome run --no-logs --device COM22 firmware/xiao-esp32s3-rs485/xiao-rs485-bridge.yaml
   ```
3. 获取 XIAO 的局域网 IP 后，在 Home Assistant「设备与服务 → 添加集成 → ESPHome」输入该 IP；
4. **改三色灯地址为 `05`**：先拔掉温湿度 485 线、只留三色灯，在 HA 点一次 `Lamp Set Addr 05 改灯地址01到05`，随后测试「蓝灯常亮」确认生效，再断电插回温湿度 485 线。

### Step 4：编译烧录 reTerminal E1003（专属 M1 墨水屏触控面板）
1. 复制 `firmware/e1003-m1-panel/secrets.example.yaml` 为 `secrets.yaml`（同 2.4G Wi-Fi）；
2. USB 插入 E1003，确认串口（如 `COM23`）并烧录：
   ```powershell
   esphome run --no-logs --device COM23 firmware/e1003-m1-panel/e1003-m1-panel.yaml
   ```
3. 在 Home Assistant 添加该 E1003 的 IP 到 ESPHome 集成；
4. **必须开启权限**：进入 ESPHome → `M1 墨水屏控制面板` → 配置（齿轮）→ 勾选 **「允许设备执行 Home Assistant 动作」**（或在 `/config/.storage/core.config_entries` 中将 `options.allow_service_calls` 设为 `true` 并重启 HA）。

### Step 5：启动小智 AI MCP 服务（语音控制 + 灯光编排 + 温湿度查询）
```powershell
cd xiaozhi-mcp
$env:HTTP_PROXY=""; $env:HTTPS_PROXY=""
$env:MCP_ENDPOINT = "wss://api.xiaozhi.me/mcp/?token=你的小智Token"
$env:XIAO_HOST = "192.168.10.126"   # 替换为你的 XIAO 实际 IP
uv run --python 3.12 --with-requirements requirements.txt python mcp_pipe.py lamp_mcp_server.py
```
暴露的 4 个 MCP 工具：
- `set_tricolor_lamp(color)`：单色控制（`red` / `green` / `yellow` / `blue` / `off`）
- `get_temperature_humidity()`：读取现场实时温湿度
- `run_lamp_sequence(steps, repeat)`：异步灯光编排（自定义颜色切换、每步等待秒数 `0~60s`、循环 `1~20` 轮）
- `stop_lamp_sequence(turn_off=True)`：随时中断编排并关灯

---

## 五、实机踩坑与排错铁律（8 条）

1. **Windows 中文路径编译失败**：ESP-IDF GCC 在含中文/空格路径下会报 `fatal error: sdkconfig.h: No such file or directory`，**必须在 `esphome:` 下指定纯英文 `build_path: C:/esphome-build/<name>`**。
2. **ESPHome 2026 纯中文实体名冲突**：纯中文实体名会映射成相同 ASCII ID（`____`），实体名必须带唯一英文前缀（如 `Temperature 现场温度`）。
3. **RS485 未共地导致乱码**：`XIAO RS485` 扩展板的 `GND` 必须与 12V 电源负极相连，否则收发会产生随机残包。
4. **V1.0 扩展板 `D2` 方向控制时序**：不要依赖 ESP-IDF `modbus` 默认流控（可能提前拉低 `DE` 截断 CRC）；采用手动 `GPIO3`：`turn_on()` → `300µs` → `write_array` → `flush()` → `200µs` → `turn_off()`（切勿在 `flush()` 后加长延时如 `9.5ms`，会吃掉从站回包）。
5. **同地址冲突**：`XY-MD02` 与 `DN-100R3` 出厂地址都是 `01`，必须先单挂三色灯用 `01 06 00 02 00 05 E8 09` 改到 `05`。
6. **E1003 字体与镜像坐标**：ESPHome 仅支持 `.ttf`/`.otf`（如 `simhei.ttf`，不支持 `.ttc`），且 `glyphs` 不能有重复字符；E1003 触摸坐标需 `x = 1872 - touch.x`。
7. **E1003 触摸无法触发 HA 动作**：HA 默认禁止 ESPHome 设备调用服务，必须开启 `allow_service_calls: true`。
8. **小智 MCP 依赖版本与 Token 格式**：`requirements.txt` 必须锁定 `mcp>=1.6.0,<2.0.0`（`mcp 2.x` 移除了 `FastMCP`）；小智控制台复制的接入点已含 `wss://api.xiaozhi.me/mcp/?token=` 前缀，切勿重复拼接导致 `HTTP 401`。
