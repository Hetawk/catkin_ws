# Code Changes Required for Face Mask Detection

## ⚠️ IMPORTANT: You must make these changes manually

---

## Change 1: Update Model Path in detector_cn.py

**File:** `scripts/detector_cn.py`

**Line ~70 (in the `__init__` method):**

### BEFORE:

```python
def __init__(
    self,
    weights=ROOT / 'yolov5s.pt',  # model.pt path(s)
    data=ROOT / 'data/coco128.yaml',  # dataset.yaml path
```

### AFTER:

```python
def __init__(
    self,
    weights=ROOT / 'runs/train/mask200/weights/best.pt',  # YOUR face mask model
    data=ROOT / 'data/coco128.yaml',  # dataset.yaml path (not used for inference)
```

**Alternative (if you want to use ONNX for faster inference):**

```python
    weights=ROOT / 'runs/train/mask200/weights/best.onnx',  # ONNX model for faster inference
```

---

## Change 2: Update Class Names in detector_cn.py

**File:** `scripts/detector_cn.py`

**Line ~89-94 (replace the entire self.names assignment):**

### BEFORE (Chinese class names for COCO dataset):

```python
        # self.names = self.model.names
        self.names = ['人', '自行车', '汽车', '摩托车', '飞机', '公交车', '火车', '卡车', '轮船', '交通灯',
            '消防栓', '停车标志', '停车位', '长椅', '鸟', '猫', '狗', '马', '羊', '牛',
            '大象', '熊', '斑马', '长颈鹿', '背包', '雨伞', '手提包', '领带', '行李箱', '飞盘',
            '滑雪板', '单板滑雪板', '运动球', '风筝', '棒球球棒', '棒球手套', '滑板', '冲浪板',
            '网球拍', '瓶子', '酒杯', '杯子', '叉子', '刀', '勺子', '碗', '香蕉', '苹果',
            '三明治', '橙子', '西兰花', '胡萝卜', '热狗', '披萨', '甜甜圈', '蛋糕', '椅子', '沙发',
            '盆栽植物', '床', '餐桌', '马桶', '电视', '笔记本电脑', '鼠标', '遥控器', '键盘', '手机',
            '微波炉', '烤箱', '烤面包机', '水槽', '冰箱', '书', '钟表', '花瓶', '剪刀', '泰迪熊',
            '吹风机', '牙刷']
```

### AFTER (Face mask class names in English):

```python
        # Face mask detection classes (3 classes)
        self.names = ['with_mask', 'without_mask', 'mask_weared_incorrect']
```

**OR if you prefer more readable names:**

```python
        # Face mask detection classes (3 classes)
        self.names = ['Wearing Mask', 'No Mask', 'Incorrect Mask']
```

---

## Change 3: (Optional) Improve Detection Parameters

**File:** `scripts/detector_cn.py`

**Line ~72-74 (in the `__init__` method):**

### BEFORE:

```python
    conf_thres=0.25,  # confidence threshold
    iou_thres=0.45,  # NMS IOU threshold
    max_det=1000,  # maximum detections per image
```

### AFTER (recommended for face mask detection):

```python
    conf_thres=0.5,   # confidence threshold (increased for fewer false positives)
    iou_thres=0.45,   # NMS IOU threshold
    max_det=10,       # maximum detections per image (reduced for face detection)
```

---

## Change 4: (Optional) Remove Chinese Font Dependency

**File:** `scripts/detector_cn.py`

**Line ~206-210 (in the `cv2_box_label` method):**

### BEFORE (requires Chinese font):

```python
            # 使用系统字体（Ubuntu 系统中已有的中文字体）
            font_path = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"  # 支持中文
            font_size = lw * 16  # 调整字体大小
            font = ImageFont.truetype(font_path, font_size)
```

### AFTER (use default font, works everywhere):

```python
            # Use default font (works on all systems)
            try:
                # Try to load system font
                font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
                font = ImageFont.truetype(font_path, int(lw * 16))
            except:
                # Fall back to default font if system font not found
                font = ImageFont.load_default()
```

**OR simplify even more (just use OpenCV text instead of PIL):**

Replace the entire `cv2_box_label` method with this simpler version:

```python
    def cv2_box_label(self, image, box, label='', color=(128, 128, 128), txt_color=(255, 255, 255)):
        """
        Draw bounding box and label on the image using OpenCV.
        """
        lw = max(round(sum(image.shape) / 2 * 0.003), 2)  # line width

        p1 = (int(box[0]), int(box[1]))
        p2 = (int(box[2]), int(box[3]))

        # Draw rectangle
        cv2.rectangle(image, p1, p2, color, thickness=lw, lineType=cv2.LINE_AA)

        if label:
            # Calculate text size
            tf = max(lw - 1, 1)  # font thickness
            w, h = cv2.getTextSize(label, 0, fontScale=lw / 3, thickness=tf)[0]

            # Draw text background
            outside = p1[1] - h >= 3
            p2 = p1[0] + w, p1[1] - h - 3 if outside else p1[1] + h + 3
            cv2.rectangle(image, p1, p2, color, -1, cv2.LINE_AA)

            # Draw text
            cv2.putText(image, label,
                       (p1[0], p1[1] - 2 if outside else p1[1] + h + 2),
                       0, lw / 3, txt_color, thickness=tf, lineType=cv2.LINE_AA)
```

---

## Summary of Required Changes

| File             | Line     | Change                                     | Priority       |
| ---------------- | -------- | ------------------------------------------ | -------------- |
| `detector_cn.py` | ~70      | Update weights path to your trained model  | ✅ REQUIRED    |
| `detector_cn.py` | ~89      | Replace class names with face mask classes | ✅ REQUIRED    |
| `detector_cn.py` | ~72-74   | Adjust detection parameters                | ⚠️ RECOMMENDED |
| `detector_cn.py` | ~206-210 | Simplify font handling                     | ℹ️ OPTIONAL    |

---

## Quick Test After Changes

```bash
# 1. Build workspace
cd ~/Documents/coding_env/py/jupiter_robot/catkin_ws
source devel/setup.bash
catkin_make

# 2. Test detection (make sure camera is connected)
roslaunch jupiterobot2_vision_yolov5 face_mask_detection.launch

# 3. Check if detections are working
rostopic echo /yolo/object_info
```

---

## Expected Output After Changes

When you run the detection, you should see in the terminal:

```
[ INFO] [1730000000.000000000]: 0: (123, 456) (789, 012) with_mask, 0.876
[ INFO] [1730000000.100000000]: 1: (234, 567) (890, 123) without_mask, 0.654
[ WARN] [1730000000.200000000]: Detected 1 person(s) without mask.
```

And on the camera window, you should see bounding boxes with English labels:

- "with_mask 0.88"
- "without_mask 0.65"
- "mask_weared_incorrect 0.72"

---

## Need Help?

If you get stuck, check:

1. Model file exists: `ls -la ~/Documents/coding_env/py/jupiter_robot/yolov5/runs/train/mask200/weights/best.pt`
2. Python can import torch: `python3 -c "import torch; print(torch.__version__)"`
3. ROS can find the package: `rospack find jupiterobot2_vision_yolov5`

Good luck! 🚀
