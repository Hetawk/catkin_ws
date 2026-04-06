# Master Plan: JupiterRobot2 + MedDef Thesis Integration

## MSc Computer Science — Final Thesis Project

**Date:** April 5, 2026  
**Author:** Enoch (ekd)  
**Server:** `ssh -p 22 enoch@192.168.252.237`  
**Server Root:** `/data2/enoch/ekd_coding_env/`

---

## 1. Project Overview

This thesis combines two parallel research tracks into a unified, demonstrable system:

### Track 1: MedDef — Adversarial-Robust Medical AI

A Vision Transformer (ViT) model with a **Defense-Aware Attention Mechanism (DAAM)** that achieves:

- High diagnostic accuracy (97–99% clean accuracy)
- Exceptional adversarial robustness (PGD attack success rate as low as ~2–3%)
- Resolution of the classic accuracy-robustness trade-off
- Paradoxical security improvement via unstructured pruning at 30–50%

**First paper published (ibmed/MedDef):** ResNet backbone + DAAM on ROCT (Retinal OCT) and Chest X-Ray datasets.

**Current work (ultralytics/MedDef2):** Vision Transformer backbone + 6 ablation variants, extended to multiple new medical datasets.

### Track 2: JupiterRobot2 GUI

A ROS 1 (Noetic) interactive robot with:

- Real-time computer vision (camera → YOLOv5)
- Text-to-Speech (XFei/iFlytek TTS)
- Speech-to-Text (XFei IAT)
- LLM interaction (Qwen 3)
- Robot arm + navigation control
- PyQt5 GUI interface

**Goal:** Integrate the trained MedDef2 model into the GUI to create a **live adversarial robustness demonstration platform** — the robot can receive a medical image, classify it (Normal/Tuberculosis etc.), demonstrate adversarial attack effects, and show how MedDef defends against them. This becomes a unique, interactive thesis demo.

---

## 2. Current Status

### 2.1 Trained Models (TBCR — Tuberculosis Chest X-Ray)

All 6 ablation variants trained and weights available:

| Variant    | Weights           | Size        | Description                                     |
| ---------- | ----------------- | ----------- | ----------------------------------------------- |
| `full`     | `best.pt` (239MB) | stage1 done | Full model: CBAM + Freq + Patch + DefenseModule |
| `no_def`   | `best.pt` (211MB) | stage1 done | No DefenseModule                                |
| `no_freq`  | `best.pt` (239MB) | stage1 done | No FrequencyDefense                             |
| `no_patch` | `best.pt` (239MB) | stage1 done | No PatchConsistency                             |
| `no_cbam`  | `best.pt` (237MB) | stage1 done | No CBAM attention                               |
| `baseline` | `best.pt` (209MB) | stage1 done | Pure ViT (no defenses)                          |

**Path:** `/data2/enoch/ekd_coding_env/ultralytics/runs/classify/train/tbcr/{variant}/weights/best.pt`

**Distillation:** Currently running — `full_small` distil done ✓, others in progress.

**Evaluation:** Running via `eval_tbcr_final.sh` — 1/11 complete, 4 GPUs active.

### 2.2 Available Datasets (Server)

| Dataset      | Task           | Classes                                                               | Images  |
| ------------ | -------------- | --------------------------------------------------------------------- | ------- |
| `tbcr`       | TB Chest X-Ray | Normal, Tuberculosis                                                  | 4,200   |
| `ccts`       | CT Cancer Scan | normal, large.cell.carcinoma, adenocarcinoma, squamous.cell.carcinoma | ~1,000  |
| `scisic`     | Skin Cancer    | 9 classes (melanoma, nevus, BCC, etc.)                                | ~2,300  |
| `dermnet`    | Dermatology    | 23 disease classes                                                    | ~19,500 |
| `multic`     | Multi-Cancer   | 8 cancer types                                                        | ~40,000 |
| `roct`       | Retinal OCT    | CNV, DME, Drusen, Normal                                              | 84,484  |
| `chest_xray` | Chest X-Ray    | Normal, Pneumonia                                                     | 5,856   |

