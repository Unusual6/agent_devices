"""昨非移液站（ZuoFei）设备 App。"""

import sys
from pathlib import Path

# Add skills root directory to path for shared imports
_skills_root = Path(__file__).parent.parent.parent  # .qoder/skills
if str(_skills_root) not in sys.path:
    sys.path.insert(0, str(_skills_root))
import os
import re
import time
import threading
from dataclasses import dataclass, field

# Import from shared dependencies
import shared.gatewaySDKV2 as gatewaySDKV2
# Import from shared dependencies
from shared.DeviceApp import DeviceApp


@dataclass
class ZFState:
    status: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)


CONFIG = {
    "productKey": "rx8HhkWQ337sCAFB",
    "devCode": "Y879",
    "serverIp": os.getenv("O_DEVICES_SERVER_IP", ""),
    "port": 18831,
}


class ProgramManager:
    def __init__(self):
        self.program_list = []


program_manager = ProgramManager()


def extract_params_to_dict(param_str):
    """正则匹配 {} 内的所有内容，按顺序生成编号键。"""
    pattern = r"\{(.*?)\}"
    values = re.findall(pattern, param_str)
    values = [v.strip() for v in values if v.strip()]
    return {f"{i+1}": val for i, val in enumerate(values)}


class ZuofeiApp(DeviceApp):
    def __init__(self):
        super().__init__(CONFIG, ZFState())

    def cmdInfo(self, cmd, data):
        if cmd == "connect":
            self.getOnline()
        elif cmd == "start":
            self.sendService("start", {})
        elif cmd == "stop":
            self.sendService("stop", {})
        elif cmd == "getlist":
            self.sendService("getlist", {})
        elif cmd == "select_exe":
            self.sendService("select_exe", {"exe": data})
        elif cmd == "check_status":
            self.sendService("check_status", {})

    def sendService(self, serviceName, param):
        """override: 保留原有 key/data 构造 params 的兼容逻辑。"""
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

    def _handle_sys_topic(self, cmd, serverName, data):
        if cmd != "service":
            return
        if serverName == "start":
            self.logInfo("启动成功")
        elif serverName == "stop":
            self.logInfo("停止成功")
        elif serverName == "check_status":
            self.logInfo("获取状态成功")
            print("状态:-----", data)
            params_val = data["params"]["params"]
            if params_val == 1:
                self.logInfo("设备停止")
                self.state.status = 1
            elif params_val == -1:
                self.logInfo("设备未启动")
                self.state.status = -1
            elif params_val == 0:
                self.logInfo("设备运行中")
                self.state.status = 0
        elif serverName == "getlist":
            self.logInfo("获取脚本成功")
            print(data["params"]["params"])
            program_list = extract_params_to_dict(data["params"]["params"])
            program_manager.program_list = program_list
            self.logInfo(f"程序列表更新：{program_manager.program_list} 时间：{time.time()}")


if __name__ == "__main__":
    import threading
    app = ZuofeiApp()
    t = threading.Thread(target=app.init)
    t.start()
    app.wait_until_online()
