#! /usr/bin/env python
# -*- coding:utf-8 -*-
import websocket
import datetime
import hashlib
import base64
import hmac
import json
from urllib.parse import urlencode
import time
import ssl
from wsgiref.handlers import format_date_time
from datetime import datetime
from time import mktime
import _thread as thread
import os
from pydub import AudioSegment
import time
import rospy
from std_msgs.msg import String
from dotenv import load_dotenv

# Load secrets from catkin_ws/src/.env
_env_path = os.path.join(os.path.dirname(
    __file__), '..', '..', '..', '..', '..', '..', '.env')
load_dotenv(os.path.abspath(_env_path))

STATUS_FIRST_FRAME = 0  # First frame flag
STATUS_CONTINUE_FRAME = 1  # Middle frame flag
STATUS_LAST_FRAME = 2  # Last frame flag


class Ws_Param(object):
    # Initialise WebSocket parameters
    def __init__(self, APPID, APIKey, APISecret, Text):
        self.APPID = APPID
        self.APIKey = APIKey
        self.APISecret = APISecret
        self.Text = Text

        # Common parameters
        self.CommonArgs = {"app_id": self.APPID}
        # Business parameters — see XFei console for more voice options
        self.BusinessArgs = {
            "aue": "raw", "auf": "audio/L16;rate=16000", "vcn": "aisjiuxu", "tte": "utf8"}
        self.Data = {"status": 2, "text": str(
            base64.b64encode(self.Text.encode('utf-8')), "UTF8")}

    # Build WebSocket URL with HMAC-SHA256 auth signature

    def create_url(self):
        url = 'wss://tts-api.xfyun.cn/v2/tts'
        # Generate RFC1123 timestamp
        now = datetime.now()
        date = format_date_time(mktime(now.timetuple()))

        # Build signature origin string
        signature_origin = "host: " + "ws-api.xfyun.cn" + "\n"
        signature_origin += "date: " + date + "\n"
        signature_origin += "GET " + "/v2/tts " + "HTTP/1.1"
        # HMAC-SHA256 encryption
        signature_sha = hmac.new(self.APISecret.encode('utf-8'), signature_origin.encode('utf-8'),
                                 digestmod=hashlib.sha256).digest()
        signature_sha = base64.b64encode(
            signature_sha).decode(encoding='utf-8')

        authorization_origin = "api_key=\"%s\", algorithm=\"%s\", headers=\"%s\", signature=\"%s\"" % (
            self.APIKey, "hmac-sha256", "host date request-line", signature_sha)
        authorization = base64.b64encode(
            authorization_origin.encode('utf-8')).decode(encoding='utf-8')
        # Combine auth params into dict
        v = {
            "authorization": authorization,
            "date": date,
            "host": "ws-api.xfyun.cn"
        }
        # Append auth params to URL
        url = url + '?' + urlencode(v)
        # print("date: ", date)
        # print("v: ", v)
        # print('websocket url :', url)  # uncomment to debug generated URL
        return url


def on_message(ws, message):
    try:
        message = json.loads(message)
        code = message["code"]
        sid = message["sid"]
        audio = message["data"]["audio"]
        audio = base64.b64decode(audio)
        status = message["data"]["status"]
        # print(message)
        if status == 2:
            # print("ws is closed")
            ws.close()
        if code != 0:
            errMsg = message["message"]
            print("sid:%s call error:%s code is:%s" % (sid, errMsg, code))
        else:

            with open('./demo.pcm', 'ab') as f:
                f.write(audio)

    except Exception as e:
        print("receive msg,but parse exception:", e)


# WebSocket error handler
def on_error(ws, error):
    print("### error:", error)


# WebSocket close handler
def on_close(ws, arg1, arg2):
    # print("### closed ###")
    pass


def play_fun(num):
    # Load raw PCM audio
    audio = AudioSegment.from_file(
        "demo.pcm", format="raw", sample_width=2, frame_rate=16000, channels=1)
    if num == 1:
        # Convert PCM to MP3 and publish path for playback
        audio.export("qwen_result.mp3", format="mp3")
        msg = String()
        msg.data = "qwen_result.mp3"
        rospy.sleep(1)
        qwen_result.publish(msg)
    else:
        audio.export("qwen_img_result.mp3", format="mp3")
        msg = String()
        msg.data = "qwen_img_result.mp3"
        rospy.sleep(1)
        qwen_img_result.publish(msg)


def tts_fun(string_txr):
    # WebSocket on-open handler — sends text payload immediately after connection
    def on_open(ws):
        def run(*args):
            d = {"common": wsParam.CommonArgs,
                 "business": wsParam.BusinessArgs,
                 "data": wsParam.Data,
                 }
            d = json.dumps(d)
            print("------ Sending text data ------")
            ws.send(d)
            if os.path.exists('./demo.pcm'):
                os.remove('./demo.pcm')

        thread.start_new_thread(run, ())
    # Credentials are loaded from .env — see XFei console: https://console.xfyun.cn/services/iat
    wsParam = Ws_Param(APPID=os.getenv('XF_APPID', ''), APISecret=os.getenv('XF_API_SECRET', ''),
                       APIKey=os.getenv('XF_API_KEY', ''),
                       Text=string_txr)

    websocket.enableTrace(False)
    wsUrl = wsParam.create_url()
    ws = websocket.WebSocketApp(
        wsUrl, on_message=on_message, on_error=on_error, on_close=on_close)
    ws.on_open = on_open
    ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})


def tts_synthesize(input_txt):
    tts_fun(input_txt.data)
    play_fun(num=1)


def tts_synthesize_img(input_txt):
    tts_fun(input_txt.data)
    play_fun(num=2)


class tts_clss():
    def __init__(self, input_txt):
        tts_fun(input_txt)
        play_fun()


if __name__ == "__main__":
    rospy.init_node("qwen_tts")
    rospy.Subscriber("qwen_out_result", String, tts_synthesize, queue_size=10)
    rospy.Subscriber("qwen_img_result", String,
                     tts_synthesize_img, queue_size=10)
    qwen_result = rospy.Publisher("qwen_tts_result", String, queue_size=1)
    qwen_img_result = rospy.Publisher(
        "qwen_img_tts_result", String, queue_size=1)

    rospy.spin()
