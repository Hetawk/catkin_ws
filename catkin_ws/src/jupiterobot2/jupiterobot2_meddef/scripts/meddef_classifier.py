#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
meddef_classifier.py — MedDef2 adversarial-robust classifier ROS node

Subscribes to a camera image topic and runs the MedDef2 ONNX model
(trained on TBCR: Normal vs Tuberculosis) to classify images.

ROS Topics
----------
Subscribes:
  /camera/color/image_raw  (sensor_msgs/Image)   — live camera frames
  /meddef/classify_trigger (std_msgs/String)      — JSON {"image_path": "..."} or
                                                     "trigger" to classify next frame

Publishes:
  /meddef/result           (std_msgs/String)      — JSON classification result
  /voice/tts               (std_msgs/String)      — TTS announcement

Usage
-----
  rosrun jupiterobot2_meddef meddef_classifier.py \
      _model_path:=/data2/enoch/ekd_coding_env/ultralytics/runs/classify/train/tbcr/full/weights/best.onnx \
      _variant:=full \
      _dataset:=tbcr
"""

import os
import sys
import json
import time
import numpy as np
# ROS
import rospy
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge, CvBridgeError
import cv2

# Load .env secrets
from pathlib import Path
from dotenv import load_dotenv
_env_path = Path(__file__).resolve().parents[5] / '.env'
load_dotenv(str(_env_path))

# ── Dataset class maps ────────────────────────────────────────────────────────
DATASET_CLASSES = {
    'tbcr':     ['Normal', 'Tuberculosis'],
    'ccts':     ['adenocarcinoma', 'large.cell.carcinoma', 'normal', 'squamous.cell.carcinoma'],
    'scisic':   ['actinic keratosis', 'basal cell carcinoma', 'dermatofibroma',
                 'melanoma', 'nevus', 'pigmented benign keratosis',
                 'seborrheic keratosis', 'squamous cell carcinoma', 'vascular lesion'],
    'multic':   ['all_leukemia', 'brain_cancer', 'breast_cancer', 'cervical_cancer',
                 'kidney_cancer', 'lung_colon_cancer', 'lymphoma', 'oral_cancer'],
}

# ── Image preprocessing (matches MedDef2 training) ───────────────────────────
IMG_SIZE = 224
IMG_MEAN = [0.485, 0.456, 0.406]
IMG_STD  = [0.229, 0.224, 0.225]


def preprocess(frame_bgr):
    """Convert a BGR OpenCV frame to a normalised float32 NCHW tensor (1,3,H,W)."""
    img = cv2.resize(frame_bgr, (IMG_SIZE, IMG_SIZE))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    mean = np.array(IMG_MEAN, dtype=np.float32)
    std  = np.array(IMG_STD,  dtype=np.float32)
    img  = (img - mean) / std
    img  = img.transpose(2, 0, 1)          # HWC → CHW
    return np.expand_dims(img, 0)           # → NCHW


def softmax(x):
    e = np.exp(x - x.max())
    return e / e.sum()


class MedDefClassifier:

    def __init__(self):
        rospy.init_node('meddef_classifier', anonymous=False)

        # ── Parameters ───────────────────────────────────────────────────────
        self.model_path = rospy.get_param('~model_path', '')
        self.variant    = rospy.get_param('~variant', 'full')
        self.dataset    = rospy.get_param('~dataset', 'tbcr')
        self.conf_thres = rospy.get_param('~conf_threshold', 0.5)

        self.classes = DATASET_CLASSES.get(self.dataset, ['class_0', 'class_1'])

        # ── Load ONNX model ──────────────────────────────────────────────────
        self.session = None
        if self.model_path and os.path.isfile(self.model_path):
            try:
                import onnxruntime as ort
                providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
                self.session = ort.InferenceSession(self.model_path, providers=providers)
                self.input_name = self.session.get_inputs()[0].name
                rospy.loginfo("[MedDef] Loaded model: %s  (variant=%s, dataset=%s)",
                              self.model_path, self.variant, self.dataset)
            except Exception as e:
                rospy.logerr("[MedDef] Failed to load ONNX model: %s", str(e))
        else:
            rospy.logwarn("[MedDef] No valid model_path provided. Classification inactive.")

        # ── State ────────────────────────────────────────────────────────────
        self.bridge          = CvBridge()
        self.latest_frame    = None
        self.classify_next   = False     # set True to classify the next camera frame

        # ── Publishers ───────────────────────────────────────────────────────
        self.result_pub = rospy.Publisher('/meddef/result', String, queue_size=5)
        self.tts_pub    = rospy.Publisher('/voice/tts',    String, queue_size=5)

        # ── Subscribers ──────────────────────────────────────────────────────
        rospy.Subscriber('/camera/color/image_raw', Image,
                         self.image_callback, queue_size=1, buff_size=2**24)
        rospy.Subscriber('/meddef/classify_trigger', String,
                         self.trigger_callback, queue_size=5)

        rospy.loginfo("[MedDef] Classifier ready. Waiting for trigger on /meddef/classify_trigger")
        rospy.spin()

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def image_callback(self, msg):
        try:
            self.latest_frame = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except CvBridgeError as e:
            rospy.logerr("[MedDef] CvBridge error: %s", e)
            return

        if self.classify_next and self.latest_frame is not None:
            self.classify_next = False
            self._run_inference(self.latest_frame.copy(), source='camera')

    def trigger_callback(self, msg):
        """Trigger classification.  Message can be:
          - "trigger"          → classify next camera frame
          - JSON {"image_path": "/abs/path/img.png"}  → classify file
        """
        data = msg.data.strip()
        if data == 'trigger':
            self.classify_next = True
            rospy.loginfo("[MedDef] Will classify next camera frame.")
        else:
            try:
                payload = json.loads(data)
                img_path = payload.get('image_path', '')
                if img_path and os.path.isfile(img_path):
                    frame = cv2.imread(img_path)
                    if frame is not None:
                        self._run_inference(frame, source=img_path)
                    else:
                        rospy.logerr("[MedDef] Could not read image: %s", img_path)
                else:
                    rospy.logwarn("[MedDef] Invalid image_path in trigger: %s", img_path)
            except json.JSONDecodeError:
                rospy.logwarn("[MedDef] Unknown trigger message: %s", data)

    # ── Inference ─────────────────────────────────────────────────────────────

    def _run_inference(self, frame_bgr, source='unknown'):
        if self.session is None:
            rospy.logwarn("[MedDef] No model loaded — skipping inference.")
            return

        t0 = time.time()
        inp = preprocess(frame_bgr)
        outputs = self.session.run(None, {self.input_name: inp})
        logits  = outputs[0][0]                  # shape: (num_classes,)
        probs   = softmax(logits)
        top_idx = int(np.argmax(probs))
        top_cls = self.classes[top_idx] if top_idx < len(self.classes) else str(top_idx)
        top_conf = float(probs[top_idx])
        elapsed = time.time() - t0

        result = {
            'variant':    self.variant,
            'dataset':    self.dataset,
            'source':     source,
            'prediction': top_cls,
            'confidence': round(top_conf, 4),
            'all_probs':  {self.classes[i]: round(float(probs[i]), 4)
                           for i in range(len(self.classes))},
            'inference_ms': round(elapsed * 1000, 1),
        }

        result_json = json.dumps(result)
        self.result_pub.publish(result_json)
        rospy.loginfo("[MedDef] %s → %s (%.1f%%) in %.1fms",
                      source, top_cls, top_conf * 100, elapsed * 1000)

        # ── TTS announcement ──────────────────────────────────────────────
        tts_msg = (
            f"MedDef classification result: {top_cls}, "
            f"confidence {int(top_conf * 100)} percent. "
            f"Model variant: {self.variant}."
        )
        self.tts_pub.publish(tts_msg)


if __name__ == '__main__':
    try:
        MedDefClassifier()
    except rospy.ROSInterruptException:
        pass
