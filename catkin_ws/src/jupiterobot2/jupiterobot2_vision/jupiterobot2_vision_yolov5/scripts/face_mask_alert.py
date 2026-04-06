#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Face Mask Detection Alert System
Subscribes to YOLOv5 detection results and triggers speech alerts
"""

import rospy
from jupiterobot2_msgs.msg import YoloMsg
from std_msgs.msg import String
import time


class FaceMaskAlert:
    def __init__(self):
        rospy.init_node('face_mask_alert')

        # Subscribe to YOLO detection results
        rospy.Subscriber('yolo/object_info', YoloMsg,
                         self.detection_callback, queue_size=1)

        # Publisher for TTS (adjust topic name based on your TTS node)
        self.tts_pub = rospy.Publisher('/voice/tts', String, queue_size=1)

        self.last_alert_time = 0
        self.alert_cooldown = 5.0  # seconds between alerts

        # Alert messages (you can customize these)
        self.alerts = {
            'no_mask': [
                "Person detected without a mask. Please wear a mask.",
                "Please wear a mask to protect yourself and others.",
                "Reminder: Please wear your mask properly."
            ],
            'incorrect_mask': [
                "Mask detected but worn incorrectly. Please adjust.",
                "Please wear your mask properly, covering nose and mouth.",
                "Incorrect mask placement detected. Please adjust your mask."
            ],
            'with_mask': [
                "Great! Everyone is wearing masks correctly.",
                "Mask worn correctly. Thank you for your cooperation.",
                "Proper mask usage detected. Keep it up!"
            ]
        }

        self.alert_index = {key: 0 for key in self.alerts}

        rospy.loginfo("Face Mask Alert System Started")
        rospy.loginfo(f"Alert cooldown: {self.alert_cooldown} seconds")

    def detection_callback(self, msg):
        current_time = time.time()

        # Check if enough time has passed since last alert
        if current_time - self.last_alert_time < self.alert_cooldown:
            return

        # Count detections by class
        # Class names from training: ['mask_weared_incorrect', 'with_mask', 'without_mask']
        with_mask_count = 0
        without_mask_count = 0
        incorrect_mask_count = 0

        for obj in msg.objects:
            name_lower = obj.name.lower()
            # Match against actual trained class names
            if name_lower == 'with_mask' or 'with_mask' in name_lower:
                with_mask_count += 1
            elif name_lower == 'without_mask' or 'without_mask' in name_lower or 'no_mask' in name_lower or 'nomask' in name_lower:
                without_mask_count += 1
            elif name_lower == 'mask_weared_incorrect' or 'incorrect' in name_lower or 'wrong' in name_lower or 'weared_incorrect' in name_lower:
                incorrect_mask_count += 1

        # Generate alert message based on priority
        alert_msg = ""
        alert_type = None

        if without_mask_count > 0:
            alert_type = 'no_mask'
            alert_msg = f"Detected {without_mask_count} person(s) without mask."
            rospy.logwarn(alert_msg)
        elif incorrect_mask_count > 0:
            alert_type = 'incorrect_mask'
            alert_msg = f"Detected {incorrect_mask_count} person(s) with incorrect mask."
            rospy.logwarn(alert_msg)
        elif with_mask_count > 0:
            alert_type = 'with_mask'
            alert_msg = f"Detected {with_mask_count} person(s) wearing mask correctly."
            rospy.loginfo(alert_msg)

        # Publish TTS message with rotating alerts
        if alert_type:
            alerts_list = self.alerts[alert_type]
            alert_index = self.alert_index[alert_type]
            tts_msg = alerts_list[alert_index]

            # Rotate to next alert message
            self.alert_index[alert_type] = (alert_index + 1) % len(alerts_list)

            rospy.loginfo(f"Publishing TTS: {tts_msg}")
            self.tts_pub.publish(String(data=tts_msg))
            self.last_alert_time = current_time


if __name__ == "__main__":
    try:
        FaceMaskAlert()
        rospy.spin()
    except rospy.ROSInterruptException:
        rospy.loginfo("Face Mask Alert System shutting down")
    except KeyboardInterrupt:
        rospy.loginfo("Face Mask Alert System interrupted by user")
