# NetGo - 网络诊断优化工具 / Network Diagnostic & Optimization Tool

<p align="center">
  <strong>NetGo</strong> — 一款 Windows 网络一键诊断与优化工具<br>
  A one-click Windows network diagnostic and optimization tool
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows%2010%2F11-blue" alt="Platform">
  <img src="https://img.shields.io/badge/language-Python-green" alt="Language">
  <img src="https://img.shields.io/badge/license-MIT-orange" alt="License">
  <img src="https://img.shields.io/badge/version-1.0.0-brightgreen" alt="Version">
</p>

---

## 中文说明

### 简介

**NetGo** 是一款专为 Windows 用户设计的网络诊断与优化工具。只需双击运行，即可自动检测系统中存在的网络问题，并提供一键修复功能。适用于以下场景：

- 上网速度突然变慢、网页打不开
- 重启电脑后短暂恢复正常、之后又变慢
- DNS 解析缓慢、延迟高
- VPN / 代理软件导致全局流量变慢
- 虚拟网卡过多引起路由冲突
- TCP 连接积压（TIME_WAIT 过多）导致端口耗尽

### 功能特性

#### 自动诊断（7 项检查）

| 序号 | 检查项             | 检测内容                                      |
| ---- | ------------------ | --------------------------------------------- |
| 1    | 网络适配器检查     | 活跃 / 虚拟网卡数量、节能设置                 |
| 2    | DNS 配置检查       | DNS 服务器来源、解析速度、缓存条目数           |
| 3    | TCP 连接状态检查   | ESTABLISHED / TIME_WAIT / CLOSE_WAIT 等计数   |
| 4    | VPN / 代理检查     | 检测 QuickQ、Clash、V2Ray 等 14 种常见代理    |
| 5    | MTU 设置检查       | 各接口 MTU 值是否异常                         |
| 6    | 高资源占用进程检查 | Top 15 内存占用 + 带宽占用程序检测            |
| 7    | 网络连通性测试     | Ping 百度 / 腾讯 / 114DNS，测延迟与丢包      |

#### 一键优化（9 项修复）

1. 刷新 DNS 缓存（ipconfig + DnsClient 双重清理）
2. 更换 DNS 为国内高速服务器（阿里 DNS 223.5.5.5 / 223.6.6.6）
3. 优化 TCP TIME_WAIT 超时参数（240s → 30s）
4. 扩展动态端口范围（1025–65535）
5. 重置 Winsock 网络目录
6. 清理 ARP 缓存
7. 禁用冗余虚拟网卡（Wi-Fi Direct、Sangfor VPN、TrustAgent 等）
8. 禁用物理网卡的节能关闭功能
9. 导出诊断报告为 TXT 文件

### 下载与安装

#### 方式一：直接下载（推荐）

1. 前往 [Releases](../../releases) 页面
2. 下载最新版 **NetGo.exe**
3. 双击运行即可（无需安装，自动请求管理员权限）

#### 方式二：从源码构建

```bash
# 克隆仓库
git clone https://github.com/liuyushugreat/netgo.git
cd netgo

# 安装依赖
pip install -r requirements.txt

# 方法 A：直接运行
python netgo.py

# 方法 B：打包为 exe
build.bat
# 生成的 exe 位于 dist/NetGo.exe
```

### 使用方法

1. **双击 NetGo.exe** — 程序会自动请求管理员权限（优化功能需要）
2. **点击「🔍 开始诊断」** — 等待 7 项检查自动完成
3. **查看诊断结果** — 界面以中文显示检查结果，专业命令保留英文
4. **点击「🔧 一键优化」** — 根据诊断结果自动执行针对性修复
5. **重启电脑** — 部分优化（Winsock 重置、TCP 参数）需要重启生效
6. **（可选）点击「📋 导出报告」** — 保存完整诊断报告

### 系统要求

- Windows 10 / 11
- 管理员权限（用于网络优化操作）

---

## English

### Introduction

**NetGo** is a network diagnostic and optimization tool designed for Windows. With a single click, it automatically detects network issues on your system and provides one-click fixes. It addresses common problems such as:

- Slow internet or inability to open web pages
- Speed temporarily restored after reboot, then slows down again
- Slow DNS resolution and high latency
- VPN / proxy software causing global traffic slowdowns
- Too many virtual network adapters causing routing conflicts
- TCP connection backlog (excessive TIME_WAIT) leading to port exhaustion

### Features

#### Automatic Diagnostics (7 Checks)

| #   | Check                  | Description                                              |
| --- | ---------------------- | -------------------------------------------------------- |
| 1   | Network Adapters       | Active / virtual adapter count, power-saving settings    |
| 2   | DNS Configuration      | DNS server source, resolution speed, cache entries       |
| 3   | TCP Connection State   | ESTABLISHED / TIME_WAIT / CLOSE_WAIT counts              |
| 4   | VPN / Proxy Detection  | Detects 14+ common VPNs (QuickQ, Clash, V2Ray, etc.)    |
| 5   | MTU Settings           | Checks for abnormal MTU values on each interface         |
| 6   | Resource-Heavy Procs   | Top 15 memory consumers + bandwidth-heavy apps          |
| 7   | Connectivity Test      | Pings Baidu / Tencent / 114DNS for latency & packet loss |

#### One-Click Optimization (9 Fixes)

1. Flush DNS cache (ipconfig + DnsClient dual flush)
2. Switch DNS to high-speed domestic servers (Alibaba DNS 223.5.5.5 / 223.6.6.6)
3. Optimize TCP TIME_WAIT timeout (240s → 30s)
4. Expand dynamic port range (1025–65535)
5. Reset Winsock catalog
6. Clear ARP cache
7. Disable redundant virtual adapters (Wi-Fi Direct, Sangfor VPN, TrustAgent, etc.)
8. Disable power-saving shutdown on physical NICs
9. Export diagnostic report to TXT

### Download & Install

#### Option 1: Direct Download (Recommended)

1. Go to the [Releases](../../releases) page
2. Download the latest **NetGo.exe**
3. Double-click to run (no installation required; auto-requests admin privileges)

#### Option 2: Build from Source

```bash
# Clone the repository
git clone https://github.com/liuyushugreat/netgo.git
cd netgo

# Install dependencies
pip install -r requirements.txt

# Option A: Run directly
python netgo.py

# Option B: Build to exe
build.bat
# The exe is generated at dist/NetGo.exe
```

### Usage

1. **Double-click NetGo.exe** — the program will request administrator privileges
2. **Click "🔍 Start Diagnosis"** — wait for 7 automatic checks to complete
3. **Review results** — issues are displayed with clear status indicators
4. **Click "🔧 One-Click Optimize"** — targeted fixes are applied automatically
5. **Reboot your PC** — some optimizations (Winsock reset, TCP params) require a restart
6. **(Optional) Click "📋 Export Report"** — save the full diagnostic report

### System Requirements

- Windows 10 / 11
- Administrator privileges (required for network optimization)

---

## License

This project is licensed under the [MIT License](LICENSE).
