# Master Plan: Unified Adversarial Defense Thesis

## MSc Computer Science — University of Jinan (济南大学)

**Last Updated:** April 7, 2026  
**Author:** Enoch Kwateh Dongbo (ekd)  
**Server:** `ssh -p 22 enoch@192.168.252.237`  
**Server Root:** `/data2/enoch/ekd_coding_env/`  
**Python Env:** `/data2/enoch/.virtualenvs/meddef_final/bin/activate`  
**Thesis TOC:** `py/latex/thesis/ujn_thesis/THESIS_TOC.md`

---

## 1. Project Overview

This thesis combines **three research tracks** into a unified adversarial defense framework spanning CNNs, Vision Transformers, and Large Language Models, with an integrated robotic demonstration platform.

### Track 1: MedDef — CNN Defense (PUBLISHED)

ResNet backbone + **Defense-Aware Attention Mechanism (DAAM)** comprising AFD + MFE + MSF + Self-Attention.

- **Codebase:** `py/meddef_winlab/model/meddef/resnet/meddef1/`
- **Paper:** `latex/ekd_papers/ibmed/main_anonymous.tex`
- **Datasets:** ROCT (84k images), Chest X-Ray (5.8k images)
- **Key Results:** 97–99% clean accuracy, PGD ASR ~2–3%, pruning paradox at 30–50% sparsity
- **Ablation Variants:** Full, No-AFD, No-AFD-MFE, No-AFD-MFE-MSF
- **Status:** ✅ Published / submitted

### Track 2: MedDef-VISTA — ViT Defense (IN TRAINING)

Vision Transformer + CBAM + FrequencyDefense + PatchConsistency + DefenseModule + Defensive Distillation.

- **Codebase:** `py/ultralytics/ultralytics/models/meddef/meddef2/`
- **Training Scripts:** `py/ultralytics/run/` (`distill_tbcr_final.sh`, `export_onnx.sh`)
- **Primary Dataset:** TBCR (4,200 images, Normal/Tuberculosis)
- **Upcoming Datasets:** MULTIC (40k), CCTS (~1k), SCISIC (~2.3k), DermNet (~19.5k)
- **Ablation Variants:** Full, NoDef, NoFreq, NoPatch, NoCBAM, Baseline — each × 3 stages (stage1, distill_v1, distill_v2)
- **Status:** 🔄 Distill_v2 training (4/6 complete, 2 in progress)

### Track 3: LLMShield — LLM Defense (PLANNED)

Layered adversarial defense for Large Language Models with pre/mid/post inference guard layers.

- **Codebase:** `py/llm/project0/`
- **Architecture:** `llmshield/` (general) + `meddef/` (medical-specialized) + `shared/`
- **Defense Layers:** Intent classification → Policy guardrails → Safety scoring
- **Targets:** ≥60% ASR reduction, ≤10% latency overhead
- **Status:** 📋 Architecture defined, code scaffolded, early development

### Integration Platform: JupiterRobot2 GUI

ROS 1 (Noetic) + PyQt5 interactive robot with live defense demonstration.

- **Codebase:** `py/jup/catkin_ws/src/`
- **Components:** YOLOv5 vision, XFei TTS/STT, Qwen3-32B LLM, MedDef classifier
- **MedDef Package:** `jupiterobot2_meddef/` (dual backend: PyTorch + ONNX, adversarial demo)
- **Status:** ✅ Package created, models verified working (full 96.43%, baseline 95.95%)

---

## 2. Current Status (April 7, 2026)

### 2.1 MedDef-VISTA Distill_v2 Training (T=50, α=0.9)

