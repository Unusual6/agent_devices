"""酶标仪（Microplate Reader）实验执行步骤。

标准接口：``run(params) -> dict``
被 ``laga_device.run_device_node`` 通过 importlib 动态加载调用。

执行流程：
  1. 创建 ElisaApp 实例并初始化 MQTT 连接
  2. 等待设备上线
  3. 发送实验参数到设备
  4. 等待数据中台回调（elisaDataSave 事件）
  5. 返回执行结果
"""

import time
import threading
from typing import Any, Dict, Optional

from elisaApp import ElisaApp, CONFIG

# 默认超时：5 分钟（部分 ELISA 实验读板 + 数据处理可能较慢）
DEFAULT_TIMEOUT = 300


def run(params: dict, timeout: float = DEFAULT_TIMEOUT) -> dict:
    """执行酶标仪实验。

    Args:
        params: 设备参数字典，可包含：
            - read_mode: 读取模式 (absorbance/fluorescence/luminescence)
            - wavelength_primary: 主波长 (nm)
            - wavelength_reference: 参比波长 (nm)
            - plate_type: 板型 (96-well / 384-well)
            - protocol: 实验协议 (ELISA / MTT / BCA 等)
            - shaking: 振荡参数
            - temperature: 温度控制
            - target_analyte: 目标分子
            - device_alias: 设备别名 (synergyLx / synergyH1 / bj_synergyH1)
        timeout: 等待实验完成的最长时间（秒）

    Returns:
        dict 标准返回格式：
            - success: bool  — 是否执行成功
            - device: str    — 设备标识
            - params: dict   — 使用的参数
            - result: Any    — 设备返回的结果数据（如 elisa_url）
            - error: str|None — 错误信息
    """
    device_name = "microplate-reader"
    app = None

    try:
        # ── 1. 确定设备别名 ──────────────────────────────────
        device_alias = params.get("device_alias", "synergyLx")
        if device_alias not in CONFIG:
            print(f"[steps] ⚠️ 未知设备别名 '{device_alias}'，回退到 'synergyLx'")
            device_alias = "synergyLx"

        print(f"[steps] 酶标仪启动，设备别名: {device_alias}")

        # ── 2. 创建并初始化设备 App ────────────────────────
        app = ElisaApp()
        init_thread = threading.Thread(
            target=app.init, args=(device_alias,), daemon=True
        )
        init_thread.start()
        connected = app.wait_until_connected(timeout=15)
        # 等待设备上线
        if not connected:
            return {
                "success": False,
                "connected": connected,
                "device": device_name,
                "params": params,
                "result": None,
                "error": f"设备 {device_alias} 连接超时，未能上线",
            }

        print(f"[steps] 酶标仪 {device_alias} 已上线")


        # ── 3. 发送实验参数到设备 ────────────────────────────
        # 构建设备可识别的参数格式
        service_params = _build_service_params(params)
        print(f"[steps] 发送实验参数: {service_params}")
        app.sendService(device_alias, service_params)

        # ── 4. 重置状态，准备接收回调 ────────────────────────
        with app.state.lock:
            app.state.elisa_url = None
            app.state.current_exam_id = service_params.get("examId")

        # ── 5. 等待数据中台完成回调 ──────────────────────────
        # elisaDataSave 事件会设置 state.elisa_url
        deadline = time.time() + timeout
        while time.time() < deadline:
            with app.state.lock:
                if app.state.elisa_url is not None:
                    break
            time.sleep(1)

        with app.state.lock:
            elisa_url = app.state.elisa_url

        # ── 6. 判断执行结果 ──────────────────────────────────
        if elisa_url is None:
            return {
                "success": False,
                "connected": connected,
                "device": device_name,
                "params": params,
                "result": None,
                "error": f"实验执行超时 ({timeout}s)，未收到完成信号",
            }

        if elisa_url == "error":
            return {
                "success": False,
                "connected": connected,
                "device": device_name,
                "params": params,
                "result": None,
                "error": "酶标仪数据处理失败（数据中台返回错误）",
            }

        print(f"[steps] 酶标仪实验完成，数据 URL: {elisa_url}")
        return {
            "success": True,
            "connected": connected,
            "device": device_name,
            "params": params,
            "result": {
                "elisa_url": elisa_url,
                "device_alias": device_alias,
                "protocol": params.get("protocol", "unknown"),
                "target_analyte": params.get("target_analyte", ""),
            },
            "error": None,
        }

    except Exception as e:
        print(f"[steps] 酶标仪执行异常: {e}")
        return {
            "success": False,
            "connected": connected,
            "device": device_name,
            "params": params,
            "result": None,
            "error": str(e),
        }