### 2.3 JupiterRobot2 GUI — Current State

**Location (local):** `py/jup/catkin_ws/src/`  
**Location (server):** `/data2/enoch/ekd_coding_env/jup/catkin_ws/src/`  
**Status:** Local and server files are **in sync** (same Python/YAML/shell files).  
**Server has:** Full catkin build artifacts (`build/`, `devel/`)

**Key GUI scripts:**

- `jupiterobot2_qt/scripts/Robot_main.py` — main PyQt5 window + ROS subscriber
- `jupiterobot2_qt/scripts/cmds.py` — robot command wrappers
- `jupiterobot2_qt/scripts/tts_qwen.py` — Qwen TTS integration
- `jupiterobot2_qt/scripts/xf_tts.py` — XFei TTS integration
- `qwen_ros/scripts/qwen_call.py` — Qwen LLM ROS bridge
- `qwen_ros/scripts/qwen_img_descrip.py` — image-to-Qwen pipeline
- `jupiterobot2_vision_yolov5/scripts/detector.py` — YOLOv5 detector class
- `jupiterobot2_vision_yolov5/scripts/object_detection.py` — ROS vision node

---

## 3. Security Issues (MUST FIX FIRST) 🚨

API keys are hardcoded throughout the codebase. This is a security risk especially for a thesis project that may be shared/published.

### 3.1 Hardcoded Secrets Found

| File                                                               | Secret                                                                                                      | Type                         |
| ------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------- | ---------------------------- |
| `qwen_ros/scripts/qwen_call.py:20`                                 | `sk-184336ce18704d34a3b75e147039f05d`                                                                       | Aliyun DashScope API key     |
| `qwen_ros/scripts/qwen_img_descrip.py:19`                          | `"Insert your API Key here"`                                                                                | Placeholder (needs real key) |
| `jupiterobot2_qt/scripts/xf_tts.py:153-154`                        | APPID=`d6b3a8d9`, APIKey=`129ee0861c791e78c7ac3f8605019327`, APISecret=`MmJiOWZlNzMzOWZhZmIwZjhmZjEwMDI4`   | XFei TTS credentials         |
| `jupiterobot2_qt/scripts/tts_qwen.py:145-146`                      | Same XFei credentials as above                                                                              | XFei TTS credentials         |
| `jupiterobot2_apps/jupiterobot2_spark/scripts/spark_demo.py:35-37` | appid=`db457683`, api_secret=`NTg1ODBmM2I2ZDVjNDcyYTRiYjVkODlk`, api_key=`cad723033bbd927a479e062013dd4655` | iFlytek Spark LLM            |
| `jupiterobot2_voice_xf/src/*.cpp:~337`                             | `appid = 2debcb39`                                                                                          | XFei voice SDK APPID         |

### 3.2 Solution: .env File + Config Loader

Create:

- `py/jup/catkin_ws/src/.env` — all secrets (git-ignored)
- `py/jup/catkin_ws/src/.env.example` — template with placeholders (committed)
- Python config loader using `python-dotenv`

---

## 4. Phase-by-Phase Action Plan

### Phase 0: Security Cleanup (Do This First)

**Goal:** Remove all hardcoded API keys, use `.env` file.

```bash
# Files to update:
# 1. qwen_call.py     → os.getenv("DASHSCOPE_API_KEY")
# 2. qwen_img_descrip.py → os.getenv("DASHSCOPE_API_KEY")
# 3. xf_tts.py        → os.getenv("XF_APPID"), os.getenv("XF_API_KEY"), os.getenv("XF_API_SECRET")
# 4. tts_qwen.py      → same XF env vars
# 5. spark_demo.py    → os.getenv("SPARK_APPID"), os.getenv("SPARK_API_KEY"), os.getenv("SPARK_API_SECRET")
# C++ files (voice_assistant.cpp etc.) → read from config file or ROS parameter server
```

**Files to create:**

