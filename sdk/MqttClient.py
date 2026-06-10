import time
import json
import threading
import signal
import paho.mqtt.client as mqtt

class MqttClient:
    def __init__(self, broker: str, port: int, client_id: str,
                 username: str, password: str, topics,
                 msg_callback, subscribed_callback):
        # 基础配置
        self.broker = broker
        self.port = port
        self.client_id = client_id
        self.username = username
        self.password = password

        # 主题标准化
        self.topics = [topics] if isinstance(topics, str) else list(topics)

        # 回调函数
        self.msg_callback = msg_callback if callable(msg_callback) else None
        self.subscribed_callback = subscribed_callback if callable(subscribed_callback) else None

        # MQTT客户端初始化
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            protocol=mqtt.MQTTv311
        )

        # 认证 + 官方原生自动重连（1~30秒退避重连）
        self.client.username_pw_set(username, password)
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)

        # 注册回调
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

        # 状态控制
        self.connected = False
        self.running = True  # 程序运行标志（保活核心）
        self.loop_started = False

    def connect(self) -> None:
        """连接并启动MQTT循环（非阻塞）"""
        try:
            if not self.loop_started:
                self.client.connect(self.broker, self.port, keepalive=60)
                self.client.loop_start()  # 后台网络循环
                self.loop_started = True
                print("[MQTT] 客户端启动完成，开始监听消息...")
        except Exception as e:
            print(f"[MQTT] 连接异常: {str(e)}")

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self.connected = True
            print("[MQTT] ✅ 连接成功")
            self._subscribe_all_topics()
        else:
            self.connected = False
            print(f"[MQTT] ❌ 连接失败，错误码: {rc}")

    def _on_disconnect(self, client, userdata, rc, properties=None):
        self.connected = False
        if rc == 0:
            print("[MQTT]  主动断开连接")
        else:
            print(f"[MQTT] ❌ 意外断开，自动重连中...")

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            # 守护线程处理消息，不阻塞MQTT循环
            thread = threading.Thread(
                target=self._handle_message,
                args=(msg.topic, payload),
                daemon=True
            )
            thread.start()
        except Exception as e:
            print(f"[MQTT] 消息解析失败: {e}")

    def _handle_message(self, topic: str, msg):
        print(f"[MQTT]  收到消息 | 主题: {topic} | 内容: {msg}")
        if callable(self.msg_callback):
            self.msg_callback(topic, msg)
          
    def _subscribe_all_topics(self):
        for topic in self.topics:
            self.client.subscribe(topic)
            print(f"[MQTT] 已订阅主题: {topic}")
        if callable(self.subscribed_callback):
            self.subscribed_callback()

    def subscribe(self, topic: str, qos: int = 0) -> None:
        """订阅新主题；若已连接则立即下发 SUBSCRIBE，并维护 self.topics。"""
        if topic in self.topics:
            return
        self.topics.append(topic)
        if self.connected:
            self.client.subscribe(topic, qos=qos)
            print(f"[MQTT] 已订阅主题: {topic}")

    def unsubscribe(self, topic: str) -> None:
        """取消订阅主题，并维护 self.topics。"""
        if topic in self.topics:
            self.topics.remove(topic)
        if self.connected:
            self.client.unsubscribe(topic)
            print(f"[MQTT] 已取消订阅: {topic}")

    def publish(self, topic: str, msg: dict, qos: int = 0) -> None:
        if not self.connected:
            print("[MQTT] ❌ 未连接，消息发送失败")
            return
        json_str = json.dumps(msg, ensure_ascii=False)
        print(f"[MQTT] 📤 发送消息 | 主题: {topic}")
        self.client.publish(topic, json_str, qos=qos)

    def run_forever(self):
        """永久运行保活；SIGINT 仅在主线程注册（子线程调用 signal 会报错）。"""
        print("[MQTT] 客户端已永久运行")
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGINT, self.close)
            print("[MQTT] 按 Ctrl+C 退出")
        # 保活循环（后台 init 线程同样依赖此循环维持 MQTT 连接）
        while self.running:
            time.sleep(1)

    def close(self, signum=None, frame=None):
        """优雅关闭"""
        self.running = False
        self.connected = False
        try:
          self.client.loop_stop()
          self.client.disconnect()
          print("\n[MQTT] ✅ 客户端已安全关闭")
        except Exception as e:
           print("关闭异常")