| Variant  | Epoch   | Top-1 Acc | Top-5 Acc | Loss  | GPU | Status      |
| -------- | ------- | --------- | --------- | ----- | --- | ----------- |
| full     | 100/100 | 95.48%    | 100%      | 0.163 | —   | ✅ COMPLETE |
| no_def   | 100/100 | 94.29%    | 100%      | 0.209 | —   | ✅ COMPLETE |
| no_freq  | 100/100 | 97.14%    | 100%      | 0.135 | —   | ✅ COMPLETE |
| no_patch | 100/100 | 95.71%    | 100%      | 0.161 | —   | ✅ COMPLETE |
| no_cbam  | 100/100 | 94.52%    | 100%      | 0.211 | —   | ✅ COMPLETE |
| baseline | 100/100 | 95.24%    | 100%      | 0.200 | —   | ✅ COMPLETE |

**All 6 distill_v2 runs COMPLETE.** Adversarial evaluation running on 4 GPUs.

### 2.2 Key Scientific Finding from v1

> **"Clean-performance gains did not automatically yield robustness gains."**
>
> Baseline (pure ViT, no defense) was the MOST robust in stage1 (24.43% mean robust acc).
> Full model was weakest (15.77% stage1 → 21.37% after distill v1).
>
> **Implication:** Defense modules act as feature enhancers but require defensive distillation
> to transfer that benefit to adversarial robustness. This motivated distill_v2 (T=50, α=0.9).

### 2.3 Completed Tasks

- ✅ Security cleanup: All API keys moved to `.env` with `python-dotenv`
- ✅ Chinese→English translation: All comments in 6+ files
- ✅ `jupiterobot2_meddef` ROS package: classifier + adversarial demo + launch file
- ✅ Thesis TOC: `py/latex/thesis/ujn_thesis/THESIS_TOC.md`
- ✅ ONNX export script: `py/ultralytics/run/export_onnx.sh`
- ✅ Server environment: micromamba + ROS Noetic (robostack) + PyTorch CPU + PyQt5
- ✅ ONNX→PyTorch switch: defense layers (FFT, PatchCon, AdaptiveAvgPool2d) not ONNX-traceable
- ✅ ROS scripts rewritten for PyTorch inference with real FGSM/PGD attacks
- ✅ GELU compatibility fix for torch 1.10→2.x checkpoints
- ✅ Pushed to GitHub: ultralytics (7d6febb), catkin_ws (3453295)

### 2.4 Available Datasets (Server)

| ------------ | -------------- | --------------------------------------------------------------------- | ------- |
| `tbcr` | TB Chest X-Ray | Normal, Tuberculosis | 4,200 |
| `ccts` | CT Cancer Scan | normal, large.cell.carcinoma, adenocarcinoma, squamous.cell.carcinoma | ~1,000 |
| `scisic` | Skin Cancer | 9 classes (melanoma, nevus, BCC, etc.) | ~2,300 |
| `dermnet` | Dermatology | 23 disease classes | ~19,500 |
| `multic` | Multi-Cancer | 8 cancer types | ~40,000 |
| `roct` | Retinal OCT | CNV, DME, Drusen, Normal | 84,484 |
| `chest_xray` | Chest X-Ray | Normal, Pneumonia | 5,856 |

### 2.5 JupiterRobot2 GUI — Current State

**Location (local):** `py/jup/catkin_ws/src/`  
**Location (server):** `/data2/enoch/ekd_coding_env/jup/catkin_ws/src/`  
**Status:** Local and server files are **in sync** (same Python/YAML/shell files).  
**Server has:** Full catkin build artifacts (`build/`, `devel/`)

#### Server Environment (ros_noetic)

Installed via micromamba 2.5.0 + robostack (no sudo required):

```bash
# Activate
export MAMBA_ROOT_PREFIX=/data2/enoch/micromamba
eval "$(~/bin/micromamba shell hook -s bash)"
micromamba activate ros_noetic
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH  # cv2 fix
```

- Python 3.9.18, rospy, cv_bridge, catkin_tools
- PyTorch 2.8.0+cpu, torchvision 0.23.0+cpu (for inference)
- PyQt5 5.15.11 (for GUI)
- GELU fix needed: `module.approximate = 'none'` for torch 1.10 checkpoints on torch 2.x

