"""酶标仪（ELISA / Microplate Reader）设备 App。"""

import os
import sys
import time
import threading
from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path

# ── 加载 .env ───────────────────────────────────
from dotenv import load_dotenv, find_dotenv; load_dotenv(find_dotenv(raise_error_if_not_found=False))

# Add skills root directory to path for shared imports
_skills_root = Path(__file__).parent.parent.parent  # .qoder/skills
if str(_skills_root) not in sys.path:
    sys.path.insert(0, str(_skills_root))

# Import from shared dependencies
import shared.gatewaySDKV2 as gatewaySDKV2
# Import from shared dependencies
from shared.DeviceApp import DeviceApp


@dataclass
class ElisaState:
    online: bool = False
    elisa_url: Optional[str] = None
    current_exam_id: Optional[str] = None
    lock: threading.Lock = field(default_factory=threading.Lock)


# 多设备配置 —— key 为设备别名，也作为 sendService 的 serviceName
CONFIG = {
    "synergyLx": {
        "productKey": "KbdFFK4FBZtSF3Hx",
        "devCode": "CBD108CEC77724073B1BDB286E79B9463",
        "serverIp": os.getenv("O_DEVICES_SERVER_IP", ""),
        "port": 18831,
    },
    "synergyH1": {
        "productKey": "KbdFFK4FBZtSF3Hx",
        "devCode": "CBD108CEC77724073B1BDB286E79B9463",
        "serverIp": os.getenv("O_DEVICES_SERVER_IP", ""),
        "port": 18831,
    },
    "bj_synergyH1": {
        "productKey": "KbdFFK4FBZtSF3Hx",
        "devCode": "CBD108CEC77724073B1BDB286E79B9463",
        "serverIp": os.getenv("O_DEVICES_SERVER_IP", ""),
        "port": 18831,
    },
}


class ElisaApp(DeviceApp):
    """酶标仪支持多设备配置，需 override init / sendService 以按 device_name 选择配置。"""

    def __init__(self):
        super().__init__(CONFIG["synergyLx"], ElisaState())
        self._device_name = "synergyLx"

    def init(self, device_name: str = "synergyLx"):
        self._device_name = device_name
        self.config = CONFIG[device_name]
        super().init()

    def sendService(self, serviceName: str, param: dict):
        """override: serviceName 同时作为 config 的 key 来确定目标设备。"""
        if not self.Online:
            self.logInfo("设备离线，无法控制")
            return None
        device_cfg = CONFIG[serviceName]
        baseTopic = (
            "/sys/"
            + device_cfg["productKey"]
            + "/"
            + device_cfg["devCode"]
        )
        serviceMethod = "thing.service."
        topicName = baseTopic + "/c/service/" + serviceName
        payload = {
            "id": "dev_" + str(time.time()),
            "method": serviceMethod + serviceName,
            "params": param,
        }
        gatewaySDKV2.publish(topicName, payload)

    def _handle_sys_topic(self, cmd, serverName, data):
        if cmd == "service" and serverName == "start":
            msg = data.get("msg", "")
            self.logInfo(msg)

    def _handle_app_topic(self, appName, actType, name, data):
        if appName == "qdata" and actType == "event":
            if name == "elisaDataSave":
                exam_id = data.get("examId")
                with self.state.lock:
                    cur = self.state.current_exam_id
                    if cur is not None and exam_id is not None and str(exam_id) != str(cur):
                        self.logInfo(f"忽略非当前实验的酶标回调 examId={exam_id} current={cur}")
                        return
                if data.get("code") == 200:
                    self.logInfo("酶标仪数据中台处理数据完成")
                    print(data)
                    url = data.get("url")
                    with self.state.lock:
                        self.state.elisa_url = url if url else "error"
                else:
                    self.logInfo("酶标仪数据处理失败")
                    print(data)
                    with self.state.lock:
                        self.state.elisa_url = "error"
            elif name == "granulometerDataSave" and data.get("code") == 200:
                print("粒径分析仪数据中台数据处理完成：")
                print(data)
            elif name == "granulometerDataSave":
                print("粒径仪数据处理失败：", data)


if __name__ == "__main__":
    import threading
    app = ElisaApp()
    t = threading.Thread(target=app.init)
    t.start()
    app.wait_until_online()
