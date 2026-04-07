#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adversarial_demo.py — Adversarial attack vs MedDef2 defense demo ROS node
Maintainer: Enoch Kwateh Dongbo <ekd@ekddigital.com>

Dual-backend: auto-selects PyTorch (.pt) or ONNX (.onnx) based on model
file extension.  PyTorch uses real gradient-based FGSM/PGD attacks.
ONNX uses random-sign approximations (no autograd available).

Runs a side-by-side comparison:
  1. Classify an image with the BASELINE model (pure ViT, no DAAM defense)
  2. Apply an adversarial attack (FGSM with real gradients for PyTorch)
  3. Classify the attacked image with BASELINE (shows it fails)
  4. Classify the attacked image with FULL MedDef2 (shows defense holds)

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
import sys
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

# Add ultralytics to path for PyTorch model class definitions
_ultralytics_dir = os.getenv('MEDDEF_ULTRALYTICS_DIR', '')
if _ultralytics_dir and _ultralytics_dir not in sys.path:
    sys.path.insert(0, _ultralytics_dir)


IMG_SIZE = 224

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
    """Numpy softmax for ONNX logits output."""
    e = np.exp(x - x.max())
    return e / e.sum()


def preprocess(img_bgr):
    """BGR OpenCV image → float32 NCHW array (1,3,H,W). No ImageNet norm."""
    import cv2
    img = cv2.resize(img_bgr, (IMG_SIZE, IMG_SIZE))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    return np.expand_dims(img.transpose(2, 0, 1), 0)   # NCHW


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
        rospy.logwarn("[MedDef Demo] Unknown model extension '%s', trying PyTorch.", ext)
        return 'pytorch'


# ── PyTorch gradient-based attacks ────────────────────────────────────────────

def fgsm_attack(model, image_tensor, true_class, epsilon=0.05):
    """True FGSM attack using PyTorch autograd."""
    import torch
    x = image_tensor.clone().detach().requires_grad_(True)
    output = model(x)
    logits = output[1] if isinstance(output, tuple) else output
    loss = torch.nn.functional.cross_entropy(logits, torch.tensor([true_class]))
    loss.backward()
    x_adv = x + epsilon * x.grad.sign()
    return x_adv.clamp(0, 1).detach()


def pgd_attack(model, image_tensor, true_class,
               epsilon=0.05, alpha=0.01, steps=10):
    """PGD attack using PyTorch autograd."""
    import torch
    x_adv = image_tensor.clone().detach()
    x_orig = image_tensor.clone().detach()
    for _ in range(steps):
        x_adv.requires_grad_(True)
        output = model(x_adv)
        logits = output[1] if isinstance(output, tuple) else output
        loss = torch.nn.functional.cross_entropy(logits, torch.tensor([true_class]))
        loss.backward()
        with torch.no_grad():
            x_adv = x_adv + alpha * x_adv.grad.sign()
            x_adv = torch.max(torch.min(x_adv, x_orig + epsilon), x_orig - epsilon)
            x_adv = x_adv.clamp(0, 1)
    return x_adv.detach()


PYTORCH_ATTACK_FN = {
    'fgsm': fgsm_attack,
    'pgd':  pgd_attack,
}


# ── ONNX random-sign attack approximations (no autograd available) ────────────

def fgsm_attack_numpy(image_nchw, epsilon=0.05):
    """Approximate FGSM in numpy (random-sign perturbation)."""
    noise = np.sign(np.random.randn(*image_nchw.shape)).astype(np.float32)
    return np.clip(image_nchw + epsilon * noise, 0.0, 1.0)


def pgd_attack_numpy(image_nchw, epsilon=0.05, alpha=0.01, steps=10):
    """Approximate PGD in numpy (iterative random-sign perturbation)."""
    x_adv = image_nchw.copy()
    for _ in range(steps):
        noise = np.sign(np.random.randn(*x_adv.shape)).astype(np.float32)
        x_adv = x_adv + alpha * noise
        x_adv = np.clip(x_adv, image_nchw - epsilon, image_nchw + epsilon)
        x_adv = np.clip(x_adv, 0.0, 1.0)
    return x_adv


