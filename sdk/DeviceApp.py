"""设备应用公共基类 —— 提取各设备 App 的通用逻辑。"""

import time
import threading
from dataclasses import dataclass, field
from typing import Optional

import gatewaySDKV2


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
        """主动探测并等待设备 online 事件，直到超时。"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.Online:
                return True
            time.sleep(interval)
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
