# screen-dive 项目说明（MiniSkydive fork 作为全双工随声控基座）

> 本文件由林毅的助手维护，记录本项目与上游、旧工具 `screenask-skydive` 的关系、当前配置与阶段进度。

## 1. 定位

- 本仓库是 [MiG-NJU/MiniSkydive](https://github.com/MiG-NJU/MiniSkydive)（Apache-2.0，v0.2.1）在 GitHub 账号 `zhoubm-NavNet` 下的 fork，仓库名 `screen-dive`。
  - `origin` = `https://github.com/zhoubm-NavNet/screen-dive.git`（我们的开发分支）
  - `upstream` = `https://github.com/MiG-NJU/MiniSkydive.git`（同步上游用）
- 旧工具 `screenask-skydive`（`C:\Users\HP\WorkBuddy\spaces\2026_12_25_17-27-57\screenask-skydive`）**保持原样、独立运行**，林毅日常还在用；本仓库与它并行，后续只把它的业务模块「移植」进来（只读复制，不改旧目录）。

## 2. 为什么以 MiniSkydive 为基座（而不是在旧代码上重写）

| 维度 | fork MiniSkydive | 在 screenask-skydive（3.8k 行）上重写 |
|---|---|---|
| 全双工内核（常驻麦克风 + Silero VAD + 本地流式 SenseVoice ASR + 帧差看屏 + System1 无思维链流式动作 + System2 慢思考校验 + 上下文滚动压缩/记忆） | **已实现并经过论文验证**（OSWorld 47.5 / Skydive-Arena 453 / OmniInteract 0.494） | 需自研，Phase 1–3 共 7–10 人日且质量不可预期 |
| Windows 端 UI（Python + tkinter + Win32，悬浮条 / 穿透字幕 / 墨迹 / 虚拟 AI 光标 / 中文界面） | 「仅供体验」的预览版但**源码完整可改**（`windows/*.py`） | 旧工具有自己的浮标，无全双工 UI |
| 路线 A/B 切换 | `[llm] base_url/model/api_key` + `SKYDIVE_FALLBACK_*`，热切换 `POST /v1/config` | 需要自己加 |
| 我方独有业务（知识库问答、即时命令、Entropy Ark 侧栏 widget、协议唤起、托盘） | 作为增量模块移植（旧代码量小，均为独立模块） | 原生具备 |

结论：**fork 上游省掉最难的 60%，把精力放在我方业务集成与合规/安全加固上。**

## 3. 当前配置（路线 A：云端 VLM）

`.env.local`（已 gitignore，不进仓库）位于仓库根目录：

```ini
SKYDIVE_API_BASE_URL="https://api.deepseek.com/v1"
SKYDIVE_MODEL="deepseek-flash"
SKYDIVE_API_TOKEN="<DeepSeek key>"
SKYDIVE_ASR_MODE="local"
```

- 本机运行环境：`F:\project\screen-dive\.venv`（Python 3.13，已装 `-e .` + `mss` + `pytest` + `silero-vad --no-deps`）
- 本地 ASR 模型（SenseVoice-Small int8）首次启动自动下载到 `%LOCALAPPDATA%\MiniSkydive\models\sensevoice\`

## 4. 切换到内网 GPU（路线 B，预留）

不需要改代码，三种任选其一：

1. **改 `.env.local` 三行**（推荐）：`SKYDIVE_API_BASE_URL` 指向内网 vLLM 的 `/v1`，`SKYDIVE_MODEL` 改成实际模型名，token 可填任意占位符。
2. **运行时热切换**：`POST http://127.0.0.1:8790/v1/config`（见 README 示例），或在 Windows 悬浮条 `⚙` 设置里填内网地址。
3. **主备兜底**：`SKYDIVE_FALLBACK_API_BASE_URL / SKYDIVE_FALLBACK_MODEL / SKYDIVE_FALLBACK_API_TOKEN`，主用云、备内网（或反过来）。

内网 vLLM 侧启动参考上游 `scripts/serve_vllm.sh`；`[context] max_tokens` 会按 `max_model_len` 自动收缩。

## 5. 运行

```bash
# 1) 启动 brain（HTTP/WS 127.0.0.1:8790）
F:/project/screen-dive/.venv/Scripts/python.exe -m skydive_agent.cli serve --config config.toml --target windows --live

# 2) 启动 Windows 悬浮客户端
F:/project/screen-dive/.venv/Scripts/python.exe windows/miniskydive_win.py --url ws://127.0.0.1:8790/v1/session

# （现成）一起启动：windows\start_windows.bat
# 冒烟测试：.venv/Scripts/python.exe -m skydive_agent.cli smoke --text "..." --max-steps 2
# 单测：.venv/Scripts/python.exe -m pytest -q tests
```

## 6. Phase 0 实测记录（2026-12-26，本机）

环境：Windows + 无 NVIDIA GPU；Python 3.13.14（venv 在 `F:\project\screen-dive\.venv`）。

| 项目 | 结果 |
|---|---|
| fork / clone | `zhoubm-NavNet/screen-dive`（fork 自 MiG-NJU/MiniSkydive，`main` 在 `3979e60`）；`.git` 96MB |
| 依赖安装 | `pip install -e . mss pytest` 成功：sherpa-onnx 2.0.4 / onnxruntime 1.32.0 / websockets 17.4 / mss 10.2 / silero-vad 6.3 |
| 本地 VAD | `make_vad` → `silero` 后端就绪（离线 ONNX，CPU） |
| 本地 ASR | SenseVoice-Small int8 首次启动下载 239MB 到 `%LOCALAPPDATA%\MiniSkydive\models\sensevoice\`，加载 **1017 ms** |
| HTTP 配置接口 | `GET /v1/config` 200，返回 `deepseek / deepseek-flash`、`has_token=true` |
| 官方 smoke（DeepSeek 视觉） | 通过：fast 动作 TTFT **1597 ms / 1965 ms**；动作 `click 240 175`、`type "hello world"` 均 `ok=true`（dry-run 模拟）；慢思考 reasoning_tokens 59–78 |
| 单测 `pytest -q tests` | **195 passed, 1 skipped**，49.9s |
| WS 会话探针 `scripts/ws_text_probe.py` | `session.create` → `session.created`（provider `deepseek:deepseek-flash`）→ 文本任务「打开设置」→ 规划出 `press win+i` / `move 448 280` 等动作，经 `computer.safety` 闸门（allow, risk 0.05）→ `computer.commands` 为 `mode=dry-run`，未真实注入。探针未推送屏幕帧，模型看到的是黑屏（预期），**live 体验待用 Windows 悬浮客户端实测** |

结论：基座可用，路线 A（DeepSeek 云 VLM）打通，下一步进入业务移植（本文第 7 节）。

## 7. 待移植的我方业务（来自 screenask-skydive，只读参考）

| 优先级 | 旧模块 | 内容 | 接入点（待定） |
|---|---|---|---|
| P1 | `skydive/qa.py` + `skydive/kbtunnel.py` + `tools/tunnel.sh` | OpenViking 知识库问答（1933 端口 SSH 隧道，隧道不通时降级直答并说明无依据） | 在 brain 的 fast 路由前加一条「问答/知识」分支，走 `deepseek` 文本接口 |
| P1 | `skydive/instant.py` | 即时命令（本地秒回，不走 VLM） | `skydive_session.py` 的文本输入预处理 |
| P1 | `skydive/safety.py` + `skydive/winaction.py` | 危险模式 deny、风险词/敏感窗口/组合键确认弹窗、`open` 白名单（`APP_ALIASES`） | 与 `actions/windows_executor.py`、`actions/executor.py` 的执行前闸门对齐 |
| P2 | `web/install_widget.py` + `web/skydive-widget.js` | Entropy Ark 侧栏「语音操控」按钮（探测 `127.0.0.1:8791/health`） | 保留 8791 端口；新方案若要侧栏入口需再定端口策略 |
| P2 | `app.py` / `launcher.py` | 托盘、`screenask-skydive://` 协议唤起、开机启动项 | 新方案用悬浮条替代前先保留协议唤起 |
| P2 | `docs/full_duplex_plan.md` | 改造方案（与旧工具文档同源） | 迁移关键结论到本仓库 docs |

## 8. 注意

- 截图可以出本机（已获林毅确认）；内网服务器预计下周确认。
- 不要修改旧目录 `screenask-skydive`。
- 推送 GitHub 需走代理：`git -c http.proxy=http://127.0.0.1:10808 -c https.proxy=http://127.0.0.1:10808 push origin main`