#### Backend Strategy (PyTorch-first + ONNX optional)

Some defense layers are not ONNX-traceable:
- `FrequencyDefense`: `torch.fft` ops not supported
- `PatchConsistency`: data-dependent loops with `.any()` bake as constants
- `DefenseModule/MultiScaleFeatures`: `AdaptiveAvgPool2d((4,4),(8,8))` on 14×14 maps

Bypassing defenses during ONNX export produces a faithful export (0.000000 diff), but the
defense-aware head degrades to ~38.81% accuracy when those features are removed.

Current approach is dynamic:
- **PyTorch (.pt):** primary path for full robustness (all defense layers preserved)
- **ONNX (.onnx):** optional fallback path for lightweight deployment/benchmarking
- ROS nodes auto-detect backend from model extension and run accordingly

#### X11 Forwarding (GUI Display)

**Server:** X11Forwarding enabled, xauth present  
**Mac:** XQuartz required (`brew install --cask xquartz`, needs logout/login after install)

```bash
# Connect with X11 forwarding
ssh -X -p 22 enoch@192.168.252.237

# Or with compression for better performance
ssh -X -C -p 22 enoch@192.168.252.237
```

#### Model Paths (.env)

```
MEDDEF_ULTRALYTICS_DIR=/data2/enoch/ekd_coding_env/ultralytics
MEDDEF_MODEL_DIR=/data2/enoch/ekd_coding_env/ultralytics/runs/classify/train_tbcr_final/tbcr
MEDDEF_FULL_MODEL=full_small/distill_v2/weights/best.pt
MEDDEF_BASELINE_MODEL=baseline_small/distill_v2/weights/best.pt
```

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

## 3. Phase-by-Phase Action Plan

### Phase 0: Security Cleanup ✅ COMPLETE

- All API keys moved to `.env` with `python-dotenv`
- `.env.example` committed, `.env` gitignored
- All Chinese comments translated to English

### Phase 1: Complete Distill_v2 Training → Adversarial Evaluation (✅ Training Done, Eval Running)

**Goal:** All 6 distill_v2 runs complete. Adversarial evaluation in progress on 4 GPUs.

#### 1.1 Monitor Training

```bash
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && \
  for v in full no_def no_freq no_patch no_cbam baseline; do \
    csv=runs/classify/train_tbcr_final/tbcr/\${v}_small/distill_v2/results.csv; \
    rows=\$(wc -l < \$csv 2>/dev/null || echo 0); \
    echo \"\${v}: \$((rows-1))/100 epochs\"; done"
```

#### 1.2 Run Adversarial Evaluation (after all training completes)

```bash
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && \
  source /data2/enoch/.virtualenvs/meddef_final/bin/activate && \
  bash run/eval_tbcr_final.sh"
```

#### 1.3 Backend Deployment Policy

Use a **dual-backend policy**:
- Export ONNX where needed for lightweight deployment/compatibility
- Use PyTorch for full-defense production inference
- Keep backend selection dynamic in ROS (`.pt` → PyTorch, `.onnx` → ONNX)

This keeps the system robust and not backend-limited.

**Models verified:** full 96.43% (Normal 98.57%, TB 85.71%), baseline 95.95%  
**FGSM robustness:** full 85% vs baseline 60% at ε=0.005

---

### Phase 2: GUI Integration (In Progress)

**Goal:** Deploy PyTorch models into `jupiterobot2_meddef` and integrate with PyQt5 GUI.

#### 2.1 Package Structure (✅ Created)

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

### Phase 5: Future Multi-Dataset Extension (Post-Thesis)

**Goal:** Extend MedDef-VISTA to additional datasets for future publications.

**Note:** Current thesis uses **TBCR only** for all MedDef-VISTA experiments.
MedDef (CNN, Chapter 3) uses ROCT and Chest X-Ray from the published paper.

#### 5.1 Available Datasets for Future Work

