# Face Mask Detection Setup Guide

## Overview

This guide shows you how to integrate your trained YOLOv5 face mask detection model into the Jupiter Robot ROS system.

## Your Trained Models

You have the following trained models available:

```
yolov5/runs/train/mask100/weights/
├── best.pt       (PyTorch model - 100 epochs)
└── best.onnx     (ONNX export - 100 epochs)

yolov5/runs/train/mask200/weights/
├── best.pt       (PyTorch model - 200 epochs)
└── best.onnx     (ONNX export - 200 epochs)
```

**Recommendation:** Use `mask200/weights/best.pt` (200 epochs) for better accuracy, or `mask200/weights/best.onnx` for faster inference.

---

## Step 1: Configure the Detection Script

You need to tell the detector to use your trained model instead of the default YOLOv5s model.

### Option A: Modify detector_cn.py (Recommended)

Edit: `catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/scripts/detector_cn.py`

Find this line (around line 70):

```python
weights=ROOT / 'yolov5s.pt',  # model.pt path(s)
```

**Change it to:**

```python
weights=ROOT / 'runs/train/mask200/weights/best.pt',  # YOUR trained face mask model
```

Also find this line (around line 89-94):

```python
self.names = ['人', '自行车', '汽车', ...]  # Chinese class names
```

**Change it to:**

```python
self.names = ['with_mask', 'without_mask', 'mask_weared_incorrect']  # Face mask classes
```

### Option B: Use Launch File Parameters (Alternative)

If you want to keep the detector_cn.py flexible, you can pass the weights path as a ROS parameter.

Edit: `catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/launch/face_mask_detection.launch`

Add this parameter to the face_mask_detection node:

```xml
<node pkg="jupiterobot2_vision_yolov5"
      type="object_detection_cn.py"
      name="face_mask_detection"
      output="screen">

    <!-- Add these parameters -->
    <param name="weights_path" value="$(find jupiterobot2_vision_yolov5)/../../../../../../yolov5/runs/train/mask200/weights/best.pt"/>
    <param name="data_yaml" value="$(find jupiterobot2_vision_yolov5)/data/face_mask.yaml"/>
    <param name="conf_thres" value="0.5"/>  <!-- Confidence threshold -->
    <param name="iou_thres" value="0.45"/>  <!-- NMS IoU threshold -->

</node>
```

Then modify `object_detection_cn.py` to read these parameters (see Step 4 for details).

---

## Step 2: Verify Class Names Configuration

Your trained model has 3 classes. Make sure they match everywhere:

### In face_mask.yaml (already configured):

```yaml
nc: 3
names:
  0: with_mask
  1: without_mask
  2: mask_weared_incorrect
```

### In detector_cn.py (change this):

```python
self.names = ['with_mask', 'without_mask', 'mask_weared_incorrect']
```

---

## Step 3: Test the Detection

### Build the workspace (if needed):

```bash
cd ~/Documents/coding_env/py/jupiter_robot/catkin_ws
source devel/setup.bash
catkin_make
```

### Run the face mask detection:

**Terminal 1 - Start ROS Core:**

```bash
roscore
```

**Terminal 2 - Start Camera:**

```bash
source ~/Documents/coding_env/py/jupiter_robot/catkin_ws/devel/setup.bash
roslaunch ros_astra_camera astra.launch
```

**Terminal 3 - Start Face Mask Detection:**

```bash
source ~/Documents/coding_env/py/jupiter_robot/catkin_ws/devel/setup.bash
roslaunch jupiterobot2_vision_yolov5 face_mask_detection.launch
```

**Terminal 4 - (Optional) Start Speech Alerts:**

```bash
source ~/Documents/coding_env/py/jupiter_robot/catkin_ws/devel/setup.bash
rosrun jupiterobot2_vision_yolov5 face_mask_alert.py
```

---

## Step 4: Integrate with GUI

The GUI should already be subscribing to the `yolo/object_info` topic. Here's how to verify:

### Check Topic Publishing:

```bash
rostopic list | grep yolo
# Should show: /yolo/object_info

rostopic echo /yolo/object_info
# Should show detection results
```

### GUI Integration Points:

1. **Detection Display:** The GUI should subscribe to `/yolo/object_info` (YoloMsg)
2. **Speech/TTS:** The GUI or face_mask_alert.py publishes to `/voice/tts` (String)
3. **Camera Feed:** The GUI subscribes to `/camera/color/image_raw` (Image)

---

## Step 5: Configure Detection Parameters

You can tune these parameters for better performance:

### In detector_cn.py `__init__`:

```python
conf_thres=0.5,      # Confidence threshold (0.25-0.8)
                     # Higher = fewer false positives
                     # Lower = more detections

iou_thres=0.45,      # NMS IoU threshold (0.3-0.6)
                     # Controls overlapping box removal

max_det=10,          # Maximum detections per image
                     # For face mask, 10-20 is reasonable
```

