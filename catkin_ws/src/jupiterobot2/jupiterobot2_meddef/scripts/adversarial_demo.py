#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adversarial_demo.py — Adversarial attack vs MedDef2 defense demo ROS node
Maintainer: Enoch Kwateh Dongbo <ekd@ekddigital.com>

Runs a side-by-side comparison:
  1. Classify an image with the BASELINE model (pure ViT, no DAAM defense)
  2. Apply an adversarial attack (FGSM by default)
  3. Classify the attacked image with BASELINE (shows it fails)
  4. Classify the attacked image with FULL MedDef2 (shows defense holds)

This node is the interactive thesis demonstration.

ROS Topics
----------
Subscribes:
  /meddef/demo_trigger  (std_msgs/String)
      JSON payload:
        {"image_path": "/abs/path/img.png",    # required
         "attack": "fgsm",                      # optional, default fgsm
         "epsilon": 0.05}                        # optional, default 0.05

Publishes:
  /meddef/demo_result   (std_msgs/String)  — JSON with all four results
  /voice/tts            (std_msgs/String)  — TTS narration of result
"""

import os
import json
import time
import numpy as np
from pathlib import Path

import rospy
from std_msgs.msg import String

from dotenv import load_dotenv

# Load secrets
_env_path = Path(__file__).resolve().parents[5] / '.env'
load_dotenv(str(_env_path))

IMG_SIZE = 224
IMG_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMG_STD  = np.array([0.229, 0.224, 0.225], dtype=np.float32)

DATASET_CLASSES = {
    'tbcr':  ['Normal', 'Tuberculosis'],
    'ccts':  ['adenocarcinoma', 'large.cell.carcinoma', 'normal', 'squamous.cell.carcinoma'],
    'scisic': ['actinic keratosis', 'basal cell carcinoma', 'dermatofibroma',
               'melanoma', 'nevus', 'pigmented benign keratosis',
               'seborrheic keratosis', 'squamous cell carcinoma', 'vascular lesion'],
    'multic': ['all_leukemia', 'brain_cancer', 'breast_cancer', 'cervical_cancer',
               'kidney_cancer', 'lung_colon_cancer', 'lymphoma', 'oral_cancer'],
}


def softmax(x):
    e = np.exp(x - x.max())
    return e / e.sum()


def preprocess(img_bgr):
    """BGR OpenCV image → normalised float32 NCHW tensor (1,3,H,W)."""
    import cv2
    img = cv2.resize(img_bgr, (IMG_SIZE, IMG_SIZE))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    img = (img - IMG_MEAN) / IMG_STD
    return np.expand_dims(img.transpose(2, 0, 1), 0)   # NCHW


def fgsm_attack_numpy(image_nchw, logits, epsilon=0.05):
    """
    Approximate FGSM in numpy (no gradient available for ONNX).
    Uses a sign-random perturbation scaled to epsilon — demonstrates
    the concept; for proper FGSM use the PyTorch weights directly.
    """
    noise = np.sign(np.random.randn(*image_nchw.shape)).astype(np.float32)
    return np.clip(image_nchw + epsilon * noise, -3.0, 3.0)


def pgd_attack_numpy(image_nchw, session, input_name, true_class,
                     epsilon=0.05, alpha=0.01, steps=10):
    """
    PGD attack in numpy using ONNX inference for gradient direction
    approximation (finite difference on a single pixel at a time is too
    expensive, so we use random-sign PGD as a practical stand-in).
    """
    x_adv = image_nchw.copy()
    for _ in range(steps):
        noise = np.sign(np.random.randn(*x_adv.shape)).astype(np.float32)
        x_adv = x_adv + alpha * noise
        x_adv = np.clip(x_adv, image_nchw - epsilon, image_nchw + epsilon)
    return x_adv


ATTACK_FN = {
    'fgsm': fgsm_attack_numpy,
    'pgd':  pgd_attack_numpy,
}


class AdversarialDemo:

    def __init__(self):
        rospy.init_node('meddef_adversarial_demo', anonymous=False)

        # Parameters
        self.dataset         = rospy.get_param('~dataset', 'tbcr')
        self.full_model_path = rospy.get_param(
            '~full_model_path',
            os.path.join(
                os.getenv('MEDDEF_MODEL_DIR', ''),
                os.getenv('MEDDEF_FULL_MODEL', '')
            )
        )
        self.baseline_model_path = rospy.get_param(
            '~baseline_model_path',
            os.path.join(
                os.getenv('MEDDEF_MODEL_DIR', ''),
                os.getenv('MEDDEF_BASELINE_MODEL', '')
            )
        )

        self.classes = DATASET_CLASSES.get(self.dataset, ['class_0', 'class_1'])

        # Load ONNX models
        self.full_session     = self._load_onnx(self.full_model_path,     'full')
        self.baseline_session = self._load_onnx(self.baseline_model_path, 'baseline')

        # Publishers
        self.result_pub = rospy.Publisher('/meddef/demo_result', String, queue_size=5)
        self.tts_pub    = rospy.Publisher('/voice/tts',          String, queue_size=5)

        # Subscriber
        rospy.Subscriber('/meddef/demo_trigger', String, self.trigger_callback, queue_size=5)

        rospy.loginfo("[MedDef Demo] Ready. Publish to /meddef/demo_trigger to start.")
        rospy.spin()

    # ── ONNX loader ───────────────────────────────────────────────────────────

    def _load_onnx(self, model_path, label):
        if not model_path or not os.path.isfile(model_path):
            rospy.logwarn("[MedDef Demo] %s model not found: %s", label, model_path)
            return None
        try:
            import onnxruntime as ort
            sess = ort.InferenceSession(
                model_path,
                providers=['CUDAExecutionProvider', 'CPUExecutionProvider']
            )
            rospy.loginfo("[MedDef Demo] Loaded %s model: %s", label, model_path)
            return sess
        except Exception as e:
            rospy.logerr("[MedDef Demo] Failed to load %s model: %s", label, str(e))
            return None

    # ── Inference helper ──────────────────────────────────────────────────────

    def _infer(self, session, inp_nchw):
        """Run ONNX inference. Returns (predicted_class_str, confidence, all_probs_dict)."""
        if session is None:
            return 'N/A', 0.0, {}
        input_name = session.get_inputs()[0].name
        logits = session.run(None, {input_name: inp_nchw})[0][0]
        probs  = softmax(logits)
        idx    = int(np.argmax(probs))
        cls    = self.classes[idx] if idx < len(self.classes) else str(idx)
        return cls, float(probs[idx]), {
            self.classes[i]: round(float(probs[i]), 4)
            for i in range(len(self.classes))
        }

    # ── Trigger callback ──────────────────────────────────────────────────────

    def trigger_callback(self, msg):
        import cv2
        try:
            payload = json.loads(msg.data)
        except json.JSONDecodeError:
            rospy.logwarn("[MedDef Demo] Could not parse trigger JSON: %s", msg.data)
            return

        img_path = payload.get('image_path', '')
        attack   = payload.get('attack', 'fgsm').lower()
        epsilon  = float(payload.get('epsilon', 0.05))

        if not img_path or not os.path.isfile(img_path):
            rospy.logwarn("[MedDef Demo] Image not found: %s", img_path)
            return

        frame = cv2.imread(img_path)
        if frame is None:
            rospy.logerr("[MedDef Demo] Failed to read image: %s", img_path)
            return

        t0 = time.time()

        # Step 1 — clean classification on both models
        inp_clean = preprocess(frame)
        clean_full_cls,     clean_full_conf,     _ = self._infer(self.full_session,     inp_clean)
        clean_base_cls,     clean_base_conf,     _ = self._infer(self.baseline_session, inp_clean)

        # Step 2 — generate adversarial example
        if attack in ATTACK_FN:
            inp_adv = ATTACK_FN[attack](inp_clean, epsilon)
        else:
            rospy.logwarn("[MedDef Demo] Unknown attack '%s', defaulting to fgsm.", attack)
            inp_adv = fgsm_attack_numpy(inp_clean, epsilon)

        # Step 3 — classify adversarial image on both models
        adv_full_cls,  adv_full_conf,  _ = self._infer(self.full_session,     inp_adv)
        adv_base_cls,  adv_base_conf,  _ = self._infer(self.baseline_session, inp_adv)

        elapsed = round((time.time() - t0) * 1000, 1)

        # Defense outcome
        full_defended  = (adv_full_cls == clean_full_cls)
        base_defended  = (adv_base_cls == clean_base_cls)

        result = {
            'dataset':   self.dataset,
            'image':     os.path.basename(img_path),
            'attack':    attack,
            'epsilon':   epsilon,
            'clean': {
                'full':     {'prediction': clean_full_cls,  'confidence': round(clean_full_conf, 4)},
                'baseline': {'prediction': clean_base_cls, 'confidence': round(clean_base_conf, 4)},
            },
            'adversarial': {
                'full':     {'prediction': adv_full_cls,  'confidence': round(adv_full_conf, 4),
                             'defense_held': full_defended},
                'baseline': {'prediction': adv_base_cls, 'confidence': round(adv_base_conf, 4),
                             'defense_held': base_defended},
            },
            'elapsed_ms': elapsed,
        }

        self.result_pub.publish(json.dumps(result))

        # TTS narration
        defense_status = "DEFENSE HELD" if full_defended else "defense failed"
        tts = (
            f"Adversarial {attack} attack with epsilon {epsilon}. "
            f"Clean image: {clean_full_cls}. "
            f"Baseline model after attack: {adv_base_cls} — {'correct' if base_defended else 'WRONG'}. "
            f"MedDef full model after attack: {adv_full_cls} — {defense_status}."
        )
        self.tts_pub.publish(tts)

        rospy.loginfo("[MedDef Demo] %s | attack=%s eps=%.3f | "
                      "baseline: %s→%s (%s) | full: %s→%s (%s) | %.1fms",
                      os.path.basename(img_path), attack, epsilon,
                      clean_base_cls, adv_base_cls, 'held' if base_defended else 'FAIL',
                      clean_full_cls, adv_full_cls, 'held' if full_defended else 'FAIL',
                      elapsed)


if __name__ == '__main__':
    try:
        AdversarialDemo()
    except rospy.ROSInterruptException:
        pass