def _build_service_params(params: dict) -> dict:
    """将前端参数转换为设备可识别的服务参数格式。

    Args:
        params: 前端提取的参数（read_mode, wavelength_primary 等）

    Returns:
        设备 SDK 可识别的参数字典
    """
    service_params = {}

    # 读取模式
    if "read_mode" in params:
        service_params["readMode"] = params["read_mode"]

    # 波长
    if "wavelength_primary" in params:
        wl = params["wavelength_primary"]
        # 处理 "450 nm" 或 450 两种格式
        if isinstance(wl, str):
            wl = wl.replace(" nm", "").strip()
        service_params["warelength"] = int(wl) if wl else 450

    if "wavelength_reference" in params:
        wl = params["wavelength_reference"]
        if wl is not None:
            if isinstance(wl, str):
                wl = wl.replace(" nm", "").strip()
            if wl:
                service_params["wavelengthReference"] = int(wl)

    # 板型
    if "plate_type" in params:
        pt = params["plate_type"]
        if isinstance(pt, str):
            pt = pt.replace("-well", "").strip()
        service_params["plateType"] = pt

    # 振荡参数
    if "shaking" in params:
        shaking = params["shaking"]
        if isinstance(shaking, dict):
            service_params["shaking"] = shaking
        elif isinstance(shaking, str):
            service_params["shaking"] = {"mode": shaking}

    # 温度控制
    if "temperature" in params:
        temp = params["temperature"]
        if temp == "off" or temp == "room temperature":
            service_params["temperature"] = "off"
        else:
            service_params["temperature"] = temp

    # 实验协议
    if "protocol" in params:
        service_params["protocol"] = params["protocol"]

    # 目标分子
    if "target_analyte" in params:
        service_params["targetAnalyte"] = params["target_analyte"]

    # 透传其他参数
    skip_keys = {
        "read_mode", "wavelength_primary", "wavelength_reference",
        "plate_type", "shaking", "temperature", "protocol",
        "target_analyte", "device_alias", "exam_id",
    }
    for k, v in params.items():
        if k not in skip_keys and k not in service_params:
            service_params[k] = v

    return service_params


# ── 设备在线检测 ──────────────────────────────────

DEFAULT_ONLINE_TIMEOUT = 15


