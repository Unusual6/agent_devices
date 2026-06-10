"""IoT 网关 SDK —— 封装 MQTT 多设备连接与消息路由。"""

import time

import MqttClient

client = None
functions = {}


class IOTSDK:
    def __init__(self, host, port, productKey, devCode, topics, functionc):
        self.functionc = functionc
        clientId = "app_" + str(time.time())
        LagaAppKey = "B2DC6B3D8DCE4D8DB8A71B38D346CA97"
        LagaSecret = "i4HZG0mZJMQKNWUNYDGMjj1g1gIhLrenGkHCMKLDR5w"
        appTopic = "/app/" + LagaAppKey + "/#"

        self.sendOnline = productKey is not None and devCode is not None
        self.productKey = productKey
        self.devCode = devCode
        self.topics = topics
        topics.append(appTopic)

        self.mqttClient = MqttClient.MqttClient(
            host, port, clientId, LagaAppKey, LagaSecret,
            topics, functionc, self.subscribed,
        )
        self.mqttClient.connect()

    def subscribed(self):
        if self.sendOnline:
            baseTopic = "/sys/" + self.productKey + "/" + self.devCode
            topicName = baseTopic + "/o/service/property/get"
            payload = {
                "id": "dev_" + str(time.time()),
                "method": "thing.service.property.get",
                "params": {},
            }
            self.mqttClient.publish(topicName, payload)

    def close(self):
        self.mqttClient.close()

    def subscribe(self, topic):
        self.mqttClient.subscribe(topic)
        if topic not in self.topics:
            self.topics.append(topic)

    def unsubscribe(self, topic):
        self.mqttClient.unsubscribe(topic)
        if topic in self.topics:
            self.topics.remove(topic)

    def publish(self, topic, msg):
        self.mqttClient.publish(topic, msg)


def init(host, port, topic, functionc):
    global client, functions
    functions[topic] = functionc
    if client is None:
        tps = []
        strs = topic.split("/")
        productKey = strs[2] if len(strs) > 3 else None
        devCode = strs[3] if len(strs) > 3 else None
        tps.append(topic)
        client = IOTSDK(host, port, productKey, devCode, tps, onBackCall)
        client.mqttClient.run_forever()
    else:
        client.subscribe(topic)


def onBackCall(topic, msg):
    global functions
    if topic.startswith("/app/"):
        for key in functions:
            functions[key](topic, msg)
    if topic.startswith("/sys/"):
        for key in functions:
            tmp = key.replace("/#", "")
            if tmp in topic:
                functions[key](topic, msg)


def publish(topic, data):
    global client
    if client is not None:
        client.publish(topic, data)
    else:
        print("Laga客户端未初始化：")


def close(topic):
    global client, functions
    if client is not None:
        client.unsubscribe(topic)
        functions.pop(topic, None)


if __name__ == "__main__":
    topics = ["/sys/rx8HhkWQ337sCAFB/Y879/s/#"]
    init("101.52.216.165", 18831, topics)
