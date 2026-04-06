#!/bin/bash
# Face Mask Detection - Quick Setup Script
# This script helps you verify and set up face mask detection

set -e

echo "=================================="
echo "Face Mask Detection Setup Helper"
echo "=================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check 1: Workspace
echo "1. Checking workspace..."
if [ -d ~/Documents/coding_env/py/jupiter_robot/catkin_ws ]; then
    echo -e "${GREEN}✓${NC} Catkin workspace found"
else
    echo -e "${RED}✗${NC} Catkin workspace not found!"
    exit 1
fi

# Check 2: YOLOv5 trained models
echo ""
echo "2. Checking trained models..."
if [ -f ~/Documents/coding_env/py/jupiter_robot/yolov5/runs/train/mask200/weights/best.pt ]; then
    echo -e "${GREEN}✓${NC} mask200/best.pt found (RECOMMENDED)"
    MODEL_200=1
else
    echo -e "${YELLOW}!${NC} mask200/best.pt not found"
    MODEL_200=0
fi

if [ -f ~/Documents/coding_env/py/jupiter_robot/yolov5/runs/train/mask100/weights/best.pt ]; then
    echo -e "${GREEN}✓${NC} mask100/best.pt found"
    MODEL_100=1
else
    echo -e "${YELLOW}!${NC} mask100/best.pt not found"
    MODEL_100=0
fi

if [ -f ~/Documents/coding_env/py/jupiter_robot/yolov5/runs/train/mask200/weights/best.onnx ]; then
    echo -e "${GREEN}✓${NC} mask200/best.onnx found (FASTER)"
else
    echo -e "${YELLOW}!${NC} mask200/best.onnx not found"
fi

if [ $MODEL_200 -eq 0 ] && [ $MODEL_100 -eq 0 ]; then
    echo -e "${RED}✗${NC} No trained models found!"
    echo "Please copy your trained models to:"
    echo "  ~/Documents/coding_env/py/jupiter_robot/yolov5/runs/train/mask200/weights/"
    exit 1
fi

# Check 3: ROS package
echo ""
echo "3. Checking ROS package..."
cd ~/Documents/coding_env/py/jupiter_robot/catkin_ws
source devel/setup.bash 2>/dev/null || true

if rospack find jupiterobot2_vision_yolov5 &>/dev/null; then
    echo -e "${GREEN}✓${NC} jupiterobot2_vision_yolov5 package found"
else
    echo -e "${RED}✗${NC} jupiterobot2_vision_yolov5 package not found!"
    echo "Run: catkin_make"
    exit 1
fi

# Check 4: Required files
echo ""
echo "4. Checking configuration files..."

if [ -f ~/Documents/coding_env/py/jupiter_robot/catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/data/face_mask.yaml ]; then
    echo -e "${GREEN}✓${NC} face_mask.yaml found"
else
    echo -e "${RED}✗${NC} face_mask.yaml not found!"
fi

if [ -f ~/Documents/coding_env/py/jupiter_robot/catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/scripts/face_mask_alert.py ]; then
    echo -e "${GREEN}✓${NC} face_mask_alert.py found"
else
    echo -e "${RED}✗${NC} face_mask_alert.py not found!"
fi

if [ -f ~/Documents/coding_env/py/jupiter_robot/catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/launch/face_mask_detection.launch ]; then
    echo -e "${GREEN}✓${NC} face_mask_detection.launch found"
else
    echo -e "${RED}✗${NC} face_mask_detection.launch not found!"
fi

# Check 5: Python dependencies
echo ""
echo "5. Checking Python dependencies..."

if python3 -c "import torch" 2>/dev/null; then
    TORCH_VERSION=$(python3 -c "import torch; print(torch.__version__)")
    echo -e "${GREEN}✓${NC} PyTorch ${TORCH_VERSION} installed"
else
    echo -e "${RED}✗${NC} PyTorch not installed!"
    echo "Install: pip3 install torch torchvision"