- `catkin_ws/src/.env` (gitignored)
- `catkin_ws/src/.env.example` (committed)
- `catkin_ws/src/.gitignore` (if not exists)

---

### Phase 1: Wait for Evaluation + Export Models

**Goal:** Once evaluation completes, export MedDef2 best model to deployment format.

#### 1.1 Check Evaluation Status

```bash
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && bash run/eval_tbcr_final.sh --status"
```

#### 1.2 Export Model to ONNX (for inference on server/robot)

```bash
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && source /data2/enoch/.virtualenvs/meddef_final/bin/activate && python -c \"
from ultralytics import YOLO
model = YOLO('runs/classify/train/tbcr/full/weights/best.pt')
model.export(format='onnx', imgsz=224, simplify=True)
\""
```

**Export targets:**

- `best.onnx` — for CPU inference or OpenVINO (good for robot deployment)
- `best_torchscript.pt` — for pure PyTorch inference

#### 1.3 Export Baseline for Comparison

```bash
# Export baseline too — needed to show adversarial vulnerability difference
python -c "
from ultralytics import YOLO
for variant in ['full', 'no_def', 'baseline']:
    model = YOLO(f'runs/classify/train/tbcr/{variant}/weights/best.pt')
    model.export(format='onnx', imgsz=224, simplify=True, name=f'{variant}')
"
```

---

### Phase 2: Create MedDef ROS Package

**Goal:** A new ROS package `jupiterobot2_meddef` that integrates adversarial classification.

#### 2.1 Package Structure

```
catkin_ws/src/jupiterobot2/jupiterobot2_meddef/
├── CMakeLists.txt
├── package.xml
├── launch/
│   └── meddef_demo.launch
├── scripts/
│   ├── meddef_classifier.py     ← Main classifier ROS node
│   ├── adversarial_demo.py      ← Attack + defense demo node
│   └── config_loader.py         ← .env/config loader
├── models/                      ← Symlink or copy of exported models
│   ├── full_best.onnx
│   └── baseline_best.onnx
└── data/
    └── tbcr/                    ← Sample test images for demo
```

#### 2.2 ROS Topics (MedDef Package)

```
Subscribes:
  /camera/color/image_raw (sensor_msgs/Image)  → classify incoming frames
  /meddef/classify_request (std_msgs/String)    → manual classification trigger

Publishes:
  /meddef/result (std_msgs/String)             → JSON: {class, confidence, variant}
  /meddef/adversarial_result (std_msgs/String) → JSON: attacked classification
  /voice/tts (std_msgs/String)                 → TTS announcement of results
```

#### 2.3 Integration with GUI

Add to `Robot_main.py`:

- MedDef panel/tab in the PyQt5 GUI
- Display: original image, clean classification, adversarial classification, defense comparison
- Toggle between `full` (MedDef with DAAM) and `baseline` (pure ViT, no defense)
- Show confidence bars for each class

---

### Phase 3: Speech-to-Text (STT) Improvement

**Goal:** Replace or supplement XFei IAT with a more robust local STT option.

#### 3.1 Current STT

- `jupiterobot2_voice_xf` — XFei SDK (requires Beijing API + internet)
- Works via binary SDK (C++ node)

#### 3.2 Options for Enhancement

1. **Whisper.cpp (Recommended for server)** — OpenAI Whisper in C++, runs locally on GPU
   - Good for thesis demo: no internet needed, fast on T4 GPU
2. **faster-whisper** — Python, runs on CUDA, very fast

```bash
# Install faster-whisper on server
pip install faster-whisper
# Usage: transcribes audio (WAV/MP3) → text → publish to /voice/tts
```

#### 3.3 New STT Node: `meddef_stt.py`

```python
# Uses faster-whisper on GPU
# Subscribes to audio topic or polls microphone
# Publishes transcribed text to /qwen_in (triggers Qwen LLM)
# Also routes medical queries to /meddef/classify_request
```

---

### Phase 4: GUI Enhancements for Defense Demo

**Goal:** Make the PyQt5 GUI visually demonstrate the adversarial robustness.

