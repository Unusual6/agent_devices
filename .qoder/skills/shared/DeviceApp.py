"""设备应用公共基类 —— 提取各设备 App 的通用逻辑。"""

import time
import threading
from dataclasses import dataclass, field
from typing import Optional

import shared.gatewaySDKV2 as gatewaySDKV2


class DeviceApp:
    """所有设备 App 的基类，封装 MQTT 连接、topic 解析、在线状态、服务调用等公共逻辑。

    子类只需：
    1. 提供 config 字典（productKey / devCode / serverIp / port）
    2. 提供 state dataclass 实例
    3. 按需 override _handle_sys_topic / _handle_app_topic
    """

    def __init__(self, config: dict, state):
        self.config = config
        self.state = state
        self.Online = False

    # ── 连接初始化 ──────────────────────────────────────────

    def init(self):
        """构造订阅 topic 并初始化 gatewaySDKV2 连接。"""
        devtopic = (
            "/sys/"
            + self.config["productKey"]
            + "/"
            + self.config["devCode"]
            + "/s/#"
        )
        gatewaySDKV2.init(
            self.config["serverIp"],
            self.config["port"],
            devtopic,
            self.onsub,
        )

    # ── 命令分发 ────────────────────────────────────────────

    def cmdInfo(self, cmd, data):
        if cmd == "connect":
            self.getOnline()
        if cmd == "start":
            self.sendService("start", data)

    # ── 在线状态 ────────────────────────────────────────────

    def getOnline(self) -> bool:
        time.sleep(5)
        return self.Online

    def wait_until_online(self, timeout: float = 8.0, interval: float = 0.5) -> bool:
        """主动等待设备 online 事件，直到超时。

        诊断日志会在以下情况输出提示：
          - MQTT 服务器地址为空（O_DEVICES_SERVER_IP 未设置）
          - 超时前从未收到任何 online 事件
        """
        # 快速诊断：serverIp 为空则 MQTT 不可能连接成功
        server_ip = self.config.get("serverIp", "")
        if not server_ip:
            self.logInfo(
                "⚠️ O_DEVICES_SERVER_IP 环境变量未设置，MQTT 无法连接！\n"
                "   请执行: export O_DEVICES_SERVER_IP=<设备服务器IP>"
            )

        deadline = time.time() + timeout
        checked_at_least_once = False
        while time.time() < deadline:
            if self.Online:
                return True
            checked_at_least_once = True
            time.sleep(interval)

        if checked_at_least_once and not self.Online:
            self.logInfo(
                f"❌ 设备 {self.config.get('devCode','?')[:12]}... 在 {timeout}s 内未上线。\n"
                f"   可能原因:\n"
                f"   1) O_DEVICES_SERVER_IP 未设置或错误 → 当前值: '{server_ip}'\n"
                f"   2) 设备未通电或网络不通\n"
                f"   3) MQTT 端口 {self.config.get('port','?')} 被防火墙拦截\n"
                f"   4) productKey/devCode 不匹配"
            )
        return self.Online

    def is_online(self) -> bool:
        return self.Online

    # ── 服务调用 ────────────────────────────────────────────

    def sendService(self, serviceName: str, param: dict):
        if not self.Online:
            self.logInfo("设备离线，无法控制")
            return None
        baseTopic = (
            "/sys/"
            + self.config["productKey"]
            + "/"
            + self.config["devCode"]
        )
        serviceMethod = "thing.service."
        topicName = baseTopic + "/c/service/" + serviceName
        payload = {
            "id": "dev_" + str(time.time()),
            "method": serviceMethod + serviceName,
            "params": param,
        }
        gatewaySDKV2.publish(topicName, payload)

    # ── 日志 ────────────────────────────────────────────────

    @staticmethod
    def logInfo(msg):
        print("消息:" + str(msg))

    # ── Topic 解析框架 ──────────────────────────────────────

    def onsub(self, topicName, data):
        """公共回调入口 —— 解析 topic 并分发到 _handle_sys_topic / _handle_app_topic。"""
        topics = topicName.split("/")

        # /app/ 应用消息
        if topicName.startswith("/app/"):
            if len(topics) < 6:
                self.logInfo("应用主题异常")
                return
            self._handle_app_topic(topics[3], topics[4], topics[5], data)
            return

        # /sys/ 设备消息
        if topicName.startswith("/sys/"):
            if len(topics) <= 6:
                self.logInfo("设备异常回复")
                return
            cmd = topics[5]
            serverName = topics[6].replace("_reply", "")

            # online 事件统一处理
            if cmd == "event" and serverName == "online":
                online = data["params"]["online"]
                if online == 1:
                    self.Online = True
                    self.logInfo("设备在线")
                elif online == 0:
                    self.Online = False
                    self.logInfo("设备离线")
                return

            # 其它事件/服务回复交给子类
            self._handle_sys_topic(cmd, serverName, data)

    def _handle_sys_topic(self, cmd, serverName, data):
        """处理 /sys/ 下的设备特有服务回复/事件，子类按需 override。"""

    def _handle_app_topic(self, appName, actType, name, data):
        """处理 /app/ 下的应用事件，子类按需 override。"""
