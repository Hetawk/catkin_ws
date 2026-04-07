#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
meddef_classifier.py — MedDef2 adversarial-robust classifier ROS node

Dual-backend: auto-selects PyTorch (.pt) or ONNX (.onnx) based on the
model file extension.  PyTorch preserves defense layers (frequency filtering,
multi-scale features, patch consistency) for full adversarial robustness.
ONNX runs defense-bypassed models for faster/lighter inference.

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
      _model_path:=/path/to/best.pt \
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

# Add ultralytics to path for PyTorch model class definitions
_ultralytics_dir = os.getenv('MEDDEF_ULTRALYTICS_DIR', '')
if _ultralytics_dir and _ultralytics_dir not in sys.path:
    sys.path.insert(0, _ultralytics_dir)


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

# ── Image preprocessing (matches ultralytics: /255 only, no ImageNet norm) ───
IMG_SIZE = 224


def softmax(x):
    """Numpy softmax for ONNX logits output."""
    e = np.exp(x - x.max())
    return e / e.sum()


def preprocess(frame_bgr):
    """Convert a BGR OpenCV frame to a float32 NCHW array (1,3,H,W)."""
    img = cv2.resize(frame_bgr, (IMG_SIZE, IMG_SIZE))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    img = img.transpose(2, 0, 1)            # HWC → CHW
    return np.expand_dims(img, 0)            # → NCHW


def _fix_gelu(model):
    """Patch GELU modules from torch 1.10 checkpoints for torch 2.x compat."""
    import torch
    for _, module in model.named_modules():
        if isinstance(module, torch.nn.GELU) and not hasattr(module, 'approximate'):
            module.approximate = 'none'
    return model


def _detect_backend(model_path):
    """Return 'pytorch' or 'onnx' based on file extension."""
    ext = os.path.splitext(model_path)[1].lower()
    if ext == '.pt':
        return 'pytorch'
    elif ext == '.onnx':
        return 'onnx'
    else:
        rospy.logwarn("[MedDef] Unknown model extension '%s', trying PyTorch.", ext)
        return 'pytorch'


class MedDefClassifier:

    def __init__(self):
        rospy.init_node('meddef_classifier', anonymous=False)

        # ── Parameters ───────────────────────────────────────────────────────
        self.model_path = rospy.get_param('~model_path', '')
        self.variant    = rospy.get_param('~variant', 'full')
        self.dataset    = rospy.get_param('~dataset', 'tbcr')
        self.conf_thres = rospy.get_param('~conf_threshold', 0.5)

        self.classes = DATASET_CLASSES.get(self.dataset, ['class_0', 'class_1'])

        # ── Load model (auto-detect backend from file extension) ──────────
        self.backend = None      # 'pytorch' | 'onnx'
        self.model   = None      # PyTorch nn.Module
        self.session = None      # ONNX InferenceSession
        if self.model_path and os.path.isfile(self.model_path):
            self.backend = _detect_backend(self.model_path)
            if self.backend == 'pytorch':
                self._load_pytorch(self.model_path)
            else:
                self._load_onnx(self.model_path)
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

        rospy.loginfo("[MedDef] Classifier ready (backend=%s). "
                      "Waiting for trigger on /meddef/classify_trigger", self.backend or 'none')
        rospy.spin()

    # ── Model loaders ─────────────────────────────────────────────────────────

    def _load_pytorch(self, model_path):
        try:
            import torch
            ckpt = torch.load(model_path, map_location='cpu', weights_only=False)
            self.model = (ckpt.get('ema') or ckpt.get('model')).float()
            _fix_gelu(self.model)
            self.model.eval()
            rospy.loginfo("[MedDef] Loaded PyTorch model: %s  (variant=%s, dataset=%s)",
                          model_path, self.variant, self.dataset)
        except Exception as e:
            rospy.logerr("[MedDef] Failed to load PyTorch model: %s", str(e))
            self.backend = None

    def _load_onnx(self, model_path):
        try:
            import onnxruntime as ort
            providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
            self.session = ort.InferenceSession(model_path, providers=providers)
            rospy.loginfo("[MedDef] Loaded ONNX model: %s  (variant=%s, dataset=%s)",
                          model_path, self.variant, self.dataset)
        except Exception as e:
            rospy.logerr("[MedDef] Failed to load ONNX model: %s", str(e))
            self.backend = None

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
        if self.backend is None:
            rospy.logwarn("[MedDef] No model loaded — skipping inference.")
            return

        t0 = time.time()
        inp = preprocess(frame_bgr)

        if self.backend == 'pytorch':
            probs = self._infer_pytorch(inp)
        else:
            probs = self._infer_onnx(inp)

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

    def _infer_pytorch(self, inp_nchw):
        """Run PyTorch inference. Returns 1-D numpy probabilities array."""
        import torch
        tensor = torch.from_numpy(inp_nchw)
        with torch.no_grad():
            output = self.model(tensor)
        # Model returns (softmax_probs, logits) tuple in eval mode, or just logits
        if isinstance(output, tuple):
            return output[0][0].numpy()
        return torch.softmax(output, dim=1)[0].numpy()

    def _infer_onnx(self, inp_nchw):
        """Run ONNX inference. Returns 1-D numpy probabilities array."""
        input_name = self.session.get_inputs()[0].name
        logits = self.session.run(None, {input_name: inp_nchw})[0][0]
        return softmax(logits)


if __name__ == '__main__':
    try:
        MedDefClassifier()
    except rospy.ROSInterruptException:
        pass