#### 4.1 New GUI Tab: "Defense Demo"

```
┌─────────────────────────────────────────────────┐
│  MEDDEF ADVERSARIAL DEFENSE DEMONSTRATION        │
├─────────────────────┬───────────────────────────┤
│  INPUT IMAGE        │  CLASSIFICATION RESULTS    │
│  [img display]      │  Clean:    ▓▓▓▓▓▓░░  85%  │
│                     │  Attacked: ▓░░░░░░░  12%  │
│  [Load Image]       │  Defended: ▓▓▓▓▓▓▓░  91%  │
├─────────────────────┼───────────────────────────┤
│  ATTACK CONFIG      │  MODEL COMPARISON          │
│  Type: [FGSM ▼]    │  Baseline (no DAAM): FAIL  │
│  Epsilon: [0.05]    │  MedDef   (w/ DAAM): PASS  │
│  [Run Attack]       │                            │
└─────────────────────┴───────────────────────────┘
```

#### 4.2 Required Changes to Robot_main.py

- Add ROS subscriber for `/meddef/result`
- Add new tab/panel widget
- Show live adversarial attack visualization
- Add voice announcement: "Detection result: Tuberculosis with 91% confidence. Defense active."

---

### Phase 5: Thesis Datasets — Training the Remaining Models

**Goal:** Expand evaluation beyond TBCR to support the thesis claims.

#### 5.1 Priority Order

1. **CCTS** (CT Cancer — 4 classes, ~1000 images) — small, fast to train
2. **SCISIC** (Skin cancer — 9 classes, ~2350 images) — medium
3. **MULTIC** (Multi-cancer — 8 classes, ~40k images) — large, most comprehensive

#### 5.2 Training Command (CCTS example)

```bash
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && source /data2/enoch/.virtualenvs/meddef_final/bin/activate
python train_meddef.py \
  --data /data2/enoch/ekd_coding_env/meddef_winlab/processed_data/ccts \
  --variant full --epochs 150 --batch 32 --device 0 \
  --name full --project runs/classify/train/ccts"
```

---

### Phase 6: Paper 2 (New Paper)

**Goal:** Write a second paper combining MedDef2 + new ideas for the thesis.

#### 6.1 Key Ideas to Combine

From Paper 1 (MedDef/ibmed):

- DAAM (AFD + MFE + MSF) — architectural defense
- Paradoxical pruning enhancement
- Accuracy-robustness complementarity

New ideas for Paper 2 (MedDef2+):

- **Multi-dataset generalization** — TBCR, CCTS, SCISIC, MULTIC, DERMNET
- **ViT backbone** (replacing ResNet) with CBAM + FrequencyDefense + PatchConsistency
- **Knowledge distillation** for model compression while preserving defense
- **Ablation study** across 6 variants — quantifying each component's contribution
- **Interactive demo** — robot demo as system paper contribution

#### 6.2 New Datasets for Second Paper

Focus on datasets not used in Paper 1:

- TBCR (TB detection) ← current evaluation
- CCTS (CT lung cancer)
- SCISIC (skin lesion — ISIC-based)
- MULTIC (multi-organ cancer)

---

## 5. Immediate Next Steps (Priority Order)

### Step 1: Fix API Keys (TODAY)

```bash
cd py/jup/catkin_ws/src
# Create .env and .env.example
# Update qwen_call.py, qwen_img_descrip.py, xf_tts.py, tts_qwen.py, spark_demo.py
```

### Step 2: Push to Server

```bash
# After API key cleanup:
rsync -avz --exclude='.env' \
  py/jup/catkin_ws/src/jupiterobot2/ \
  enoch@192.168.252.237:/data2/enoch/ekd_coding_env/jup/catkin_ws/src/jupiterobot2/
```

### Step 3: Monitor Evaluation

```bash
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && bash run/eval_tbcr_final.sh --status"
```

### Step 4: Export Models After Evaluation Completes

```bash
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && source /data2/enoch/.virtualenvs/meddef_final/bin/activate && python -c '...'
```