1. **MULTIC** (40k images, 8 cancer types — strongest generalization evidence)
2. **CCTS** (CT cancer, 4 classes — different imaging modality)
3. **SCISIC** (skin cancer, 9 classes — high class diversity)
4. **DermNet** (23 classes — stress-tests scalability)
5. **DermNet** (23 classes — stress-tests scalability)

#### 5.2 Training Pipeline Per Dataset

```bash
# For each dataset: train all 6 variants × stage1, then distill_v2
# Reuse the same scheduler script pattern as distill_tbcr_final.sh
```

---

### Phase 6: LLMShield Development

**Goal:** Implement and evaluate the LLM adversarial defense framework.

#### 6.1 Architecture Implementation

- Implement pre-inference pipeline: intent classifier + input sanitizer
- Implement mid-inference: policy guardrails + constrained decoding
- Implement post-inference: safety scorer + output auditor
- Medical specialization: domain-aware defense for medical Q&A

#### 6.2 Evaluation

- Attack benchmarks: AdvBench, JailbreakBench, medical prompts
- Metrics: ASR reduction (target ≥60%), latency overhead (target ≤10%)
- Comparison with existing approaches (Llama Guard, NeMo Guardrails)

---

### Phase 7: Thesis Writing

**Goal:** Write all thesis chapters following the TOC at `py/latex/thesis/ujn_thesis/THESIS_TOC.md`.

#### 7.1 Writing Order (Recommended)

1. **Chapter 3 (MedDef CNN)** — adapt from published paper `latex/ekd_papers/ibmed/main_anonymous.tex`
2. **Chapter 4 (MedDef-VISTA)** — write after all distill_v2 + evaluation completes
3. **Chapter 2 (Literature Review)** — build from Chapters 3–5 references
4. **Chapter 5 (LLMShield)** — write after implementation + evaluation
5. **Chapter 6 (System Integration)** — write after GUI demo working
6. **Chapter 1 (Introduction)** — write last (overview of all contributions)
7. **Chapter 7 (Conclusion)** — write last

#### 7.2 LaTeX Files

- **Template:** `py/latex/thesis/ujn_thesis/main.tex` (needs metadata update — currently has placeholder student info)
- **Chapters:** `py/latex/thesis/ujn_thesis/chapter/ch1_introduction.tex` through `ch5_conclusion.tex`
- **Note:** Current template has 5 chapters — need to expand to 7 for our thesis structure

### Phase 8: Paper 2 (New Paper)

**Goal:** Second publication combining MedDef-VISTA results.

- **Focus:** Multi-dataset ViT defense + defensive distillation findings
- **Key contributions:** v1→v2 distillation insight, ablation across 6 variants, cross-dataset generalization
- **Venue:** Target a medical AI or security conference/journal

### Phase 9: Web/Mobile Apps (Future)

**Goal:** Deploy defense models via CareSphere platform.

- Web dashboard for medical image classification with defense visualization
- Mobile app for on-device inference (ONNX → Core ML / TensorFlow Lite)
- API for remote inference with LLMShield safety layer

---

## 4. Immediate Next Steps (Priority Order)

### NOW: Adversarial Evaluation Running

```bash
# Monitor eval progress (4 variants on GPUs 0-3)
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && \
  for v in full no_def no_freq no_patch no_cbam baseline; do \
    log=logs/tbcr_final_eval_distill_v2/\${v}_distill.log; \
    [ -f \"\$log\" ] && echo \"\$v: \$(grep -c 'robust=' \"\$log\") attacks done\"; done"
```

### WHEN EVAL COMPLETES:

1. Compile all adversarial robustness results into comparison tables
2. Generate visualization plots for thesis Chapter 4
3. Test X11 forwarding for GUI demo (XQuartz + `ssh -X`)
4. Add MedDef button to Robot_main.py GUI

### WHILE WAITING:

1. Start writing Chapter 3 (MedDef CNN paper content → thesis chapter)
2. Update `main.tex` metadata (student name, title, supervisor)
3. Begin LLMShield implementation in `py/llm/project0/`