NUMPY_ATTACK_FN = {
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

        # Detect backend per model path
        self.full_backend = _detect_backend(self.full_model_path)
        self.baseline_backend = _detect_backend(self.baseline_model_path)

        # Load models
        self.full_model     = None    # PyTorch nn.Module
        self.baseline_model = None    # PyTorch nn.Module
        self.full_session     = None  # ONNX InferenceSession
        self.baseline_session = None  # ONNX InferenceSession

        if self.full_backend == 'pytorch':
            self.full_model     = self._load_pytorch(self.full_model_path,     'full')
        else:
            self.full_session     = self._load_onnx(self.full_model_path,     'full')

        if self.baseline_backend == 'pytorch':
            self.baseline_model = self._load_pytorch(self.baseline_model_path, 'baseline')
        else:
            self.baseline_session = self._load_onnx(self.baseline_model_path, 'baseline')

        # Publishers
        self.result_pub = rospy.Publisher('/meddef/demo_result', String, queue_size=5)
        self.tts_pub    = rospy.Publisher('/voice/tts',          String, queue_size=5)

        # Subscriber
        rospy.Subscriber('/meddef/demo_trigger', String, self.trigger_callback, queue_size=5)

        rospy.loginfo("[MedDef Demo] Ready. full=%s baseline=%s. Publish to /meddef/demo_trigger to start.",
                  self.full_backend, self.baseline_backend)
        rospy.spin()

    # ── Model loaders ───────────────────────────────────────────────────────

    def _load_pytorch(self, model_path, label):
        if not model_path or not os.path.isfile(model_path):
            rospy.logwarn("[MedDef Demo] %s model not found: %s", label, model_path)
            return None
        try:
            import torch
            ckpt = torch.load(model_path, map_location='cpu', weights_only=False)
            model = (ckpt.get('ema') or ckpt.get('model')).float()
            _fix_gelu(model)
            model.eval()
            rospy.loginfo("[MedDef Demo] Loaded PyTorch %s model: %s", label, model_path)
            return model
        except Exception as e:
            rospy.logerr("[MedDef Demo] Failed to load %s model: %s", label, str(e))
            return None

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
            rospy.loginfo("[MedDef Demo] Loaded ONNX %s model: %s", label, model_path)
            return sess
        except Exception as e:
            rospy.logerr("[MedDef Demo] Failed to load %s model: %s", label, str(e))
            return None

    # ── Inference helpers ─────────────────────────────────────────────────────

    def _infer(self, model_or_session, backend, inp_nchw):
        """Run inference on either backend. Returns (class_str, confidence, probs_dict)."""
        if model_or_session is None:
            return 'N/A', 0.0, {}

        if backend == 'pytorch':
            import torch
            tensor = torch.from_numpy(inp_nchw) if isinstance(inp_nchw, np.ndarray) else inp_nchw
            with torch.no_grad():
                output = model_or_session(tensor)
            if isinstance(output, tuple):
                probs = output[0][0].numpy()
            else:
                probs = torch.softmax(output, dim=1)[0].numpy()
        else:
            if not isinstance(inp_nchw, np.ndarray):
                if hasattr(inp_nchw, 'detach'):
                    inp_nchw = inp_nchw.detach().cpu().numpy()
                else:
                    inp_nchw = np.asarray(inp_nchw, dtype=np.float32)
            input_name = model_or_session.get_inputs()[0].name
            logits = model_or_session.run(None, {input_name: inp_nchw})[0][0]
            probs = softmax(logits)

        idx = int(np.argmax(probs))
        cls = self.classes[idx] if idx < len(self.classes) else str(idx)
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
        inp_np = preprocess(frame)

        full_ref = self.full_model if self.full_backend == 'pytorch' else self.full_session
        baseline_ref = self.baseline_model if self.baseline_backend == 'pytorch' else self.baseline_session

        clean_full_cls, clean_full_conf, _ = self._infer(full_ref, self.full_backend, inp_np)
        clean_base_cls, clean_base_conf, _ = self._infer(baseline_ref, self.baseline_backend, inp_np)

        # Step 2 — generate adversarial example using baseline model
        true_class = self.classes.index(clean_base_cls) if clean_base_cls in self.classes else 0

        if self.baseline_backend == 'pytorch':
            import torch
            attack_fn = PYTORCH_ATTACK_FN.get(attack, fgsm_attack)
            target_model = self.baseline_model if self.baseline_model is not None else self.full_model
            if target_model is not None:
                inp_adv = attack_fn(target_model, torch.from_numpy(inp_np), true_class, epsilon=epsilon)
            else:
                inp_adv = torch.from_numpy(inp_np)
        else:
            attack_fn = NUMPY_ATTACK_FN.get(attack, fgsm_attack_numpy)
            inp_adv = attack_fn(inp_np, epsilon=epsilon)

        # Step 3 — classify adversarial image on both models
        adv_full_cls,  adv_full_conf,  _ = self._infer(full_ref, self.full_backend, inp_adv)
        adv_base_cls,  adv_base_conf,  _ = self._infer(baseline_ref, self.baseline_backend, inp_adv)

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
