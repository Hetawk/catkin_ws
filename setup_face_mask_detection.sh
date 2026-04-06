#!/bin/bash
# Face Mask Detection Setup Script
# Run this script to set up face mask detection in your catkin workspace

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}===================================${NC}"
echo -e "${GREEN}Face Mask Detection Setup${NC}"
echo -e "${GREEN}===================================${NC}"
echo ""

# Step 1: Find the trained model
echo -e "${YELLOW}Step 1: Locating trained model...${NC}"
YOLO_DIR="$HOME/Documents/coding_env/py/jupiter_robot/yolov5"
MODEL_PATHS=$(find "$YOLO_DIR/runs" -name "best.pt" 2>/dev/null || echo "")

if [ -z "$MODEL_PATHS" ]; then
    echo -e "${RED}❌ No trained model (best.pt) found in $YOLO_DIR/runs${NC}"
    echo -e "${YELLOW}Please train your model first or specify the path manually.${NC}"
    echo ""
    read -p "Enter the full path to your best.pt file (or press Enter to skip): " MANUAL_PATH
    if [ -n "$MANUAL_PATH" ] && [ -f "$MANUAL_PATH" ]; then
        BEST_PT="$MANUAL_PATH"
    else
        echo -e "${RED}Setup cannot continue without a trained model.${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✓ Found trained model(s):${NC}"
    echo "$MODEL_PATHS" | nl
    echo ""
    
    # If multiple models found, let user choose
    MODEL_COUNT=$(echo "$MODEL_PATHS" | wc -l)
    if [ $MODEL_COUNT -gt 1 ]; then
        read -p "Enter the number of the model you want to use (1-$MODEL_COUNT): " MODEL_NUM
        BEST_PT=$(echo "$MODEL_PATHS" | sed -n "${MODEL_NUM}p")
    else
        BEST_PT="$MODEL_PATHS"
    fi
fi

echo -e "${GREEN}Using model: $BEST_PT${NC}"
echo ""

# Step 2: Create models directory
echo -e "${YELLOW}Step 2: Creating models directory...${NC}"
MODELS_DIR="$HOME/Documents/coding_env/py/jupiter_robot/catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/models"
mkdir -p "$MODELS_DIR"
echo -e "${GREEN}✓ Models directory created${NC}"
echo ""

# Step 3: Copy the model
echo -e "${YELLOW}Step 3: Copying trained model...${NC}"
TARGET_MODEL="$MODELS_DIR/face_mask_best.pt"
cp "$BEST_PT" "$TARGET_MODEL"
echo -e "${GREEN}✓ Model copied to: $TARGET_MODEL${NC}"
echo ""

# Step 4: Make Python scripts executable
echo -e "${YELLOW}Step 4: Making scripts executable...${NC}"
SCRIPTS_DIR="$HOME/Documents/coding_env/py/jupiter_robot/catkin_ws/src/jupiterobot2/jupiterobot2_vision/jupiterobot2_vision_yolov5/scripts"
chmod +x "$SCRIPTS_DIR/face_mask_alert.py" 2>/dev/null || echo "face_mask_alert.py already exists or will be created"
chmod +x "$SCRIPTS_DIR/object_detection_cn.py"
echo -e "${GREEN}✓ Scripts are now executable${NC}"
echo ""

# Step 5: Check if detector_cn.py needs updating
echo -e "${YELLOW}Step 5: Checking detector configuration...${NC}"
DETECTOR_FILE="$SCRIPTS_DIR/detector_cn.py"

if grep -q "face_mask_best.pt" "$DETECTOR_FILE"; then
    echo -e "${GREEN}✓ Detector already configured for face mask detection${NC}"
else
    echo -e "${YELLOW}⚠ You need to manually update the detector configuration${NC}"
    echo ""
    echo "Edit this file: $DETECTOR_FILE"
    echo ""
    echo "Change line ~52 from:"
    echo "    weights=ROOT / 'yolov5s.pt'"
    echo "To:"
    echo "    weights=Path(__file__).resolve().parents[1] / 'models/face_mask_best.pt'"
    echo ""
    echo "And update the class names (line ~79) to match your training:"
    echo "    self.names = ['with_mask', 'without_mask', 'mask_weared_incorrect']"
    echo ""
    read -p "Press Enter after you've made these changes (or press Ctrl+C to do it later)..."
fi
echo ""

# Step 6: Summary and next steps
echo -e "${GREEN}===================================${NC}"
echo -e "${GREEN}Setup Complete!${NC}"
echo -e "${GREEN}===================================${NC}"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo ""
echo "1. Update detector_cn.py with your class names (if not done already)"
echo ""
echo "2. Test the detection standalone:"
echo "   roslaunch jupiterobot2_vision_yolov5 face_mask_detection.launch"
echo ""
echo "3. (Optional) Enable speech alerts:"
echo "   roslaunch jupiterobot2_vision_yolov5 face_mask_detection.launch alert_enabled:=true"
echo ""
echo "4. Monitor detections:"
echo "   rostopic echo /yolo/object_info"
echo ""
echo -e "${YELLOW}Important Note:${NC}"
echo "This ROS system requires Ubuntu with ROS Noetic."
echo "If you're on macOS, you'll need to run this in a VM or Docker container."
echo ""
echo -e "${GREEN}For detailed instructions, see: FACE_MASK_INTEGRATION_GUIDE.md${NC}"
echo ""
