#!/usr/bin/env python

import os
import rospy
from openai import OpenAI
from dotenv import load_dotenv

from std_msgs.msg import String

# Load .env from catkin_ws/src/ (two levels up from this script's package)
_env_path = os.path.join(os.path.dirname(
    __file__), '..', '..', '..', '..', '..', '.env')
load_dotenv(os.path.abspath(_env_path))


class qwen_chat(object):
    def __init__(self):
        rospy.init_node('qwen_ros', anonymous=True)
        self.pub = rospy.Publisher("/qwen_out", String, queue_size=10)
        self.pub_q = rospy.Publisher(
            "/qwen_out_question", String, queue_size=10)
        self.pub_tts = rospy.Publisher(
            "/qwen_out_result", String, queue_size=10)
        self.qwen_msg = String()
        self.sub = rospy.Subscriber("/qwen_in", String, self.callback)
        rospy.spin()

    def qwen_llm(self, question):
        client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

        completion = client.chat.completions.create(
            model="qwen3-32b",
            messages=[
                {"role": "system",
                    "content": "Your name is Jupiter Robot. You possess AI-related skills, such as speech synthesis and speech recognition, image processing (face detection, object recognition, and human posture recognition), robotic arm control, mapping and navigation, and human-computer interaction. Your answers are verbal, not action-based."},
                {"role": "user", "content": question},
            ],
            stream=True,
            stream_options={"include_usage": True},
            # Ensure thinking mode is enabled
            extra_body={"enable_thinking": True},
        )

        # Store the full streamed response
        full_response = ""
        in_reasoning = True  # Track whether still in the reasoning phase

        print('\n=== Question ===\n')

        print(question)
        self.qwen_msg.data = question
        self.pub_q.publish(self.qwen_msg)

        print('\n=== Think ===\n')
        self.qwen_msg.data = "\n=== Think ===\n"
        rospy.sleep(0.4)
        self.pub.publish(self.qwen_msg)
        for chunk in completion:
            if chunk.choices and hasattr(chunk.choices[0].delta, 'content'):
                choice = chunk.choices[0].delta
                # Check if still in reasoning phase
                if choice.reasoning_content is not None:
                    # Streaming reasoning content
                    print(f"{choice.reasoning_content}", end='', flush=True)
                    self.qwen_msg.data = choice.reasoning_content
                    self.pub.publish(self.qwen_msg)
                else:
                    # Switch to answer output
                    if in_reasoning:
                        print("\n=== Formal Answer ===\n")
                        self.qwen_msg.data = "\n=== Formal Answer ===\n"
                        self.pub.publish(self.qwen_msg)
                        in_reasoning = False
                    print(choice.content, end='', flush=True)
                    self.qwen_msg.data = choice.content
                    self.pub.publish(self.qwen_msg)
                    # Accumulate full response
                    full_response += choice.content
        return full_response

    def callback(self, data):
        msg = data.data
        if msg:
            response = self.qwen_llm(msg)
            print('\nresponse\n', response)
            self.pub_tts.publish(response)


if __name__ == '__main__':
    try:
        qwen_chat()
    except rospy.ROSInterruptException:
        pass
