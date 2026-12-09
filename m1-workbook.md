# M1 设备互联与智能管控 · 8 步执行工作簿

> 关联项目：[README.md](README.md) · [hardware-bom.md](hardware-bom.md)  
> 原始 CLI 输出留档：[cli-outputs/](cli-outputs/)

---

## 第 1 步 · 开始（认领客户场景卡）

三选一打勾：
- [ ] **某园区**
- [ ] **某工厂辅助车间 / 机房**
- [ ] **某门店 / 公寓**

---

## 第 2 步 · 问（需求三行）

- **现场条件**：（待填：设备品牌/协议、供电、网络环境）
- **不能碰**：（强电端子、安全联锁、不中断现有产线/运营）
- **验收看**：（数据不出内网、断外网可看可控、HA 与电子纸面板双向同步）

---

## 第 3 步 · 查方案

- 已执行命令：
  `solution-cli hub get whole-home-smart-living --sections architecture,playbook --json`
- 原始输出存档：[cli-outputs/hub-whole-home-smart-living.json](cli-outputs/hub-whole-home-smart-living.json)

---

## 第 4 步 · 定 BOM

- 已执行命令：
  - `solution-cli product search "100052518" --section all --json` → [product-rk3576-30.json](cli-outputs/product-rk3576-30.json)
  - `solution-cli product search "XIAO ESP32-C6" --section all --json` → [product-xiao-esp32c6.json](cli-outputs/product-xiao-esp32c6.json)
  - `solution-cli product search "113991354" --section all --json` → [product-xiao-rs485.json](cli-outputs/product-xiao-rs485.json)
  - `solution-cli product accessories xiao_esp32c6 --compact --json` → [accessories-xiao-esp32c6.json](cli-outputs/accessories-xiao-esp32c6.json)
- 核对结论（勾选）：
  - [ ] 齐套　[ ] 缺电源　[x] **缺配件**（`XIAO ESP32-C6` 配件清单未列出 `XIAO RS485 扩展板` `113991354`，且 `reTerminal E1003` 不含电源，需单独配 `5V/2A` 适配器与 `12V 1A` 电源/端子）

---

## 第 5 步 · 验可行（风险与排障）

- 已执行命令：
  - `solution-cli gotchas "esp32-c6 rs485" --chip esp32-c6 --json` → 实测返回 `total: 0`（[gotchas-esp32c6-rs485.json](cli-outputs/gotchas-esp32c6-rs485.json)）
  - `solution-cli gotchas "485 读不到 实体不出现" --json` → 实测返回 `total: 0`（[gotchas-485-missing.json](cli-outputs/gotchas-485-missing.json)）
- **现场三大核心风险与排障要点**：
  1. **A/B 线反接**：RS485 读不到数据或超时时，断电核对 A+/B- 极性。
  2. **未共地**：`XIAO RS485 扩展板` `GND` 未与 `12V` 电源负极共地会导致温湿度读数漂移。
  3. **三色灯回显误判**：`DN-100R3` 不回标准 Modbus 写回显属正常现象，不能误判为通信失败。

---

## 第 6 步 · 动手（4 步实操验收清单）

- [ ] **1. 登录 HA、进入看板**：访问 `reComputer RK3576-30` 的 Home Assistant `M1 Control` 看板。
- [ ] **2. 确认温湿度节点接入**：在「设备与服务」找到 `XIAO ESP32-C6` 节点，确认温湿度实体非 `unavailable`，捂手后读数明显变化。
- [ ] **3. 链路指认与双向同步**：口述链路 `现场设备 → XIAO + 485 桥 → HA 实体 → 面板`；点击三色灯，验证 HA 与 `reTerminal E1003` 面板状态双向同步。
- [ ] **4. 截图留证与差异记录**：将截图存入 [evidence/](evidence/)，并记录至少 1 条「CLI 说 vs 实际做」差异（参见 [hardware-bom.md](hardware-bom.md) 第三节）。

---

## 第 7 步 · 出交付

- 一句话回现场下一步：（待填，例：先由持证电工按回路加装 RS485 导轨电表，再基于本地 HA + ESPHome 接入能耗与空调控制，全程数据不出内网。）

---

## 第 8 步 · 里程碑核对

- [ ] CLI 跑通并留存方案与 BOM 原始证据（已完成，见 `cli-outputs/`）
- [ ] 教具演示核心闭环（温湿度读数变化 + 三色灯双向同步）
- [ ] 记下至少 1 条「CLI 说 vs 实际做」差异（见 [hardware-bom.md](hardware-bom.md)）
