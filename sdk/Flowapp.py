"""流式细胞仪（Flow Cytometer）设备 App。"""

import os
import time
import threading
from dataclasses import dataclass, field

from DeviceApp import DeviceApp


@dataclass
class FlowState:
    qdone: bool = False
    flow_url: str = None
    lock: threading.Lock = field(default_factory=threading.Lock)


CONFIG = {
    "productKey": "TaXnsWB6Z7jpedn2",
    "devCode": "CBA8",
    "serverIp": os.getenv("O_DEVICES_SERVER_IP", ""),
    "port": 18831,
}


class FlowApp(DeviceApp):
    def __init__(self):
        super().__init__(CONFIG, FlowState())

    def _handle_sys_topic(self, cmd, serverName, data):
        if cmd == "service" and serverName == "start":
            msg = data.get("msg")
            if msg is None:
                params = data.get("params", {})
                msg = params.get("params", "start reply received")
            self.logInfo(str(msg))

    def _handle_app_topic(self, appName, actType, name, data):
        if appName == "qdata" and actType == "event":
            if name == "flowcytometryDataSave" and data.get("code") == 200:
                print("流式细胞仪中台数据处理完成：")
                self.state.qdone = True
                self.state.flow_url = data["url"]
                print(data)
            elif name == "flowcytometryDataSave" and data.get("code") == 500:
                print("流式细胞仪数据错误：")


if __name__ == "__main__":
    app = FlowApp()
    app.init()
    time.sleep(2)
    app.getOnline()