---

## 5. Key SSH Commands Reference

```bash
# Check GPU / training status
ssh -p 22 enoch@192.168.252.237 "nvidia-smi"

# Check distill_v2 progress
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && \
  for v in full no_def no_freq no_patch no_cbam baseline; do \
    csv=runs/classify/train_tbcr_final/tbcr/\${v}_small/distill_v2/results.csv; \
    rows=\$(wc -l < \$csv 2>/dev/null || echo 0); \
    echo \"\${v}: \$((rows-1))/100 epochs\"; done"

# Export ONNX (optional fallback / deployment benchmark)
ssh -p 22 enoch@192.168.252.237 "cd /data2/enoch/ekd_coding_env/ultralytics && \
  source /data2/enoch/.virtualenvs/meddef_final/bin/activate && \
  bash run/export_onnx.sh"

# Launch GUI (needs XQuartz on Mac + X11 forwarding)
ssh -X -C -p 22 enoch@192.168.252.237
# Then on server:
export MAMBA_ROOT_PREFIX=/data2/enoch/micromamba
eval "$(~/bin/micromamba shell hook -s bash)"
micromamba activate ros_noetic
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
source ~/ekd_coding_env/jup/catkin_ws/devel/setup.bash
roslaunch jupiterobot2_qt launch_qt.launch

# Rebuild catkin workspace (using micromamba ros_noetic)
ssh -p 22 enoch@192.168.252.237 "export MAMBA_ROOT_PREFIX=/data2/enoch/micromamba && \
  eval \"\$(~/bin/micromamba shell hook -s bash)\" && micromamba activate ros_noetic && \
  cd /data2/enoch/ekd_coding_env/jup/catkin_ws && catkin_make 2>&1 | tail -20"

# Push local src changes to server
rsync -avz -e "ssh -p 22" \
  /Users/ekd/Documents/coding/py/jup/catkin_ws/src/jupiterobot2/ \
  enoch@192.168.252.237:/data2/enoch/ekd_coding_env/jup/catkin_ws/src/jupiterobot2/

# Sync ultralytics scripts to server
rsync -avz -e "ssh -p 22" \
  /Users/ekd/Documents/coding/py/ultralytics/ \
  enoch@192.168.252.237:/data2/enoch/ekd_coding_env/ultralytics/ \
  --exclude='runs/' --exclude='.git/' --exclude='*.pyc' --exclude='__pycache__/'
```

---

## 6. Architecture Summary

```
┌─────────────────── THESIS: Unified Adversarial Defense ───────────────────┐
│                                                                            │
│   Track 1: MedDef (CNN)         Track 2: MedDef-VISTA (ViT)              │
│   ├── ResNet + DAAM             ├── ViT + CBAM + FreqDef + PatchCon      │
│   ├── AFD + MFE + MSF           ├── DefenseModule                        │
│   ├── Pruning paradox           ├── Defensive distillation (T=50,α=0.9)  │
│   ├── ROCT + Chest X-Ray        ├── TBCR + MULTIC + CCTS + SCISIC       │
│   └── Published ✅              └── Training 🔄                          │
│                                                                            │
│   Track 3: LLMShield (LLM)     Integration: JupiterRobot2               │
│   ├── Pre/Mid/Post inference     ├── ROS 1 Noetic + PyQt5               │
│   ├── Intent → Guardrail → Audit ├── Dynamic backend (.pt/.onnx)         │
│   ├── Medical specialization     ├── Adversarial demo GUI tab            │
│   └── Planned 📋                └── Models verified ✅                   │
│                                                                            │
│   Server: 192.168.252.237 — 4× Tesla T4 GPUs                             │
│   Thesis: py/latex/thesis/ujn_thesis/                                     │
│   TOC: py/latex/thesis/ujn_thesis/THESIS_TOC.md                          │
└────────────────────────────────────────────────────────────────────────────┘
```

