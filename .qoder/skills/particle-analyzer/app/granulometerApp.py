"""粒径分析仪（Granulometer / DLS）设备 App。"""

import sys
from pathlib import Path

# Add skills root directory to path for shared imports
_skills_root = Path(__file__).parent.parent.parent  # .qoder/skills
if str(_skills_root) not in sys.path:
    sys.path.insert(0, str(_skills_root))
import os
import time
import threading
from dataclasses import dataclass, field

# Import from shared dependencies
from shared.DeviceApp import DeviceApp


@dataclass
class DLSState:
    done: bool = False
    dls_url: str = None
    lock: threading.Lock = field(default_factory=threading.Lock)


CONFIG = {
    "productKey": "d4bEH57y3sPsE8tD",
    "devCode": "A31D",
    "serverIp": os.getenv("O_DEVICES_SERVER_IP", ""),
    "port": 18831,
}


class GranulometerApp(DeviceApp):
    def __init__(self):
        super().__init__(CONFIG, DLSState())

    def _handle_sys_topic(self, cmd, serverName, data):
        if cmd == "service" and serverName == "start":
            msg = data.get("msg")
            if msg is None:
                msg = data.get("params") if isinstance(data, dict) else None
            if msg is None:
                msg = f"start_reply code={data.get('code')}" if isinstance(data, dict) else str(data)
            self.logInfo(str(msg))

    def _handle_app_topic(self, appName, actType, name, data):
        if appName == "qdata" and actType == "event":
            if name == "granulometerDataSave" and data.get("code") == 200:
                self.state.done = True
                self.state.dls_url = data["url"]
                print("粒径分析仪数据中台数据处理完成：dls_state.done")
                print(data)
            elif name == "granulometerDataSave" and data.get("code") == 500:
                print("粒径分析仪数据错误：")


if __name__ == "__main__":
    app = GranulometerApp()
    app.init()
    time.sleep(2)
    app.getOnline()
