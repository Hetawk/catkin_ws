#!/usr/bin/env python

import os
import rospy
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge, CvBridgeError
import cv2
import base64
from openai import OpenAI
from dotenv import load_dotenv

# Load .env from catkin_ws/src/
_env_path = os.path.join(os.path.dirname(
    __file__), '..', '..', '..', '..', '..', '.env')
load_dotenv(os.path.abspath(_env_path))


class qwen_img_chat(object):

    def __init__(self):

        # Initialise OpenAI client (DashScope backend)
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

        # 图像保存路径 — override with env var or use default relative path
        _default_save = os.path.join(
            os.path.dirname(__file__), '..', 'qwen_pictures', 'image.png'
        )
        self.SAVE_PATH = os.getenv(
            "QWEN_IMG_SAVE_PATH", os.path.abspath(_default_save))

        rospy.init_node('image_to_qwen_node', anonymous=True)
        self.bridge = CvBridge()

        self.pub = rospy.Publisher("/qwen_img_out", String, queue_size=10)
        self.pub_q = rospy.Publisher(
            "/qwen_img_out_question", String, queue_size=10)
        self.pub_tts = rospy.Publisher(
            "/qwen_img_result", String, queue_size=10)
        self.pub_msg = String()
        # Subscribe to image input topic
        rospy.Subscriber("/qwen_img_in", String,
                         self.voice_words_callback, queue_size=1)

        rospy.spin()

    # Encode image file as Base64 string
    def encode_image(self, image_path):
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")

    # Call Qwen vision-language model for image analysis
    def analyze_image_with_qwen(self, prompt, image_path):
        base64_image = self.encode_image(image_path)

        try:
            completion = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{base64_image}"},
                            },
                            {"type": "text", "text": prompt},
                        ],
                    }
                ],
                modalities=["text"],
                stream=True,
                stream_options={"include_usage": True}
            )
            content = ''
            print("LLM replies:")
            self.pub_msg = "\n=== Q and A with LLM ===\n"
            rospy.sleep(1)
            self.pub.publish(self.pub_msg)
            for chunk in completion:
                if chunk.choices:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        print(delta.content, end='', flush=True)
                        self.pub_msg = delta.content
                        rospy.sleep(0.1)
                        self.pub.publish(self.pub_msg)

                        content += delta.content
                else:
                    # print("\nUsage:", chunk.usage)
                    pass
            print()
            self.pub_msg = content
            rospy.sleep(0.2)
            self.pub_tts.publish(self.pub_msg)

        except Exception as e:
            rospy.logerr("LLM error: %s", str(e))

    # Camera image callback — saves frame then triggers Qwen analysis
    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            # Optional: resize for faster processing
            # cv_image = cv2.resize(cv_image, (1280, 720))

            # Save captured frame
            rospy.loginfo("Save image to %s", self.SAVE_PATH)
            cv2.imwrite(self.SAVE_PATH, cv_image)

            # Analyse image with Qwen
            self.analyze_image_with_qwen(self.prompt, self.SAVE_PATH)

        except CvBridgeError as e:
            rospy.logerr("CvBridge error: %s", e)
        except Exception as e:
            rospy.logerr("Image processing error: %s", e)

    # Voice words callback — stores the user prompt, subscribes to camera next
    def voice_words_callback(self, msg):

        self.prompt = msg.data
        rospy.loginfo("Received Prompt Text: %s", self.prompt)

        self.pub_msg = '=== Question ===\n'+msg.data
        self.pub_q.publish(self.pub_msg)

        # 获取图像
        msg = rospy.wait_for_message("/camera/color/image_raw", Image)
        self.image_callback(msg)

    def image_show(self, msg):
        cv_image = CvBridge().imgmsg_to_cv2(msg, "bgr8")
        cv_image = cv2.resize(cv_image, (1024, 768))

        cv2.imshow("Image window", cv_image)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            rospy.signal_shutdown('Exit')
            cv2.destroyAllWindows()


if __name__ == '__main__':
    try:
        qwen_img_chat()
    except rospy.ROSInterruptException:
        pass
