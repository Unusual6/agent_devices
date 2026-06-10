"""分光光度计（Spectrometer）设备 App。"""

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
class SpectState:
    qdone: bool = False
    selftest: bool = False
    standard: bool = False
    placeReferenceSample: bool = False
    placeTestSample: bool = False
    spect_url: str = None
    lock: threading.Lock = field(default_factory=threading.Lock)


CONFIG = {
    "productKey": "KnDb4bYcEiinQy4H",
    "devCode": "3900",
    "serverIp": os.getenv("O_DEVICES_SERVER_IP", ""),
    "port": 18831,
}


class SpectrometerApp(DeviceApp):
    def __init__(self):
        super().__init__(CONFIG, SpectState())

    def _handle_sys_topic(self, cmd, serverName, data):
        if cmd == "service":
            if serverName == "start":
                msg = data.get("msg", "")
                self.logInfo(msg)
            elif serverName == "startupSelftest" and data.get("code") == 0:
                self.state.selftest = True
                self.logInfo("startupSelftest ===== onsub done")
            elif serverName == "baselineCalibrate" and data.get("code") == 0:
                self.state.standard = True
                self.logInfo("baselineCalibrate ===== onsub done")
            elif serverName == "placeReferenceSample" and data.get("code") == 0:
                self.state.placeReferenceSample = True
                self.logInfo("placeReferenceSample ===== onsub done")
            elif serverName == "placeTestSample" and data.get("code") == 0:
                self.state.placeTestSample = True
                self.logInfo("placeTestSample ===== onsub done")

    def _handle_app_topic(self, appName, actType, name, data):
        if appName == "qdata" and actType == "event":
            if name == "spectrometerDataSave" and data.get("code") == 200:
                print("光谱仪数据中台数据处理完成：")
                self.state.qdone = True
                self.state.spect_url = data["url"]
                print(data)
            elif name == "spectrometerDataSave" and data.get("code") == 500:
                print("光谱仪数据错误：")


if __name__ == "__main__":
    app = SpectrometerApp()
    app.init()
    time.sleep(2)
    app.getOnline()