fi

if python3 -c "import cv2" 2>/dev/null; then
    echo -e "${GREEN}✓${NC} OpenCV installed"
else
    echo -e "${RED}✗${NC} OpenCV not installed!"
    echo "Install: pip3 install opencv-python"
fi

if python3 -c "import rospy" 2>/dev/null; then
    echo -e "${GREEN}✓${NC} rospy installed"
else
    echo -e "${YELLOW}!${NC} rospy not found (source ROS environment)"
fi

# Check 6: detector_cn.py configuration
echo ""
echo "6. Checking detector_cn.py configuration..."

DETECTOR_FILE=~/Documents/coding_env/py/jupiter_robot/catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/scripts/detector_cn.py

if grep -q "yolov5s.pt" "$DETECTOR_FILE"; then
    echo -e "${YELLOW}!${NC} detector_cn.py still uses default yolov5s.pt"
    echo "   → You need to change the weights path to your trained model"
    echo "   → See: CODE_CHANGES_REQUIRED.md"
    NEEDS_EDIT=1
else
    echo -e "${GREEN}✓${NC} detector_cn.py appears to be configured"
    NEEDS_EDIT=0
fi

if grep -q "人.*自行车.*汽车" "$DETECTOR_FILE"; then
    echo -e "${YELLOW}!${NC} detector_cn.py still uses Chinese COCO class names"
    echo "   → You need to change class names to face mask classes"
    echo "   → See: CODE_CHANGES_REQUIRED.md"
    NEEDS_EDIT=1
elif grep -q "with_mask.*without_mask.*mask_weared_incorrect" "$DETECTOR_FILE"; then
    echo -e "${GREEN}✓${NC} detector_cn.py class names configured for face masks"
else
    echo -e "${YELLOW}!${NC} detector_cn.py class names look unusual"
fi

# Summary
echo ""
echo "=================================="
echo "Summary"
echo "=================================="

if [ $NEEDS_EDIT -eq 1 ]; then
    echo -e "${YELLOW}⚠ ACTION REQUIRED:${NC}"
    echo ""
    echo "You must edit detector_cn.py before running:"
    echo ""
    echo "1. Open the file:"
    echo "   nano ~/Documents/coding_env/py/jupiter_robot/catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/scripts/detector_cn.py"
    echo ""
    echo "2. Change line ~70 from:"
    echo "   weights=ROOT / 'yolov5s.pt'"
    echo "   to:"
    echo "   weights=ROOT / 'runs/train/mask200/weights/best.pt'"
    echo ""
    echo "3. Change line ~89 from:"
    echo "   self.names = ['人', '自行车', ...]"
    echo "   to:"
    echo "   self.names = ['with_mask', 'without_mask', 'mask_weared_incorrect']"
    echo ""
    echo "See CODE_CHANGES_REQUIRED.md for detailed instructions."
else
    echo -e "${GREEN}✓ Setup looks good!${NC}"
    echo ""
    echo "To run face mask detection:"
    echo ""
    echo "Terminal 1 - ROS Core:"
    echo "  roscore"
    echo ""
    echo "Terminal 2 - Camera:"
    echo "  source ~/Documents/coding_env/py/jupiter_robot/catkin_ws/devel/setup.bash"
    echo "  roslaunch ros_astra_camera astra.launch"
    echo ""
    echo "Terminal 3 - Detection:"
    echo "  source ~/Documents/coding_env/py/jupiter_robot/catkin_ws/devel/setup.bash"
    echo "  roslaunch jupiterobot2_vision_yolov5 face_mask_detection.launch"
    echo ""
    echo "Terminal 4 - (Optional) Speech Alerts:"
    echo "  source ~/Documents/coding_env/py/jupiter_robot/catkin_ws/devel/setup.bash"
    echo "  rosrun jupiterobot2_vision_yolov5 face_mask_alert.py"
fi

echo ""
echo "=================================="