### MedDef-VISTA Ablation Matrix

| Variant    | CBAM | FreqDef | PatchCon | DefMod | Purpose                  |
| ---------- | :--: | :-----: | :------: | :----: | ------------------------ |
| `full`     |  ✓   |    ✓    |    ✓     |   ✓    | Full defense             |
| `no_def`   |  ✓   |    ✓    |    ✓     |   ✗    | Without DefenseModule    |
| `no_freq`  |  ✓   |    ✗    |    ✓     |   ✓    | Without FrequencyDefense |
| `no_patch` |  ✓   |    ✓    |    ✗     |   ✓    | Without PatchConsistency |
| `no_cbam`  |  ✗   |    ✓    |    ✓     |   ✓    | Without CBAM             |
| `baseline` |  ✗   |    ✗    |    ✗     |   ✗    | Pure ViT (control)       |

---

## 7. Codebase Map

| Component          | Location                      | Key Files                                                          |
| ------------------ | ----------------------------- | ------------------------------------------------------------------ |
| MedDef (CNN)       | `py/meddef_winlab/`           | `model/meddef/resnet/meddef1/meddef1.py` + ablation variants       |
| MedDef Paper       | `latex/ekd_papers/ibmed/`     | `main_anonymous.tex`                                               |
| MedDef-VISTA (ViT) | `py/ultralytics/`             | `ultralytics/models/meddef/meddef2/variants.py`, `distillation.py` |
| Training/Export    | `py/ultralytics/run/`         | `distill_tbcr_final.sh`, `export_onnx.sh`, `eval_tbcr_final.sh`    |
| LLMShield          | `py/llm/project0/`            | `llmshield/`, `shared/`, `meddef/`                                 |
| GUI/Robot          | `py/jup/catkin_ws/src/`       | `jupiterobot2_meddef/`, `jupiterobot2_qt/`, `qwen_ros/`            |
| Thesis LaTeX       | `py/latex/thesis/ujn_thesis/` | `main.tex`, `chapter/`, `THESIS_TOC.md`                            |
| Master Plan        | `py/jup/`                     | `THESIS_MASTER_PLAN.md` (this file)                                |

---

## 8. Checklist

### ✅ Completed

- [x] Security cleanup: API keys → `.env`
- [x] Chinese→English translation
- [x] `jupiterobot2_meddef` ROS package created
- [x] Thesis TOC written
- [x] ONNX export script created
- [x] Master plan updated for all 3 tracks
- [x] Distill_v2 training: all 6/6 complete (100 epochs each)
- [x] Server env: micromamba + ROS Noetic + PyTorch CPU + PyQt5 (no sudo)
- [x] Backend policy defined: PyTorch-first + ONNX optional fallback
- [x] ROS scripts rewritten as dual-backend: `meddef_classifier.py`, `adversarial_demo.py`
- [x] Catkin workspace built on server
- [x] GitHub pushed: ultralytics (7d6febb), catkin_ws (3453295)

### 🔄 In Progress

- [ ] Adversarial evaluation (4 variants running on GPUs 0-3, 2 queued)
- [ ] X11 forwarding setup (XQuartz installing on Mac)
- [ ] MedDef button integration in GUI (Robot_main.py, cmds.py)

### 📋 Next Up

- [ ] Test X11 forwarding: `ssh -X` → launch PyQt5 GUI from server
- [ ] Add MedDef button to Robot_main.py GUI (Computer Vision tab)
- [ ] Update `main.tex` metadata (student name, title, supervisor)
- [ ] Write Chapter 3 (MedDef CNN — from published paper)
- [ ] Write Chapter 4 (MedDef-VISTA — after eval results)
- [ ] Implement LLMShield core pipeline
- [ ] Multi-dataset training (MULTIC, CCTS, SCISIC)
- [ ] GUI defense demo integration
- [ ] Write remaining thesis chapters
- [ ] Paper 2 submission

---

_This document is the living master plan — update as work progresses._
