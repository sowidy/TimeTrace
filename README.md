# TimeTrace

[![CI](https://github.com/sowidy/TimeTrace/actions/workflows/ci.yml/badge.svg)](https://github.com/sowidy/TimeTrace/actions/workflows/ci.yml)

Windows 桌面屏幕使用时间统计工具，帮助你了解每天在各个应用上花费的时间。

客户端基于 [DABIAN-afk/usagetime](https://github.com/DABIAN-afk/usagetime) 重构扩展；
网站统计设计参考 [Planshit/Tai](https://github.com/Planshit/Tai)。
新构建使用 `TimeTrace.exe`、`%APPDATA%\TimeTrace` 和 `TIMETRACE_*` 配置键。旧版的 `UsageTracker` 数据目录、`USAGETIME_*` 配置键及浏览器连接路径仍可兼容读取，升级不会自动搬迁数据库。
来源、许可证及尚待确认的许可事项见 [第三方声明](THIRD_PARTY_NOTICES.md)。

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![PySide6](https://img.shields.io/badge/UI-PySide6-4FC08D)
![License](https://img.shields.io/badge/License-MIT-green)

TimeTrace 分三个独立仓库，各自能独立运作：

- **客户端**（本仓库，`sowidy/TimeTrace`）—— PySide6 桌面程序，采集本机使用时长，
  打包成 `TimeTrace.exe`。**不依赖服务端也能完整使用**。详见 **[client/README.md](client/README.md)**
- **服务端**（[`sowidy/TimeTraceServer`](https://github.com/sowidy/TimeTraceServer)）——
  FastAPI + MySQL，接收客户端上传的数据并按订阅发每日 / 每周报告邮件。
- **安卓端**（[`sowidy/AppTimeTrace`](https://github.com/sowidy/AppTimeTrace)）——
  Android 应用，同样向服务端上传使用数据。

## 功能特性

（细节见 [client/README.md](client/README.md#功能特性)）

- **实时监控 / 智能休眠** — 每秒检测前台窗口精确计时，检测到无操作自动停止计时
- **今日 / 本周统计** — 24 小时柱状图 + 7 天趋势图
- **应用排行** — 按时长排序，支持自定义应用名映射、多进程合并统计
- **准确图标** — 优先生效程序文件里的图标，兼容快捷方式
- **防止重复计时** — 只允许一个实例运行
- **系统托盘 / 暂停恢复 / 忽略列表 / 开机自启**
- **自动导出** — 每天/每周/每月写成 CSV，按「年/月/日」分层存放
- **订阅每日报告** — 在设置里填邮箱，服务端据此发报告邮件（需自建服务端并配置 SMTP；
  邮件示例见 [TimeTraceServer](https://github.com/sowidy/TimeTraceServer)）

**隐私保护** — 不采集键盘输入、不截屏；应用上传仅含应用名和时长，网站图表另需主动开启域名、每小时用量及起止时段上传，
不含窗口标题、网页路径或搜索词。订阅邮箱只有在你主动填写并保存后才会发出去，不填就不发
（详见[隐私声明](#隐私声明)）

## 运行界面

以下图片使用合成演示数据生成，不含真实使用记录或收件邮箱。

应用排行与网站时间线直接显示在页面内，支持日期切换。

![客户端深色界面：应用排行、每小时使用和网站时间线](docs/images/client-dark.png)

<details>
<summary>查看浅色界面</summary>

![客户端浅色界面](docs/images/client-light.png)

</details>

## 目录结构

```
TimeTrace/
├── client/    客户端（打包成 TimeTrace.exe）→ client/README.md
├── docs/      界面截图等文档图片
└── tests/     客户端单元测试
```

`client/` 是一棵导入树的根，包内一律用「以 `client/` 为起点」的绝对导入，
不写相对导入（`from core.storage import ...`）。
写错了不会报错，只会静默坏掉，所以 `client/README.md` 里单独讲了这件事。

`tests/` 里的引导代码（`tests/__init__.py`）把 `client/` 加进
`sys.path`，所以测试代码能直接导入客户端模块。

## 快速开始

### 方式一：下载使用

本项目发行物以 [sowidy/TimeTrace Releases](https://github.com/sowidy/TimeTrace/releases) 为准。
如该页面提供 Windows 包，解压后运行 `TimeTrace.exe`，无需安装 Python 环境。
上游项目的发行包不包含本项目新增的同步、网站统计和邮件功能。

### 方式二：从源码运行

```bash
git clone https://github.com/sowidy/TimeTrace.git
cd TimeTrace
pip install -r client/requirements.txt
python client/main.py
```

（`.venv` 建在仓库根目录即可。）

### 方式三：自行打包

```bash
pip install -r client/requirements.txt
pip install pyinstaller

cd client
python tools/generate_icon.py
pyinstaller app.spec --clean
```

打包产物位于 `client/dist/TimeTrace/`，也可以直接双击 `client/build.bat` 一键完成。
打包注意事项见 [client/README.md](client/README.md#方式三自行打包)。

### 服务端

服务端在独立仓库 [`sowidy/TimeTraceServer`](https://github.com/sowidy/TimeTraceServer)，
部署步骤见那边的 README。客户端不依赖服务端也能完整使用。

## 测试

```bash
.venv/Scripts/python.exe -m unittest discover -s tests -t . -v
.venv/Scripts/python.exe -m compileall -q client tests
```

> 用仓库根目录那个 `.venv` 里的 Python。

## 技术栈

| | 用到的 |
| --- | --- |
| **客户端** | PySide6 (Qt for Python) · SQLite (WAL) · psutil + Win32 API · 标准库 `urllib` · PyInstaller |

## 隐私声明

这一节描述的是**代码里的实际行为**，不是愿望。改动相关功能时必须同步改这里，
以及界面「设置 → 隐私与安全」里那段说明 —— 它在运行时按状态改文案：上传那一行
跟着上传开关走，邮箱那一行跟着订阅状态走（见 `dashboard._privacy_mail_line`）。

**本机的数据：**

- 数据存在本地 SQLite 数据库里（源码模式在 `client/usage.db`，打包模式在
  `%APPDATA%\TimeTrace\usage.db`），随时可删
- 采集的内容是「哪个应用在什么时候用了多久」，来自前台窗口句柄和进程名
- **不**记录键盘输入内容
- **不**截取屏幕
- 窗口标题默认**不**保存；用户在首次引导里主动开启「记录窗口标题」后才会写入本地库
- 订阅邮箱（如果你填了）存在本地设置表里，和上面那些数据放在同一个库

**会发出去的请求：**

1. **每日上传**（`client/net/uploader.py`）。首次启动时会让用户选择是否开启；
   之后可在设置页随时关掉。发出去的字段**仅限**：设备 ID、主机名、操作系统、客户端版本、可选的订阅邮箱、
   以及每天的「应用名 / 显示名 / 使用秒数 / 启动次数」。
   **不含**窗口标题、exe 完整路径、文档名、网址等任何内容信息，也不含用户名。
   邮箱字段**只有在你订阅了每日邮件时才有值**，否则是 null —— 光填了邮箱没勾订阅，
   邮箱不会跟着使用记录一起出去。
2. **保存订阅设置**。您主动点「保存」时发一次
   `POST /api/v1/subscription/{设备ID}`，只带 `email` 和 `subscribed` 两个字段。
   如果这一次没成功（断网，或者服务端还没有这台设备的记录），会在**下一次上传
   成功之后**自动补发一次 —— 这是「本地优先」的代价：设置先存在本机，同步可以
   迟到。没有待同步的内容时不会多发这个请求。
3. **「测试连接」按钮**。只在用户主动点击时发一次 `GET /api/v1/health`，不带任何数据。
4. **可选网站图表上传**。开启“邮件中加入网站图表”后，可手动上传；启用自动上传后也会定期向服务端发送
   网站域名、每日时长、每小时用量及访问起止时段；不发送完整网址、页面标题和搜索词。
   软件使用图是另一项独立的可选上传设置，包含应用名、真实使用起止时刻和每 15 分钟用量，供日报时段图与周报热力图使用。
5. **删除我的设备数据**。设置页里的按钮，调用服务端 `DELETE /api/v1/device-data/{设备ID}`，
   用设备 Bearer 令牌校验，只能删自己的数据。

关掉「自动上传」后，程序不会主动发出任何网络请求 —— 只剩下手动点「立即上传」
「保存订阅」或「测试连接」这几条路。

**服务端：** 数据存在你自建的 MySQL 里，不会转给第三方。网站与时间线接口使用设备 Bearer 凭据；
旧版基础接口仍使用设备 ID 作为访问凭据，因此设备 ID 和令牌都不应分享。
服务端自己配了邮件推送时，会把你上传的「应用名 + 当日时长」汇总成一封信发到
你订阅时填的邮箱。发件走的是你自己配置的 SMTP 账号（QQ / 163 / 自建都行），不经
任何第三方分析服务；不配 SMTP 就没有这回事。细节见
[TimeTraceServer](https://github.com/sowidy/TimeTraceServer)。

上传支持 HTTP 或 HTTPS；HTTP 传输未加密，HTTPS 需自行配置证书或反向代理。
客户端在设置页对公网 HTTP 地址会给出警告。
**还没有做的（不要以为已经有了）：** 真正的账号体系
（现在是设备 ID 直连，没有注册/登录/找回）。

## License

本项目新增贡献使用 [MIT License](LICENSE)。上游来源、原始版权和第三方依赖许可见
[NOTICE](NOTICE)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 和 [licenses/](licenses/)。
`DABIAN-afk/usagetime` 的 README 声明 MIT，但完整上游许可记录仍待补齐；
Qt 等依赖另有许可要求，不能把整套二进制依赖统一视为 MIT。