### Step 5: Create jupiterobot2_meddef Package

- Write `meddef_classifier.py` ROS node
- Integrate with GUI

### Step 6: Run Full System Test on Server

```bash
ssh -p 22 enoch@192.168.252.237 "source /opt/ros/noetic/setup.bash && source /data2/enoch/ekd_coding_env/jup/catkin_ws/devel/setup.bash && roslaunch jupiterobot2_qt launch_qt.launch"
```

---

## 6. Key SSH Commands Reference

```bash
# Check GPU / training status
ssh -p 22 enoch@192.168.252.237 "nvidia-smi"

# Check evaluation progress
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && bash run/eval_tbcr_final.sh --status"

# Full evaluation sweep progress
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && bash run/eval_tbcr_final.sh --watch"

# Check master log
ssh -p 22 enoch@192.168.252.237 "tail -20 /data2/enoch/ekd_coding_env/ultralytics/logs/tbcr_final_eval/master.log"

# Check distillation status
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && bash run/distill_tbcr_final.sh --status 2>/dev/null"

# Launch GUI (needs display, use X11 forwarding)
ssh -X -p 22 enoch@192.168.252.237 "source /opt/ros/noetic/setup.bash && source ~/ekd_coding_env/jup/catkin_ws/devel/setup.bash && roslaunch jupiterobot2_qt launch_qt.launch"

# Rebuild catkin workspace
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/jup/catkin_ws && source /opt/ros/noetic/setup.bash && catkin_make 2>&1 | tail -20"

# Push local src changes to server
rsync -avz -e "ssh -p 22" \
  /Users/ekd/Documents/coding/py/jup/catkin_ws/src/jupiterobot2/ \
  enoch@192.168.252.237:/data2/enoch/ekd_coding_env/jup/catkin_ws/src/jupiterobot2/

# Sync ultralytics training scripts to server
rsync -avz -e "ssh -p 22" \
  /Users/ekd/Documents/coding/py/ultralytics/ \
  enoch@192.168.252.237:/data2/enoch/ekd_coding_env/ultralytics/ \
  --exclude='runs/' --exclude='.git/' --exclude='*.pyc' --exclude='__pycache__/'
```

---

## 7. Architecture Summary (Full System)

```
┌─────────────────────────────────────────────────────────────────┐
│                  JupiterRobot2 ROS System                        │
│                                                                   │
│  ┌──────────────┐    ┌──────────────┐    ┌────────────────────┐ │
│  │ Camera       │    │ YOLOv5       │    │ MedDef2 Classifier │ │
│  │ (Astra)      │───▶│ Mask/Object  │    │ (TBCR / CCTS)      │ │
│  │              │    │ Detection    │    │ full + baseline     │ │
│  └──────────────┘    └──────────────┘    └────────────────────┘ │
│         │                   │                       │            │
│         └──────────────────▶│◀─────────── ROS ──────┘            │
│                             ▼                                     │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                PyQt5 Main Window (Robot_main.py)          │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────────┐  │   │
│  │  │ Camera   │ │ Qwen LLM │ │ Defense  │ │ Nav/Arm    │  │   │
│  │  │ View     │ │ Chat     │ │ Demo     │ │ Control    │  │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └────────────┘  │   │
│  └──────────────────────────────────────────────────────────┘   │
│         │                   │                                     │
│         ▼                   ▼                                     │
│  ┌──────────────┐    ┌──────────────────────────┐               │
│  │ XFei TTS     │    │ Qwen3-32B LLM            │               │
│  │ Speech Out   │    │ (DashScope API)           │               │
│  └──────────────┘    └──────────────────────────┘               │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ XFei IAT / Whisper STT → /voiceWords → /qwen_in         │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘

GPU Server (192.168.252.237) — 4× Tesla T4
├── MedDef2 Training/Evaluation (ongoing)
├── ROS runtime (catkin_ws)
└── Model weights: runs/classify/train/tbcr/{variant}/weights/best.pt
```

