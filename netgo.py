"""
NetGo - 网络诊断优化工具 v1.0.0
自动检查 Windows 网络问题并进行针对性修复优化
"""

import subprocess
import threading
import os
import sys
import ctypes
import re
import time
from datetime import datetime
from tkinter import messagebox, filedialog

try:
    import customtkinter as ctk
except ImportError:
    print("正在安装界面组件 customtkinter ...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "customtkinter"])
    import customtkinter as ctk

VERSION = "1.0.0"

ICON_PASS = "✅"
ICON_WARN = "⚠️"
ICON_FAIL = "❌"
ICON_INFO = "ℹ️"
ICON_RUN  = "⏳"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def restart_as_admin():
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable,
        " ".join([f'"{a}"' for a in sys.argv]), None, 1,
    )
    sys.exit(0)


def run_cmd(cmd, timeout=30):
    try:
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        r = subprocess.run(
            cmd, shell=True, capture_output=True,
            text=True, encoding="gbk", errors="replace",
            timeout=timeout, startupinfo=si,
        )
        return r.stdout.strip()
    except subprocess.TimeoutExpired:
        return ""
    except Exception:
        return ""


def run_ps(script, timeout=30):
    return run_cmd(f'powershell -NoProfile -Command "{script}"', timeout=timeout)


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------

class NetGoApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("NetGo - 网络诊断优化工具")
        self.geometry("1020x760")
        self.minsize(860, 640)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.issues: list[tuple[str, str]] = []
        self._busy = False

        self._build_ui()
        self._welcome()

    # ── UI ────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # --- header ---
        hdr = ctk.CTkFrame(self, fg_color=("gray90", "gray14"), corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            hdr, text="🌐 NetGo",
            font=ctk.CTkFont(size=28, weight="bold"),
        ).grid(row=0, column=0, padx=20, pady=(14, 0), sticky="w")

        ctk.CTkLabel(
            hdr, text="网络诊断优化工具",
            font=ctk.CTkFont(size=13), text_color="gray",
        ).grid(row=1, column=0, padx=20, pady=(0, 12), sticky="w")

        right = ctk.CTkFrame(hdr, fg_color="transparent")
        right.grid(row=0, column=1, rowspan=2, sticky="e", padx=20, pady=8)

        ctk.CTkLabel(
            right, text=f"v{VERSION}",
            font=ctk.CTkFont(size=11), text_color="gray",
        ).pack(anchor="e")

        admin_ok = is_admin()
        ctk.CTkLabel(
            right,
            text="✅ 管理员模式" if admin_ok else "⚠️ 非管理员模式 (优化功能受限)",
            font=ctk.CTkFont(size=11),
            text_color="#4CAF50" if admin_ok else "#FF9800",
        ).pack(anchor="e")

        if not admin_ok:
            ctk.CTkButton(
                right, text="🔒 以管理员重启", width=120, height=26,
                font=ctk.CTkFont(size=11), command=restart_as_admin,
            ).pack(anchor="e", pady=(4, 0))

        # --- button bar ---
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", padx=16, pady=(10, 6))

        self.btn_diag = ctk.CTkButton(
            bar, text="🔍 开始诊断", width=160, height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._on_diagnose,
        )
        self.btn_diag.pack(side="left", padx=(0, 8))

        self.btn_fix = ctk.CTkButton(
            bar, text="🔧 一键优化", width=160, height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#E65100", hover_color="#BF360C",
            command=self._on_optimize, state="disabled",
        )
        self.btn_fix.pack(side="left", padx=(0, 8))

        self.btn_export = ctk.CTkButton(
            bar, text="📋 导出报告", width=130, height=42,
            font=ctk.CTkFont(size=14),
            fg_color="gray30", hover_color="gray40",
            command=self._on_export,
        )
        self.btn_export.pack(side="left", padx=(0, 8))

        self.progress = ctk.CTkProgressBar(bar, width=220, height=14)
        self.progress.pack(side="right", padx=8, pady=4)
        self.progress.set(0)

        # --- output area ---
        self.output = ctk.CTkTextbox(
            self, font=ctk.CTkFont(family="Consolas", size=13),
            wrap="word", activate_scrollbars=True,
        )
        self.output.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 8))

        # --- status bar ---
        sbar = ctk.CTkFrame(self, height=32, fg_color=("gray90", "gray14"), corner_radius=0)
        sbar.grid(row=3, column=0, sticky="ew")

        self.lbl_status = ctk.CTkLabel(
            sbar, text="就绪", font=ctk.CTkFont(size=12), text_color="gray",
        )
        self.lbl_status.pack(side="left", padx=16, pady=4)

        self.lbl_time = ctk.CTkLabel(
            sbar, text="", font=ctk.CTkFont(size=11), text_color="gray",
        )
        self.lbl_time.pack(side="right", padx=16, pady=4)

    # ── logging helpers ───────────────────────────────────────────────────

    def _log(self, text=""):
        self.output.insert("end", text + "\n")
        self.output.see("end")

    def _section(self, num, total, title):
        self._log(f"\n{'═' * 58}")
        self._log(f"  [{num}/{total}] {title}")
        self._log(f"{'═' * 58}")

    def _ok(self, msg):
        self._log(f"  {ICON_PASS} {msg}")

    def _warn(self, msg):
        self._log(f"  {ICON_WARN} {msg}")

    def _fail(self, msg):
        self._log(f"  {ICON_FAIL} {msg}")

    def _info(self, msg):
        self._log(f"  {ICON_INFO} {msg}")

    def _detail(self, msg):
        self._log(f"       {msg}")

    def _clear(self):
        self.output.delete("1.0", "end")

    def _status(self, text):
        self.lbl_status.configure(text=text)

    # ── welcome ───────────────────────────────────────────────────────────

    def _welcome(self):
        self._log("╔════════════════════════════════════════════════════════╗")
        self._log("║           🌐  NetGo 网络诊断优化工具                  ║")
        self._log("╚════════════════════════════════════════════════════════╝")
        self._log()
        self._log(f"  版本:   {VERSION}")
        self._log(f"  时间:   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._log(f"  权限:   {'管理员' if is_admin() else '普通用户'}")
        self._log()
        self._log("  点击「🔍 开始诊断」自动检查网络问题。")
        self._log("  诊断完成后点击「🔧 一键优化」进行修复。")
        self._log()

    # ══════════════════════════════════════════════════════════════════════
    #  DIAGNOSIS
    # ══════════════════════════════════════════════════════════════════════

    def _on_diagnose(self):
        if self._busy:
            return
        self._busy = True
        self.issues.clear()
        self.btn_diag.configure(state="disabled", text="⏳ 诊断中…")
        self.btn_fix.configure(state="disabled")
        self._clear()
        self.progress.set(0)
        self._status("正在进行网络诊断…")
        threading.Thread(target=self._diag_worker, daemon=True).start()

    def _diag_worker(self):
        t0 = time.time()
        checks = [
            ("🔌 网络适配器检查",       self._chk_adapters),
            ("🌐 DNS 配置检查",         self._chk_dns),
            ("📊 TCP 连接状态检查",     self._chk_tcp),
            ("🛡️ VPN / 代理检查",       self._chk_vpn),
            ("📐 MTU 设置检查",         self._chk_mtu),
            ("💻 高资源占用进程检查",   self._chk_procs),
            ("⚡ 网络连通性测试",       self._chk_ping),
        ]
        total = len(checks)

        self._log("╔════════════════════════════════════════════════════════╗")
        self._log("║              NetGo 网络诊断报告                       ║")
        t_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._log(f"║  {t_str}                                   ║")
        self._log("╚════════════════════════════════════════════════════════╝")

        for idx, (title, fn) in enumerate(checks, 1):
            self.after(0, lambda v=idx / total: self.progress.set(v))
            self.after(0, lambda s=f"[{idx}/{total}] {title}…": self._status(s))
            self._section(idx, total, title)
            try:
                fn()
            except Exception as exc:
                self._fail(f"检查出错: {exc}")

        elapsed = time.time() - t0
        self._summary(elapsed)

        self.after(0, lambda: self.progress.set(1))
        self.after(0, lambda: self.btn_diag.configure(state="normal", text="🔍 重新诊断"))
        self.after(0, lambda: self.lbl_time.configure(text=f"诊断耗时 {elapsed:.1f}s"))

        if self.issues:
            self.after(0, lambda: self.btn_fix.configure(state="normal"))
            self.after(0, lambda: self._status(
                f"诊断完成 — 发现 {len(self.issues)} 个问题，可点击「一键优化」"))
        else:
            self.after(0, lambda: self._status("诊断完成 — 网络状况良好"))
        self._busy = False

    # ── individual checks ─────────────────────────────────────────────────

    def _chk_adapters(self):
        csv = run_ps(
            "Get-NetAdapter | Select-Object Name,InterfaceDescription,Status,LinkSpeed "
            "| ConvertTo-Csv -NoTypeInformation"
        )
        virtual_kw = [
            "Virtual", "VPN", "Tunnel", "WireGuard", "Hyper-V",
            "VNIC", "Wintun", "TAP", "Sangfor", "TrustAgent",
            "Wi-Fi Direct", "Bluetooth",
        ]
        active, inactive, virt_n = [], [], 0

        for ln in csv.splitlines():
            if not ln.startswith('"') or "Name" in ln:
                continue
            parts = [p.strip('"') for p in ln.split('","')]
            if len(parts) < 4:
                continue
            name, desc, status, speed = parts[:4]
            is_v = any(k.lower() in desc.lower() for k in virtual_kw)
            if is_v:
                virt_n += 1
            if status == "Up":
                active.append((name, desc, speed, is_v))
            else:
                inactive.append((name, desc, is_v))

        self._info(f"活跃适配器: {len(active)} 个")
        for n, d, s, v in active:
            tag = " [虚拟]" if v else " [物理]"
            self._detail(f"↳ {n}: {d}{tag}  —  {s}")

        if inactive:
            self._info(f"已断开 / 已禁用适配器: {len(inactive)} 个")
            for n, d, v in inactive:
                tag = " [虚拟]" if v else " [物理]"
                self._detail(f"↳ {n}: {d}{tag}")

        if virt_n > 3:
            self._warn(f"虚拟网卡共 {virt_n} 个，数量过多，可能引起路由冲突")
            self.issues.append(("adapters", f"虚拟网卡过多 ({virt_n} 个)，可能引起路由冲突"))
        else:
            self._ok("适配器数量正常")

        # 检查物理网卡节能设置
        pm = run_ps(
            "Get-NetAdapter -Physical | ForEach-Object { "
            "$p = Get-NetAdapterPowerManagement -Name $_.Name -ErrorAction SilentlyContinue; "
            "if($p){$_.Name + '|' + $p.AllowComputerToTurnOffDevice} }"
        )
        for ln in pm.splitlines():
            if "|" not in ln:
                continue
            n, val = ln.split("|", 1)
            if val.strip().lower() in ("true", "enabled"):
                self._warn(f"{n}: 已启用「允许计算机关闭此设备以节约电源」，可能导致断网")
                self.issues.append(("power_save", f"{n} 启用了节能关闭网卡功能"))

    def _chk_dns(self):
        csv = run_ps(
            "Get-DnsClientServerAddress -AddressFamily IPv4 "
            "| Where-Object {$_.ServerAddresses.Count -gt 0} "
            "| Select-Object InterfaceAlias,@{N='DNS';E={$_.ServerAddresses -join ','}} "
            "| ConvertTo-Csv -NoTypeInformation"
        )
        foreign = {"1.1.1.1", "1.0.0.1", "8.8.8.8", "8.8.4.4"}
        domestic = {"223.5.5.5", "223.6.6.6", "119.29.29.29", "1.12.12.12", "114.114.114.114"}
        found_foreign, found_domestic = False, False

        for ln in csv.splitlines():
            if not ln.startswith('"') or "InterfaceAlias" in ln:
                continue
            parts = [p.strip('"') for p in ln.split('","')]
            if len(parts) < 2:
                continue
            iface, dns_str = parts[0], parts[1]
            servers = [s.strip() for s in dns_str.split(",")]
            self._info(f"{iface}:  DNS = {', '.join(servers)}")
            for s in servers:
                if s in foreign:
                    found_foreign = True
                if s in domestic:
                    found_domestic = True

        if found_foreign and not found_domestic:
            self._warn("正在使用国外 DNS (如 1.1.1.1 / 8.8.8.8)")
            self._detail("国外 DNS 在国内延迟较高，建议更换为阿里 223.5.5.5 或腾讯 119.29.29.29")
            self.issues.append(("dns_foreign", "DNS 为国外服务器，国内访问延迟高"))
        elif found_domestic:
            self._ok("已使用国内 DNS 服务器")
        else:
            self._info("DNS 来自路由器 DHCP 分配")

        # DNS 解析速度测试
        self._info("正在测试 DNS 解析速度…")
        t0 = time.time()
        run_cmd("nslookup www.baidu.com", timeout=10)
        ms = (time.time() - t0) * 1000

        if ms > 2000:
            self._fail(f"DNS 解析耗时 {ms:.0f} ms（严重偏慢，正常 < 200 ms）")
            self.issues.append(("dns_slow", f"DNS 解析缓慢 ({ms:.0f} ms)"))
        elif ms > 500:
            self._warn(f"DNS 解析耗时 {ms:.0f} ms（偏慢，正常 < 200 ms）")
            self.issues.append(("dns_slow", f"DNS 解析偏慢 ({ms:.0f} ms)"))
        else:
            self._ok(f"DNS 解析耗时 {ms:.0f} ms（正常）")

        # DNS 缓存条目数
        cache_n = run_ps("(Get-DnsClientCache | Measure-Object).Count")
        try:
            n = int(cache_n.strip())
            if n > 2000:
                self._warn(f"DNS 缓存条目 {n} 条（偏多，建议清理）")
                self.issues.append(("dns_cache", f"DNS 缓存条目过多 ({n} 条)"))
            else:
                self._ok(f"DNS 缓存条目 {n} 条")
        except ValueError:
            pass

    def _chk_tcp(self):
        raw = run_cmd("netstat -ano")
        states = {}
        for st in ("ESTABLISHED", "TIME_WAIT", "CLOSE_WAIT",
                    "FIN_WAIT_1", "FIN_WAIT_2", "SYN_SENT", "LISTENING"):
            states[st] = raw.count(st)

        self._info("当前 TCP 连接统计:")
        for st, cnt in sorted(states.items(), key=lambda x: -x[1]):
            bar = "█" * min(cnt // 10, 30)
            self._detail(f"{st:15s} {cnt:5d}  {bar}")

        tw = states.get("TIME_WAIT", 0)
        cw = states.get("CLOSE_WAIT", 0)
        est = states.get("ESTABLISHED", 0)

        if tw > 200:
            self._fail(f"TIME_WAIT = {tw}（严重偏高，正常 < 50）")
            self._detail("大量 TIME_WAIT 会耗尽可用端口，导致无法新建连接")
            self.issues.append(("time_wait", f"TIME_WAIT 连接积压严重 ({tw})"))
        elif tw > 50:
            self._warn(f"TIME_WAIT = {tw}（偏高）")
            self.issues.append(("time_wait", f"TIME_WAIT 连接偏多 ({tw})"))
        else:
            self._ok(f"TIME_WAIT = {tw}（正常）")

        if cw > 10:
            self._warn(f"CLOSE_WAIT = {cw}（偏高，部分程序未正确关闭连接）")
            self.issues.append(("close_wait", f"CLOSE_WAIT 偏多 ({cw})"))
        else:
            self._ok(f"CLOSE_WAIT = {cw}（正常）")

        if est > 150:
            self._warn(f"ESTABLISHED = {est}（活跃连接偏多，后台程序可能过多）")
        else:
            self._ok(f"ESTABLISHED = {est}（正常）")

    def _chk_vpn(self):
        procs = run_ps("Get-Process | Select-Object -ExpandProperty Name").lower()
        vpns = {
            "quickq":       "QuickQ 加速器 (WireGuard VPN)",
            "clash":        "Clash 代理",
            "v2ray":        "V2Ray 代理",
            "v2rayn":       "V2RayN 代理",
            "xray":         "Xray 代理",
            "sangforvpn":   "深信服 VPN",
            "trustagent":   "信任代理 TrustAgent",
            "openvpn":      "OpenVPN",
            "wireguard":    "WireGuard",
            "shadowsocks":  "Shadowsocks 代理",
            "ssr":          "ShadowsocksR",
            "trojan":       "Trojan 代理",
            "netch":        "Netch 代理",
            "hiddify":      "Hiddify 代理",
        }
        found = [(k, v) for k, v in vpns.items() if k in procs]

        if found:
            for _, name in found:
                self._warn(f"检测到运行中: {name}")
            self._detail("VPN / 代理可能将全部流量经隧道转发，导致延迟上升")
            self._detail("建议: 不使用时关闭，或切换到「分流 / 智能路由」模式")
            self.issues.append(("vpn", "检测到 VPN / 代理软件正在运行"))
        else:
            self._ok("未检测到 VPN / 代理软件运行")

        # 系统代理
        pe = run_ps(
            "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows"
            "\\CurrentVersion\\Internet Settings').ProxyEnable"
        )
        if pe.strip() == "1":
            ps = run_ps(
                "(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows"
                "\\CurrentVersion\\Internet Settings').ProxyServer"
            )
            self._warn(f"系统代理已开启: {ps.strip()}")
            self.issues.append(("sys_proxy", f"系统代理已开启 ({ps.strip()})"))
        else:
            self._ok("系统 HTTP 代理未开启")

    def _chk_mtu(self):
        out = run_cmd("netsh interface ipv4 show subinterfaces")
        self._info("各接口 MTU 值:")
        has_issue = False
        for ln in out.splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("MTU") or ln.startswith("---") or "查询" in ln:
                continue
            parts = ln.split()
            if len(parts) < 5:
                continue
            mtu_s = parts[0]
            iface = " ".join(parts[4:])
            self._detail(f"{iface}: MTU = {mtu_s}")
            try:
                if int(mtu_s) > 9000 and "Loopback" not in iface:
                    has_issue = True
            except ValueError:
                pass

        if has_issue:
            self._warn("部分接口 MTU 异常偏大，可能导致分片/丢包")
            self.issues.append(("mtu", "MTU 设置异常"))
        else:
            self._ok("MTU 设置正常")

    def _chk_procs(self):
        csv = run_ps(
            "Get-Process | Sort-Object WorkingSet64 -Descending "
            "| Select-Object -First 15 Name,Id,"
            "@{N='MB';E={[math]::Round($_.WorkingSet64/1MB,1)}} "
            "| ConvertTo-Csv -NoTypeInformation"
        )
        self._info("内存占用 Top 15 进程:")
        for ln in csv.splitlines():
            if not ln.startswith('"') or "Name" in ln:
                continue
            parts = [p.strip('"') for p in ln.split('","')]
            if len(parts) < 3:
                continue
            name, pid, mb = parts[:3]
            try:
                mb_f = float(mb)
            except ValueError:
                continue
            bar = "█" * min(int(mb_f / 50), 25)
            self._detail(f"{name:26s} PID:{pid:>6s}  {mb_f:8.1f} MB  {bar}")

        bandwidth_hogs = [
            "EpicGamesLauncher", "Steam", "steamwebhelper",
            "OneDrive", "Dropbox", "BaiduNetdisk", "baidunetdisk",
            "Thunder", "qBittorrent", "uTorrent", "IDMan",
        ]
        found = [h for h in bandwidth_hogs if h.lower() in csv.lower()]
        if found:
            self._warn(f"检测到可能大量占用带宽的程序: {', '.join(found)}")
            self._detail("建议关闭不需要的后台下载/同步程序")
            self.issues.append(("bandwidth", f"带宽占用程序运行中: {', '.join(found)}"))
        else:
            self._ok("未检测到典型带宽占用程序")

    def _chk_ping(self):
        targets = [
            ("www.baidu.com",   "百度"),
            ("www.qq.com",      "腾讯"),
            ("114.114.114.114", "114 DNS"),
        ]
        for addr, label in targets:
            self._info(f"Ping {label} ({addr}) …")
            out = run_cmd(f"ping -n 4 -w 3000 {addr}", timeout=20)

            loss_m = re.search(r"(\d+)%", out)
            avg_m  = re.search(r"[平均Average]+\s*=\s*(\d+)\s*ms", out, re.I)

            loss = int(loss_m.group(1)) if loss_m else 100
            avg  = int(avg_m.group(1))  if avg_m  else -1

            if loss == 100:
                self._fail(f"{label}: 完全不可达 (丢包 100%)")
                self.issues.append(("ping_fail", f"{label} 完全不可达"))
            elif loss > 0:
                self._warn(f"{label}: 延迟 {avg} ms, 丢包 {loss}%")
                if loss > 20:
                    self.issues.append(("pkt_loss", f"{label} 丢包率 {loss}%"))
            elif avg > 200:
                self._warn(f"{label}: 延迟 {avg} ms (偏高)")
                self.issues.append(("latency", f"{label} 延迟 {avg} ms"))
            else:
                self._ok(f"{label}: 延迟 {avg} ms, 丢包 0%")

    # ── summary ───────────────────────────────────────────────────────────

    def _summary(self, elapsed):
        self._log()
        self._log("╔════════════════════════════════════════════════════════╗")
        self._log("║                   📋 诊断总结                         ║")
        self._log("╚════════════════════════════════════════════════════════╝")
        self._log(f"  诊断耗时: {elapsed:.1f} 秒")
        self._log()

        if not self.issues:
            self._ok("未发现明显网络问题，网络状况良好！")
        else:
            self._log(f"  共发现 {len(self.issues)} 个问题:\n")
            for i, (_, desc) in enumerate(self.issues, 1):
                self._log(f"    {i}. {ICON_WARN}  {desc}")
            self._log()
            self._log(f"  💡 点击「🔧 一键优化」可自动修复以上问题")
            if not is_admin():
                self._log(f"  ⚠️  部分优化需要管理员权限，请先点击右上角「以管理员重启」")
        self._log()

    # ══════════════════════════════════════════════════════════════════════
    #  OPTIMIZATION
    # ══════════════════════════════════════════════════════════════════════

    def _on_optimize(self):
        if self._busy:
            return
        if not is_admin():
            if messagebox.askyesno("需要管理员权限",
                                   "网络优化需要管理员权限。\n是否以管理员身份重新启动？"):
                restart_as_admin()
            return

        issue_codes = {c for c, _ in self.issues}
        lines = [
            "即将执行以下优化操作:\n",
            "  ✦ 刷新 DNS 缓存",
        ]
        if "dns_foreign" in issue_codes or "dns_slow" in issue_codes:
            lines.append("  ✦ 将 DNS 更换为国内高速服务器 (阿里 223.5.5.5)")
        if "time_wait" in issue_codes:
            lines.append("  ✦ 优化 TCP TIME_WAIT 超时参数")
        lines += [
            "  ✦ 扩展动态端口范围",
            "  ✦ 重置 Winsock 网络目录",
            "  ✦ 清理 ARP 缓存",
        ]
        if "adapters" in issue_codes:
            lines.append("  ✦ 禁用冗余虚拟网卡")
        lines.append("\n是否继续？")

        if not messagebox.askyesno("确认优化", "\n".join(lines)):
            return

        self._busy = True
        self.btn_diag.configure(state="disabled")
        self.btn_fix.configure(state="disabled", text="⏳ 优化中…")
        self.progress.set(0)
        self._status("正在执行网络优化…")
        threading.Thread(target=self._fix_worker, daemon=True).start()

    def _fix_worker(self):
        t0 = time.time()
        codes = {c for c, _ in self.issues}

        steps: list[tuple[str, callable]] = [
            ("刷新 DNS 缓存",        self._fix_flush_dns),
            ("清理 DNS 客户端缓存",   self._fix_flush_dns_ps),
            ("优化 DNS 服务器",       lambda: self._fix_dns_server(codes)),
            ("优化 TCP 参数",         lambda: self._fix_tcp(codes)),
            ("扩展动态端口范围",      self._fix_ports),
            ("重置 Winsock 目录",     self._fix_winsock),
            ("清理 ARP 缓存",        self._fix_arp),
            ("禁用冗余网卡",          lambda: self._fix_adapters(codes)),
            ("禁用网卡节能",          lambda: self._fix_power_save(codes)),
        ]
        total = len(steps)
        ok_n = 0

        self._log()
        self._log("╔════════════════════════════════════════════════════════╗")
        self._log("║              🔧 开始执行网络优化                      ║")
        self._log("╚════════════════════════════════════════════════════════╝")

        for idx, (name, fn) in enumerate(steps, 1):
            self.after(0, lambda v=idx / total: self.progress.set(v))
            self.after(0, lambda s=f"[{idx}/{total}] {name}…": self._status(s))
            self._log(f"\n  [{idx}/{total}] {name} …")
            try:
                msg = fn()
                if msg:
                    self._log(f"    {ICON_PASS} {msg}")
                    ok_n += 1
                else:
                    self._log(f"    {ICON_INFO} 跳过 (无需操作)")
            except Exception as exc:
                self._log(f"    {ICON_FAIL} 失败: {exc}")

        elapsed = time.time() - t0
        self._log()
        self._log("═" * 58)
        self._log(f"  ✅ 优化完成！  成功 {ok_n}/{total} 项，耗时 {elapsed:.1f} 秒")
        self._log("═" * 58)
        self._log()
        self._log("  💡 强烈建议重启电脑，使所有优化完全生效")
        self._log("  💡 重启后可再次「开始诊断」验证优化效果")
        self._log()

        self.after(0, lambda: self.progress.set(1))
        self.after(0, lambda: self.btn_diag.configure(state="normal"))
        self.after(0, lambda: self.btn_fix.configure(state="normal", text="🔧 一键优化"))
        self.after(0, lambda: self._status(f"优化完成 — {ok_n}/{total} 项成功，建议重启"))
        self.after(0, lambda: self.lbl_time.configure(text=f"优化耗时 {elapsed:.1f}s"))

        self.after(0, lambda: messagebox.showinfo(
            "优化完成",
            f"网络优化已完成 ({ok_n}/{total} 项成功)。\n\n"
            "部分优化需要重启电脑才能生效，\n建议保存工作后重启计算机。",
        ))
        self._busy = False

    # ── fix helpers ───────────────────────────────────────────────────────

    def _fix_flush_dns(self):
        run_cmd("ipconfig /flushdns")
        return "ipconfig DNS 缓存已清除"

    def _fix_flush_dns_ps(self):
        run_ps("Clear-DnsClientCache")
        return "DnsClient 缓存已清除"

    def _fix_dns_server(self, codes):
        if "dns_foreign" not in codes and "dns_slow" not in codes:
            return None
        adapter = run_ps(
            "Get-NetAdapter -Physical | Where-Object {$_.Status -eq 'Up'} "
            "| Select-Object -First 1 -ExpandProperty Name"
        ).strip()
        if not adapter:
            return "未找到活跃的物理网卡，跳过"
        run_cmd(f'netsh interface ip set dns "{adapter}" static 223.5.5.5')
        run_cmd(f'netsh interface ip add dns "{adapter}" 223.6.6.6 index=2')
        return f"{adapter} → DNS 已更改为 223.5.5.5 / 223.6.6.6（阿里 DNS）"

    def _fix_tcp(self, codes):
        if "time_wait" not in codes:
            return None
        run_cmd(
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters" '
            '/v TcpTimedWaitDelay /t REG_DWORD /d 30 /f'
        )
        run_cmd(
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters" '
            '/v MaxUserPort /t REG_DWORD /d 65534 /f'
        )
        return "TcpTimedWaitDelay → 30s, MaxUserPort → 65534 (重启生效)"

    def _fix_ports(self):
        run_cmd("netsh int ipv4 set dynamicport tcp start=1025 num=64510")
        run_cmd("netsh int ipv4 set dynamicport udp start=1025 num=64510")
        return "TCP/UDP 动态端口范围 → 1025‑65535"

    def _fix_winsock(self):
        run_cmd("netsh winsock reset")
        return "Winsock 目录已重置 (重启生效)"

    def _fix_arp(self):
        run_cmd("netsh interface ip delete arpcache")
        return "ARP 缓存已清除"

    def _fix_adapters(self, codes):
        if "adapters" not in codes:
            return None
        disable_kw = ["Wi-Fi Direct", "Sangfor", "TrustAgent"]
        csv = run_ps(
            "Get-NetAdapter | Where-Object {$_.Status -ne 'Up'} "
            "| Select-Object Name,InterfaceDescription "
            "| ConvertTo-Csv -NoTypeInformation"
        )
        disabled = []
        for ln in csv.splitlines():
            if not ln.startswith('"') or "Name" in ln:
                continue
            parts = [p.strip('"') for p in ln.split('","')]
            if len(parts) < 2:
                continue
            name, desc = parts[:2]
            if any(k.lower() in desc.lower() for k in disable_kw):
                run_ps(f"Disable-NetAdapter -Name '{name}' -Confirm:$false")
                disabled.append(name)
        if disabled:
            return f"已禁用 {len(disabled)} 个冗余网卡: {', '.join(disabled)}"
        return None

    def _fix_power_save(self, codes):
        if "power_save" not in codes:
            return None
        run_ps(
            "Get-NetAdapter -Physical | ForEach-Object { "
            "Set-NetAdapterPowerManagement -Name $_.Name "
            "-AllowComputerToTurnOffDevice Disabled -ErrorAction SilentlyContinue }"
        )
        return "已禁用物理网卡的节能关闭功能"

    # ══════════════════════════════════════════════════════════════════════
    #  EXPORT
    # ══════════════════════════════════════════════════════════════════════

    def _on_export(self):
        content = self.output.get("1.0", "end").strip()
        if not content:
            messagebox.showinfo("提示", "暂无诊断数据，请先运行诊断。")
            return
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            initialfile=f"NetGo_Report_{ts}.txt",
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("导出成功", f"报告已保存:\n{path}")
        except Exception as exc:
            messagebox.showerror("导出失败", str(exc))


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

def main():
    app = NetGoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
