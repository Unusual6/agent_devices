"""洗板机（LHC Washer）设备 App。"""

import os
import time
import threading
from dataclasses import dataclass, field

from DeviceApp import DeviceApp


@dataclass
class WasherState:
    done: bool = False
    lock: threading.Lock = field(default_factory=threading.Lock)


CONFIG = {
    "productKey": "AthdQ6TRDDPmKMdB",
    "devCode": "LHC",
    "serverIp": os.getenv("O_DEVICES_SERVER_IP", ""),
    "port": 18831,
}


class LHCApp(DeviceApp):
    def __init__(self):
        super().__init__(CONFIG, WasherState())

    def _handle_sys_topic(self, cmd, serverName, data):
        if cmd == "service" and serverName == "executeDeviceService":
            msg = data["params"]["message"]
            if msg == "wash_complete":
                self.state.done = True
            self.logInfo(msg)


if __name__ == "__main__":
    import threading
    app = LHCApp()
    t = threading.Thread(target=app.init)
    t.start()
    app.wait_until_online()