### Recommended Settings for Face Mask Detection:

```python
conf_thres=0.5,      # 50% confidence minimum
iou_thres=0.45,      # Standard NMS threshold
max_det=10,          # Up to 10 faces per frame
```

---

## Step 6: Speech/TTS Integration

The `face_mask_alert.py` script (already translated to English) will:

1. Subscribe to `/yolo/object_info`
2. Count mask violations
3. Publish English alerts to `/voice/tts`

### Alert Messages (now in English):

- **No mask detected:**

  - "Person detected without a mask. Please wear a mask."
  - "Please wear a mask to protect yourself and others."
  - "Reminder: Please wear your mask properly."

- **Incorrect mask:**

  - "Mask detected but worn incorrectly. Please adjust."
  - "Please wear your mask properly, covering nose and mouth."
  - "Incorrect mask placement detected. Please adjust your mask."

- **With mask:**
  - "Great! Everyone is wearing masks correctly."
  - "Mask worn correctly. Thank you for your cooperation."
  - "Proper mask usage detected. Keep it up!"

### Adjust Alert Cooldown:

```python
self.alert_cooldown = 5.0  # seconds between alerts
```

---

## Step 7: Troubleshooting

### Problem: Model not loading

**Solution:** Check the path in detector_cn.py:

```bash
ls -la ~/Documents/coding_env/py/jupiter_robot/yolov5/runs/train/mask200/weights/best.pt
```

### Problem: Wrong class names

**Solution:** Verify the model was trained with these exact class names:

```
0: with_mask
1: without_mask
2: mask_weared_incorrect
```

### Problem: Low FPS

**Solutions:**

- Use GPU: Change `device=''` to `device='0'` (if you have CUDA)
- Use ONNX: Change weights to `best.onnx` instead of `best.pt`
- Lower resolution: Change `imgsz=(640, 640)` to `imgsz=(416, 416)`

### Problem: Too many false positives

**Solution:** Increase confidence threshold:

```python
conf_thres=0.6  # or 0.7 for stricter detection
```

### Problem: Missing detections

**Solution:** Decrease confidence threshold:

```python
conf_thres=0.3  # or 0.4 for more detections
```

---

## Quick Start Commands

### Full System Launch (All in one):

```bash
# Terminal 1
cd ~/Documents/coding_env/py/jupiter_robot/catkin_ws
source devel/setup.bash
roslaunch jupiterobot2_vision_yolov5 face_mask_detection.launch camera_enabled:=true alert_enabled:=true
```

### View Detection Results:

```bash
# Terminal 2
source ~/Documents/coding_env/py/jupiter_robot/catkin_ws/devel/setup.bash
rostopic echo /yolo/object_info
```

### View Speech Alerts:

```bash
# Terminal 3
source ~/Documents/coding_env/py/jupiter_robot/catkin_ws/devel/setup.bash
rostopic echo /voice/tts
```

---

## File Checklist

✅ **Files Updated:**

- ✅ `scripts/face_mask_alert.py` - Translated to English
- ✅ `data/face_mask.yaml` - Class names configured
- ✅ `launch/face_mask_detection.launch` - Launch file ready

⚠️ **Files You Need to Edit:**

- ⚠️ `scripts/detector_cn.py` - Update weights path and class names (see Step 1)
- ⚠️ `scripts/object_detection_cn.py` - (Optional) Add ROS parameter reading

---

## Next Steps

1. **Edit detector_cn.py** with your model path (Step 1)
2. **Update class names** to English (Step 1)
3. **Build and test** (Step 3)
4. **Tune parameters** for your environment (Step 5)
5. **Integrate with GUI** (Step 4)

---

## Model Performance Comparison

Test both models and choose the best one:

| Model             | Epochs | Size    | Speed   | Accuracy |
| ----------------- | ------ | ------- | ------- | -------- |
| mask100/best.pt   | 100    | 13.8 MB | ~30 FPS | Good     |
| mask200/best.pt   | 200    | 13.8 MB | ~30 FPS | Better   |
| mask100/best.onnx | 100    | 27.2 MB | ~40 FPS | Good     |
| mask200/best.onnx | 200    | 27.2 MB | ~40 FPS | Better   |

**Recommendation:** Start with `mask200/best.pt` for best accuracy.

---

## Questions?

If you encounter issues, check:

1. ROS topics are publishing: `rostopic list`
2. Camera is working: `rostopic echo /camera/color/image_raw`
3. Model path is correct: `ls -la [your_model_path]`
4. Python dependencies: `pip list | grep torch`

Good luck with your face mask detection system! 🎭
