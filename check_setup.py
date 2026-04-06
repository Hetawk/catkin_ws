#!/usr/bin/env python3
"""
Pre-flight Check Script for Face Mask Detection
Verifies all components are in place before running the system
"""

import os
import sys
from pathlib import Path
import subprocess

# Colors for terminal output


class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text.center(60)}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.ENDC}\n")


def check_pass(msg):
    print(f"{Colors.GREEN}✓ {msg}{Colors.ENDC}")


def check_fail(msg):
    print(f"{Colors.RED}✗ {msg}{Colors.ENDC}")


def check_warn(msg):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.ENDC}")


def check_info(msg):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.ENDC}")


def main():
    print_header("Face Mask Detection Pre-flight Check")

    all_checks_passed = True
    warnings = []

    # Check 1: Environment
    print(f"{Colors.BOLD}1. Environment Check{Colors.ENDC}")

    if sys.platform == 'darwin':
        check_warn("Running on macOS - ROS requires Ubuntu/Linux")
        check_info("You'll need to run this in a VM or Docker container")
        warnings.append("macOS detected - needs Ubuntu for ROS")
    else:
        check_pass("Running on Linux")

    # Check 2: Directory structure
    print(f"\n{Colors.BOLD}2. Directory Structure{Colors.ENDC}")

    home = Path.home()
    catkin_ws = home / "catkin_ws" / "src" / "jupiterobot2" / \
        "jupiterobot2_vision" / "jupiterobot2_vision_yolov5"

    if catkin_ws.exists():
        check_pass(f"Found ROS package: {catkin_ws}")
    else:
        check_fail(f"ROS package not found at: {catkin_ws}")
        all_checks_passed = False

    # Check 3: Trained model
    print(f"\n{Colors.BOLD}3. Trained Model{Colors.ENDC}")

    model_path = catkin_ws / "models" / "face_mask_best.pt"
    if model_path.exists():
        size_mb = model_path.stat().st_size / (1024 * 1024)
        check_pass(f"Found trained model: {model_path} ({size_mb:.1f} MB)")
    else:
        check_fail(f"Model not found: {model_path}")
        check_info("Run setup_face_mask_detection.sh to copy your model")
        all_checks_passed = False

    # Check 4: YOLOv5 repository
    print(f"\n{Colors.BOLD}4. YOLOv5 Repository{Colors.ENDC}")

    yolo_dir = home / "Documents" / "coding_env" / "py" / "jupiter_robot" / "yolov5"
    if yolo_dir.exists():
        check_pass(f"Found YOLOv5: {yolo_dir}")
    else:
        yolo_dir_alt = Path.home().parent / "yolov5"
        if yolo_dir_alt.exists():
            check_pass(f"Found YOLOv5: {yolo_dir_alt}")
        else:
            check_fail("YOLOv5 directory not found")
            all_checks_passed = False

    # Check 5: Required scripts
    print(f"\n{Colors.BOLD}5. Required Scripts{Colors.ENDC}")

    scripts = [
        "detector_cn.py",
        "object_detection_cn.py",
        "face_mask_alert.py"
    ]

    scripts_dir = catkin_ws / "scripts"
    for script in scripts:
        script_path = scripts_dir / script
        if script_path.exists():
            if os.access(script_path, os.X_OK):
                check_pass(f"{script} - exists and executable")
            else:
                check_warn(f"{script} - exists but not executable")
                check_info(f"Run: chmod +x {script_path}")
                warnings.append(f"{script} not executable")
        else:
            if script == "face_mask_alert.py":
                check_warn(f"{script} - not found (optional)")
            else:
                check_fail(f"{script} - not found (required)")
                all_checks_passed = False

    # Check 6: Launch files
    print(f"\n{Colors.BOLD}6. Launch Files{Colors.ENDC}")

    launch_dir = catkin_ws / "launch"
    face_mask_launch = launch_dir / "face_mask_detection.launch"

    if face_mask_launch.exists():
        check_pass("face_mask_detection.launch - found")
    else:
        check_warn("face_mask_detection.launch - not found (optional)")

    # Check 7: Data configuration
    print(f"\n{Colors.BOLD}7. Data Configuration{Colors.ENDC}")

    data_dir = catkin_ws / "data"
    face_mask_yaml = data_dir / "face_mask.yaml"

    if face_mask_yaml.exists():
        check_pass("face_mask.yaml - found")
    else:
        check_warn("face_mask.yaml - not found (optional)")

    # Check 8: Detector configuration
    print(f"\n{Colors.BOLD}8. Detector Configuration{Colors.ENDC}")

    detector_file = scripts_dir / "detector_cn.py"
    if detector_file.exists():
        with open(detector_file, 'r') as f:
            content = f.read()

        if 'face_mask_best.pt' in content:
            check_pass("Detector configured for face mask model")
        else:
            check_warn("Detector still using default yolov5s.pt")
            check_info(
                "Update line 52 in detector_cn.py to use face_mask_best.pt")
            warnings.append("Detector not configured for face mask model")

        # Check class names
        if "['with_mask'" in content or "['戴口罩'" in content or "mask" in content.lower():
            check_pass("Custom class names detected")
        elif "'人', '自行车'" in content:
            check_warn("Still using COCO class names")
            check_info("Update self.names list in detector_cn.py")
            warnings.append("Class names not updated")

    # Check 9: ROS environment (if on Linux)
    if sys.platform != 'darwin':
        print(f"\n{Colors.BOLD}9. ROS Environment{Colors.ENDC}")

        ros_distro = os.environ.get('ROS_DISTRO')
        if ros_distro:
            check_pass(f"ROS distro: {ros_distro}")
        else:
            check_warn("ROS environment not sourced")
            check_info("Run: source /opt/ros/noetic/setup.bash")
            warnings.append("ROS environment not sourced")

        # Check catkin workspace
        if os.path.exists(home / "catkin_ws" / "devel" / "setup.bash"):
            check_pass("Catkin workspace built")
        else:
            check_warn("Catkin workspace not built")
            check_info("Run: cd ~/catkin_ws && catkin_make")
            warnings.append("Catkin workspace not built")

    # Check 10: Python dependencies
    print(f"\n{Colors.BOLD}10. Python Dependencies{Colors.ENDC}")

    required_packages = ['torch', 'cv2', 'PIL', 'numpy']
    for package in required_packages:
        try:
            if package == 'cv2':
                import cv2
            elif package == 'PIL':
                import PIL
            else:
                __import__(package)
            check_pass(f"{package} - installed")
        except ImportError:
            check_fail(f"{package} - not installed")
            all_checks_passed = False

    # Summary
    print_header("Summary")

    if all_checks_passed and not warnings:
        check_pass("All checks passed! ✓")
        print(
            f"\n{Colors.GREEN}Your system is ready for face mask detection!{Colors.ENDC}\n")
        print("Next steps:")
        print("1. roslaunch jupiterobot2_vision_yolov5 face_mask_detection.launch")
        print("2. rostopic echo /yolo/object_info")
    else:
        if not all_checks_passed:
            check_fail("Some critical checks failed")
            print(
                f"\n{Colors.RED}Please fix the issues above before proceeding{Colors.ENDC}\n")

        if warnings:
            print(f"\n{Colors.YELLOW}Warnings ({len(warnings)}):{Colors.ENDC}")
            for i, warning in enumerate(warnings, 1):
                print(f"  {i}. {warning}")
            print()

        print("Review the checks above and:")
        print("1. Copy your trained model to the models/ directory")
        print("2. Update detector_cn.py with model path and class names")
        print("3. Build your catkin workspace if needed")
        print("4. Make scripts executable with chmod +x")

    print(f"\n{Colors.BLUE}For detailed instructions, see:{Colors.ENDC}")
    print("  - FACE_MASK_INTEGRATION_GUIDE.md")
    print("  - CODE_CHANGES_REFERENCE.py")
    print("  - SYSTEM_ARCHITECTURE.md")
    print()

    return 0 if all_checks_passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Check interrupted by user{Colors.ENDC}")
        sys.exit(1)