---

## 8. MedDef2 Architecture (Key Technical Details)

### DAAM Components (Defense-Aware Attention Mechanism)

1. **CBAM** — Channel + Spatial attention (squeezes adversarial noise)
2. **FrequencyDefense** — Filters high-frequency adversarial perturbations
3. **PatchConsistency** — Enforces cross-patch consistency (kills patch attacks)
4. **DefenseModule** — Core adversarial feature suppression module

### 6 Ablation Variants

| Variant    | CBAM | FreqDef | PatchCon | DefMod | Purpose                  |
| ---------- | :--: | :-----: | :------: | :----: | ------------------------ |
| `full`     |  ✓   |    ✓    |    ✓     |   ✓    | Best defense             |
| `no_def`   |  ✓   |    ✓    |    ✓     |   ✗    | Without DefenseModule    |
| `no_freq`  |  ✓   |    ✗    |    ✓     |   ✓    | Without FrequencyDefense |
| `no_patch` |  ✓   |    ✓    |    ✗     |   ✓    | Without PatchConsistency |
| `no_cbam`  |  ✗   |    ✓    |    ✓     |   ✓    | Without CBAM             |
| `baseline` |  ✗   |    ✗    |    ✗     |   ✗    | Pure ViT (control)       |

### Model Specs (small depth)

- Parameters: ~3.4M (small) to ~86M (large)
- Input: 224×224 RGB
- Training config: AdamW, lr=0.001, cosine LR, batch=32, 150 epochs
- Augmentation: RandAugment, MixUp (0.2), CutMix (0.1), random erasing (0.4)

---

## 9. Files to Create / Modify (Checklist)

### Security Fix

- [ ] `catkin_ws/src/.env` — secrets file (gitignored)
- [ ] `catkin_ws/src/.env.example` — template (committed)
- [ ] `catkin_ws/src/.gitignore` — ignore .env
- [ ] `qwen_call.py` — use `os.getenv("DASHSCOPE_API_KEY")`
- [ ] `qwen_img_descrip.py` — use `os.getenv("DASHSCOPE_API_KEY")`
- [ ] `xf_tts.py` — use env vars for APPID/APIKey/APISecret
- [ ] `tts_qwen.py` — use env vars for APPID/APIKey/APISecret
- [ ] `spark_demo.py` — use env vars

### New Package: jupiterobot2_meddef

- [ ] `CMakeLists.txt`
- [ ] `package.xml`
- [ ] `scripts/meddef_classifier.py` — MedDef2 ONNX inference ROS node
- [ ] `scripts/adversarial_demo.py` — attack + defense comparison
- [ ] `scripts/config_loader.py` — load .env / ROS params
- [ ] `launch/meddef_demo.launch`

### GUI Updates (Robot_main.py)

- [ ] Add MedDef result subscriber
- [ ] Add defense demo panel/tab
- [ ] Show clean vs adversarial vs defended results

### STT Upgrade

- [ ] `scripts/faster_whisper_stt.py` — Whisper STT node (server GPU)
- [ ] `launch/whisper_stt.launch`

---

## 10. Notes on Thesis Structure

**Thesis Title (Draft):** "MedDef2: Multi-Component Defense-Aware Vision Transformers for Adversarial Robustness in Medical Image Classification"

**Chapters:**

1. Introduction — adversarial threat in medical AI
2. Related Work — adversarial attacks, ViT, medical imaging AI
3. MedDef Architecture — DAAM components, ViT backbone, pruning
4. Datasets & Preprocessing — 5+ medical imaging datasets
5. Experiments & Results — ablation study, multi-dataset evaluation
6. System Integration — robot demo, real-world deployment
7. Conclusion — contributions, future work

**Key Claims to Support:**

1. ViT + DAAM resolves accuracy-robustness trade-off
2. Each DAAM component contributes independently (ablation)
3. Knowledge distillation preserves defense while compressing
4. System works in real-time on resource-constrained hardware (robot demo)

---

_This document is the living master plan — update as work progresses._