def check_device_online(
    device_alias: str = "synergyLx",
    timeout: float = DEFAULT_ONLINE_TIMEOUT,
) -> dict:
    """独立测试设备是否在线 — 不发送实验指令，仅检查连接状态。

    用法:
        >>> result = check_device_online("synergyLx")
        >>> print(result)

    Args:
        device_alias: 设备别名 (synergyLx / synergyH1 / bj_synergyH1)
        timeout: 等待上线的最大时间（秒）

    Returns:
        dict:
            - success: bool         — 设备是否在线
            - device: str           — 设备别名
            - online: bool          — 在线状态
            - elapsed_ms: int       — 从初始化到上线/超时的耗时（毫秒）
            - error: str|None       — 错误信息
    """
    if device_alias not in CONFIG:
        return {
            "success": False,
            "device": device_alias,
            "online": False,
            "elapsed_ms": 0,
            "error": f"未知设备别名 '{device_alias}'，可用: {list(CONFIG.keys())}",
        }

    app = None
    t0 = time.time()

    try:
        # ── MQTT 连接预检 ──────────────────────────────
        server_ip = CONFIG[device_alias].get("serverIp", "")
        if not server_ip:
            print("[check_online] ⚠️ O_DEVICES_SERVER_IP 未设置！")
            print("[check_online]   请执行: export O_DEVICES_SERVER_IP=<设备服务器IP>")

        print(f"[check_online] 检测设备 '{device_alias}' 在线状态...")
        print(f"[check_online]   serverIp: {server_ip or '(空!)'}")
        print(f"[check_online]   port:     {CONFIG[device_alias].get('port')}")
        print(f"[check_online]   devCode:  {CONFIG[device_alias].get('devCode','')[:20]}...")

        app = ElisaApp()
        init_thread = threading.Thread(
            target=app.init, args=(device_alias,), daemon=True
        )
        init_thread.start()

        # 等待 MQTT 连接建立 + subscribed 回调发送 property.get
        time.sleep(5)

        # 诊断 MQTT 层连接状态
        try:
            from shared import gatewaySDKV2 as gw
            gw_info = gw.get_server_info()
            print(f"[check_online] MQTT 连接状态: connected={gw_info['connected']}, "
                  f"host={gw_info['host']}:{gw_info['port']}")
        except Exception:
            pass

        online = app.wait_until_online(timeout=timeout)
        elapsed = int((time.time() - t0) * 1000)

        if online:
            print(f"[check_online] ✅ 设备 '{device_alias}' 在线 (耗时 {elapsed}ms)")
        else:
            print(f"[check_online] ❌ 设备 '{device_alias}' 超时未上线 (耗时 {elapsed}ms, timeout={timeout}s)")

        return {
            "success": online,
            "device": device_alias,
            "online": online,
            "elapsed_ms": elapsed,
            "error": None if online else f"设备连接超时 ({timeout}s)，未能上线",
        }

    except Exception as e:
        elapsed = int((time.time() - t0) * 1000)
        print(f"[check_online] ❌ 检测异常: {e}")
        return {
            "success": False,
            "device": device_alias,
            "online": False,
            "elapsed_ms": elapsed,
            "error": f"检测过程异常: {str(e)}",
        }


# ── 命令行测试入口 ────────────────────────────────

def main():
    """CLI 测试入口：独立验证设备是否在线。

    用法:
        python steps.py                           # 默认 synergyLx
        python steps.py synergyH1                 # 指定设备
        python steps.py synergyH1 --timeout 30    # 指定超时
        python steps.py --list                    # 列出可用设备
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="酶标仪设备在线检测工具",
    )
    parser.add_argument(
        "device", nargs="?", default="synergyLx",
        help=f"设备别名 (默认: synergyLx)，可选: {', '.join(CONFIG.keys())}",
    )
    parser.add_argument(
        "--timeout", "-t", type=float, default=DEFAULT_ONLINE_TIMEOUT,
        help=f"连接超时时间（秒，默认: {DEFAULT_ONLINE_TIMEOUT}）",
    )
    parser.add_argument(
        "--list", "-l", action="store_true",
        help="列出所有可用设备别名",
    )

    args = parser.parse_args()

    if args.list:
        print("\n可用设备别名:")
        for name, cfg in CONFIG.items():
            print(f"  • {name}")
            print(f"    productKey: {cfg['productKey']}")
            print(f"    devCode:    {cfg['devCode'][:20]}...")
            print(f"    serverIp:   {cfg['serverIp'] or '(未设置)'}")
            print()
        return

    result = check_device_online(args.device, timeout=args.timeout)

    print(f"检测结果")
    print(f"{'='*50}")
    print(f"设备:     {result['device']}")
    print(f"在线:     {'✅ 是' if result['online'] else '❌ 否'}")
    print(f"耗时:     {result['elapsed_ms']}ms")
    if result["error"]:
        print(f"错误:     {result['error']}")
    print()


if __name__ == "__main__":
    main()
