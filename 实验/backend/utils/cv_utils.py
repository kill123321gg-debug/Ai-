"""
CV工具模块 - 包含姿态识别和人脸识别的核心算法
使用OpenCV替代face_recognition库以简化安装
"""
import cv2
import numpy as np
import os
from datetime import datetime
from collections import deque

try:
    from ultralytics import YOLO
    HAS_ULTRALYTICS = True
except ImportError:
    HAS_ULTRALYTICS = False
    print("Warning: ultralytics not installed, pose detection disabled")

try:
    import mediapipe as mp
    HAS_MEDIAIPE = True
except ImportError:
    HAS_MEDIAIPE = False
    print("Warning: mediapipe not installed, using fallback face detection")


class PoseAnalyzer:
    """
    姿态分析器 - 使用YOLOv8-Pose进行动作计数
    支持引体向上、俯卧撑、仰卧起坐的计数
    支持CUDA加速
    支持目标检测（单杠等物体）
    """

    def __init__(self, model_path='yolov8n-pose.pt', detect_model_path='yolov8n.pt'):
        """初始化姿态分析器"""
        if HAS_ULTRALYTICS:
            self.model = YOLO(model_path)
            self.detect_model = YOLO(detect_model_path)
            
            try:
                import torch
                print(f"PyTorch版本: {torch.__version__}")
                print(f"CUDA可用: {torch.cuda.is_available()}")
                if torch.cuda.is_available():
                    print(f"CUDA版本: {torch.version.cuda}")
                    print(f"GPU设备: {torch.cuda.get_device_name(0)}")
                    self.model.to('cuda')
                    self.detect_model.to('cuda')
                    print("YOLO模型已加载到GPU (CUDA)")
                else:
                    print("CUDA不可用，将使用CPU进行推理")
            except Exception as e:
                print(f"CUDA加载失败: {e}")
        else:
            self.model = None
            self.detect_model = None
        
        self.exercise_type = None
        self.counter = 0
        self.confidence_threshold = 0.3
        self.bar_height = None
        
        self.POSE_JOINTS = {
            'nose': 0, 'left_eye': 1, 'right_eye': 2,
            'left_ear': 3, 'right_ear': 4,
            'left_shoulder': 5, 'right_shoulder': 6,
            'left_elbow': 7, 'right_elbow': 8,
            'left_wrist': 9, 'right_wrist': 10,
            'left_hip': 11, 'right_hip': 12,
            'left_knee': 13, 'right_knee': 14,
            'left_ankle': 15, 'right_ankle': 16
        }
        
        # 动作状态检测
        self.stage = 'up'
        self.history_angle = deque(maxlen=5)
        self.prev_counter = 0
        self.stage_counter = 0
        
        # 骨骼连接定义（COCO格式）
        self.SKELETON = [
            (5, 6),  # 左右肩膀
            (5, 7), (7, 9),  # 左臂
            (6, 8), (8, 10),  # 右臂
            (5, 11), (6, 12),  # 躯干
            (11, 12),  # 髋部
            (11, 13), (13, 15),  # 左腿
            (12, 14), (14, 16),  # 右腿
        ]
        
        # 引体向上状态跟踪（参考备份代码）
        self.pull_up_state = {'count': 0, 'is_up': False, 'angles': deque(maxlen=10)}
        # 俯卧撑状态跟踪
        self.push_up_state = {'count': 0, 'is_up': False, 'angles': deque(maxlen=10)}
        # 仰卧起坐状态跟踪
        self.sit_up_state = {'count': 0, 'is_up': False, 'angles': deque(maxlen=10)}
        
    def set_exercise_type(self, exercise_type):
        """设置运动类型"""
        self.exercise_type = exercise_type
        self.reset()
    
    def reset(self):
        """重置计数器"""
        self.counter = 0
        self.stage = 'up'
        self.history_angle.clear()
        self.prev_counter = 0
        self.stage_counter = 0
        # 重置各动作状态（参考备份代码）
        self.pull_up_state = {'count': 0, 'is_up': False, 'angles': deque(maxlen=10), 'head_passed': False}
        self.push_up_state = {'count': 0, 'is_up': False, 'angles': deque(maxlen=10)}
        self.sit_up_state = {'count': 0, 'is_up': False, 'angles': deque(maxlen=10)}
    
    def calculate_angle(self, a, b, c):
        """计算三个关键点形成的角度"""
        a = np.array(a)
        b = np.array(b)
        c = np.array(c)
        
        ba = a - b
        bc = c - b
        
        cos_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6)
        cos_angle = np.clip(cos_angle, -1, 1)
        angle = np.arccos(cos_angle)
        return np.degrees(angle)
    
    def get_keypoint(self, keypoints, joint_name):
        """获取指定关节的关键点"""
        if not keypoints or len(keypoints) < 17:
            return None
        
        idx = self.POSE_JOINTS.get(joint_name)
        if idx is None:
            return None
        
        kp = keypoints[0]
        if idx >= len(kp):
            return None
            
        kpt = kp[idx]
        if kpt and kpt['confidence'] >= self.confidence_threshold:
            return kpt
        return None
    
    def detect_pose(self, frame):
        """检测帧中的姿态关键点（参考备份代码改进）
        返回关键点数据和标注后的帧
        """
        if not HAS_ULTRALYTICS or self.model is None:
            return [], frame.copy()
        
        try:
            results = self.model(frame, verbose=False, conf=0.5)
        except Exception as e:
            print(f"YOLO推理错误: {e}")
            return [], frame.copy()
        
        keypoints_data = []
        annotated_frame = frame.copy()
        
        for result in results:
            if result.keypoints is not None:
                keypoints = result.keypoints.data.cpu().numpy()
                for person_idx, person_kpts in enumerate(keypoints):
                    person_kpts_list = []
                    for kpt in person_kpts:
                        if len(kpt) >= 3:
                            person_kpts_list.append({
                                'x': float(kpt[0]),
                                'y': float(kpt[1]),
                                'confidence': float(kpt[2])
                            })
                        else:
                            person_kpts_list.append(None)
                    keypoints_data.append(person_kpts_list)
                    
                    # 绘制骨骼连接（参考备份代码）
                    if person_kpts_list:
                        for (i, j) in self.SKELETON:
                            if i < len(person_kpts_list) and j < len(person_kpts_list):
                                pt1 = person_kpts_list[i]
                                pt2 = person_kpts_list[j]
                                if pt1 and pt2 and pt1['confidence'] > 0.5 and pt2['confidence'] > 0.5:
                                    cv2.line(annotated_frame, 
                                            (int(pt1['x']), int(pt1['y'])),
                                            (int(pt2['x']), int(pt2['y'])),
                                            (0, 255, 0), 2)  # 绿色骨骼线
                                    
                        # 绘制关键点
                        for idx, kpt in enumerate(person_kpts_list):
                            if kpt and kpt['confidence'] > 0.5:
                                cv2.circle(annotated_frame, 
                                          (int(kpt['x']), int(kpt['y'])), 
                                          5, (0, 0, 255), -1)  # 红色关键点
                
                # 尝试使用YOLO内置绘制
                try:
                    annotated_frame = result.plot()
                except Exception as e:
                    pass  # 使用上面手动绘制的骨骼
        
        return keypoints_data, annotated_frame
    
    def detect_objects(self, frame):
        """检测物体（如单杠、双杠等）"""
        if not HAS_ULTRALYTICS or self.detect_model is None:
            return None
        
        try:
            results = self.detect_model(frame, stream=True)
            
            for result in results:
                if result.boxes is not None:
                    boxes = result.boxes.cpu().numpy()
                    
                    for box in boxes:
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])
                        
                        if conf < 0.5:
                            continue
                        
                        class_name = self.detect_model.names.get(cls, '')
                        
                        yolo_coco_classes = {
                            'bench': 'bench',
                            'sports car': 'car',
                            'tv': 'tv',
                            'laptop': 'laptop',
                            'mouse': 'mouse',
                            'keyboard': 'keyboard',
                            'cell phone': 'phone',
                            'book': 'book',
                            'clock': 'clock',
                            'vase': 'vase',
                            'scissors': 'scissors',
                            'teddy bear': 'teddy bear',
                            'hair drier': 'hair drier',
                            'toothbrush': 'toothbrush',
                            'tie': 'tie',
                            'suitcase': 'suitcase',
                            'frisbee': 'frisbee',
                            'skis': 'skis',
                            'snowboard': 'snowboard',
                            'sports ball': 'sports ball',
                            'kite': 'kite',
                            'baseball bat': 'baseball bat',
                            'baseball glove': 'baseball glove',
                            'skateboard': 'skateboard',
                            'surfboard': 'surfboard',
                            'tennis racket': 'tennis racket',
                            'bottle': 'bottle',
                            'wine glass': 'wine glass',
                            'cup': 'cup',
                            'fork': 'fork',
                            'knife': 'spoon',
                            'spoon': 'spoon',
                            'bowl': 'bowl',
                            'banana': 'banana',
                            'apple': 'apple',
                            'sandwich': 'sandwich',
                            'orange': 'orange',
                            'broccoli': 'broccoli',
                            'carrot': 'carrot',
                            'hot dog': 'hot dog',
                            'pizza': 'pizza',
                            'donut': 'donut',
                            'cake': 'cake',
                            'chair': 'chair',
                            'couch': 'couch',
                            'potted plant': 'potted plant',
                            'bed': 'bed',
                            'dining table': 'table',
                            'toilet': 'toilet',
                            'tvmonitor': 'tv',
                            'person': 'person'
                        }
                        
                        if class_name == 'person':
                            continue
                        
                        x1, y1, x2, y2 = box.xyxy[0]
                        
                        bar_y = (y1 + y2) / 2
                        
                        print(f"检测到物体: {class_name}, 置信度: {conf:.2f}, 位置: y={bar_y:.0f}")
                        
                        return {
                            'class': class_name,
                            'y': bar_y,
                            'confidence': conf,
                            'box': [int(x1), int(y1), int(x2), int(y2)]
                        }
            
            return None
            
        except Exception as e:
            print(f"目标检测错误: {e}")
            return None
    
    def count_pull_up(self, keypoints, frame_height=None, bar_detection=None):
        """引体向上计数算法 - 参考备份代码改进
        规则：肘关节角度<90度时标记为上升状态，角度>160度且之前为上升状态时计数
        同时考虑头部位置过单杠的判定（更宽松的判定）
        """
        if not keypoints or len(keypoints) < 17:
            return self.pull_up_state['count']
        
        # 获取关键节点（优先使用右臂，缺失则用左臂）
        right_shoulder = self.get_keypoint(keypoints, 'right_shoulder')
        right_elbow = self.get_keypoint(keypoints, 'right_elbow')
        right_wrist = self.get_keypoint(keypoints, 'right_wrist')
        nose = self.get_keypoint(keypoints, 'nose')
        
        # 右臂关键点缺失时尝试左臂
        if not all([right_shoulder, right_elbow, right_wrist]):
            right_shoulder = self.get_keypoint(keypoints, 'left_shoulder')
            right_elbow = self.get_keypoint(keypoints, 'left_elbow')
            right_wrist = self.get_keypoint(keypoints, 'left_wrist')
        
        # 方法1：基于肘关节角度的判定
        angle_triggered = False
        if all([right_shoulder, right_elbow, right_wrist]):
            angle = self.calculate_angle(
                (right_shoulder['x'], right_shoulder['y']),
                (right_elbow['x'], right_elbow['y']),
                (right_wrist['x'], right_wrist['y'])
            )
            self.pull_up_state['angles'].append(angle)
            
            # 动作计数逻辑（向上时角度<90，向下复位时计数）
            if angle < 90 and not self.pull_up_state['is_up']:
                self.pull_up_state['is_up'] = True  # 标记为上升状态
                angle_triggered = True
            elif angle > 160 and self.pull_up_state['is_up']:
                self.pull_up_state['count'] += 1  # 完成一次动作
                self.pull_up_state['is_up'] = False
                print(f"引体向上计数(角度): {self.pull_up_state['count']}")
        
        # 方法2：基于头部过单杠的判定（更宽松的判定）
        # 如果检测到单杠位置，检查头部是否过了单杠
        if bar_detection and nose and not angle_triggered:
            bar_y = bar_detection.get('y', 0)
            # 头部Y坐标小于单杠Y坐标（在图像中上方为Y值小）表示头部过了单杠
            if nose['y'] < bar_y and not self.pull_up_state.get('head_passed', False):
                self.pull_up_state['head_passed'] = True
            elif nose['y'] > bar_y and self.pull_up_state.get('head_passed', False):
                self.pull_up_state['count'] += 1
                self.pull_up_state['head_passed'] = False
                print(f"引体向上计数(头部): {self.pull_up_state['count']}")
        
        # 同步到counter保持兼容性
        self.counter = self.pull_up_state['count']
        return self.pull_up_state['count']
    
    def count_push_up(self, keypoints):
        """俯卧撑计数算法 - 参考备份代码改进
        规则：撑起时角度>160度标记为撑起状态，下降到低点角度<90度时计数
        """
        if not keypoints or len(keypoints) < 17:
            return self.push_up_state['count']
        
        # 获取关键节点（优先右臂）
        right_shoulder = self.get_keypoint(keypoints, 'right_shoulder')
        right_elbow = self.get_keypoint(keypoints, 'right_elbow')
        right_wrist = self.get_keypoint(keypoints, 'right_wrist')
        
        # 右臂缺失时尝试左臂
        if not all([right_shoulder, right_elbow, right_wrist]):
            right_shoulder = self.get_keypoint(keypoints, 'left_shoulder')
            right_elbow = self.get_keypoint(keypoints, 'left_elbow')
            right_wrist = self.get_keypoint(keypoints, 'left_wrist')
        
        if not all([right_shoulder, right_elbow, right_wrist]):
            return self.push_up_state['count']
        
        # 计算肘关节角度
        angle = self.calculate_angle(
            (right_shoulder['x'], right_shoulder['y']),
            (right_elbow['x'], right_elbow['y']),
            (right_wrist['x'], right_wrist['y'])
        )
        self.push_up_state['angles'].append(angle)
        
        # 动作计数逻辑（撑起时角度>160，下降到低点时计数）
        if angle > 160 and not self.push_up_state['is_up']:
            self.push_up_state['is_up'] = True  # 标记为撑起状态
        elif angle < 90 and self.push_up_state['is_up']:
            self.push_up_state['count'] += 1  # 完成一次动作
            self.push_up_state['is_up'] = False
            print(f"俯卧撑计数: {self.push_up_state['count']}")
        
        # 同步到counter保持兼容性
        self.counter = self.push_up_state['count']
        return self.push_up_state['count']
    
    def count_sit_up(self, keypoints):
        """仰卧起坐计数算法 - 参考备份代码改进
        规则：基于髋-膝-踝角度变化判断起坐动作
        """
        if not keypoints or len(keypoints) < 17:
            return self.sit_up_state['count']
        
        # 获取关键节点（髋、膝、踝）
        hip = self.get_keypoint(keypoints, 'right_hip') or self.get_keypoint(keypoints, 'left_hip')
        knee = self.get_keypoint(keypoints, 'right_knee') or self.get_keypoint(keypoints, 'left_knee')
        ankle = self.get_keypoint(keypoints, 'right_ankle') or self.get_keypoint(keypoints, 'left_ankle')
        
        if not all([hip, knee, ankle]):
            return self.sit_up_state['count']
        
        # 计算腿部弯曲角度
        angle = self.calculate_angle(
            (hip['x'], hip['y']),
            (knee['x'], knee['y']),
            (ankle['x'], ankle['y'])
        )
        self.sit_up_state['angles'].append(angle)
        
        # 动作计数逻辑：
        # 躺下时腿部角度较大（约150-180度），起坐时角度减小
        # 当角度从大到小变化（起坐）再恢复到躺姿时计数
        if angle > 150 and not self.sit_up_state['is_up']:
            self.sit_up_state['is_up'] = True  # 标记为躺下状态
        elif angle < 100 and self.sit_up_state['is_up']:
            self.sit_up_state['count'] += 1  # 完成一次起坐动作
            self.sit_up_state['is_up'] = False
            print(f"仰卧起坐计数: {self.sit_up_state['count']}")
        
        # 同步到counter保持兼容性
        self.counter = self.sit_up_state['count']
        return self.sit_up_state['count']
    
    def process_frame(self, frame):
        """处理单帧图像（参考备份代码改进）
        返回计数和标注后的帧
        """
        keypoints, annotated_frame = self.detect_pose(frame)
        
        if keypoints and self.exercise_type:
            # 检测单杠（用于引体向上）
            bar_detection = None
            if self.exercise_type == 'pull_up':
                bar_detection = self.detect_objects(frame)
            
            if self.exercise_type == 'pull_up':
                self.counter = self.count_pull_up(keypoints, frame.shape[0] if frame is not None else None, bar_detection)
            elif self.exercise_type == 'push_up':
                self.counter = self.count_push_up(keypoints)
            elif self.exercise_type == 'sit_up':
                self.counter = self.count_sit_up(keypoints)
            
            # 在帧上显示结果（参考备份代码）
            try:
                # 添加半透明背景
                overlay = annotated_frame.copy()
                cv2.rectangle(overlay, (5, 5), (250, 80), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.5, annotated_frame, 0.5, 0, annotated_frame)
                
                # 显示计数
                cv2.putText(annotated_frame, f"Count: {self.counter}", (15, 35),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                # 显示得分
                score = self.counter * 10  # 简单计分
                cv2.putText(annotated_frame, f"Score: {score}", (15, 70),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                
                # 显示考试类型
                exam_type_text = {
                    'pull_up': 'Pull Up',
                    'push_up': 'Push Up', 
                    'sit_up': 'Sit Up'
                }.get(self.exercise_type, self.exercise_type)
                cv2.putText(annotated_frame, exam_type_text, (15, 105),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
            except Exception as e:
                print(f"绘制结果时出错: {e}")
        
        return self.counter, annotated_frame
    
    def get_keypoints_json(self, keypoints):
        """将关键点转换为JSON格式"""
        if not keypoints or len(keypoints) == 0:
            return []
        
        result = []
        for person_kpts in keypoints:
            person_data = []
            for kpt in person_kpts:
                if kpt:
                    person_data.append({
                        'x': kpt['x'],
                        'y': kpt['y'],
                        'confidence': kpt['confidence']
                    })
                else:
                    person_data.append(None)
            result.append(person_data)
        return result
    
    def get_skeleton_connections(self):
        """获取人体骨架连接线（用于前端绘制）- COCO格式"""
        return [
            [0, 1], [1, 2], [2, 3], [3, 4],  # 头部: 鼻子-左眼-左耳-右耳-右眼
            [0, 5], [5, 7], [7, 9],          # 左臂: 鼻子-左肩-左肘-左腕
            [0, 6], [6, 8], [8, 10],         # 右臂: 鼻子-右肩-右肘-右腕
            [5, 6],                          # 肩膀: 左肩-右肩
            [5, 11], [6, 12],                # 躯干: 左肩-左髋, 右肩-右髋
            [11, 12],                        # 髋部: 左髋-右髋
            [11, 13], [13, 15],              # 左腿: 左髋-左膝-左踝
            [12, 14], [14, 16]               # 右腿: 右髋-右膝-右踝
        ]


class FaceRecognitionHelper:
    """人脸识别助手 - 使用MediaPipe或OpenCV的Haar级联分类器"""
    
    def __init__(self):
        """初始化人脸检测器"""
        self.known_encodings = []
        self.known_names = []
        
        if HAS_MEDIAIPE:
            self.mp_face_detection = mp.solutions.face_detection
            self.mp_drawing = mp.solutions.drawing_utils
            self.face_detection = self.mp_face_detection.FaceDetection(
                model_selection=0,
                min_detection_confidence=0.5
            )
            self.use_mediapipe = True
        else:
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
            self.use_mediapipe = False
    
    def extract_face_encoding(self, image):
        """提取人脸特征"""
        if image is None:
            return None
        
        if len(image.shape) == 3:
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        else:
            rgb_image = image
        
        if self.use_mediapipe:
            results = self.face_detection.process(rgb_image)
            if results.detections:
                h, w = image.shape[:2]
                detection = results.detections[0]
                bbox = detection.location_data.relative_bounding_box
                x = int(bbox.xmin * w)
                y = int(bbox.ymin * h)
                bw = int(bbox.width * w)
                bh = int(bbox.height * h)
                
                x, y = max(0, x), max(0, y)
                bw = min(w - x, bw)
                bh = min(h - y, bh)
                
                face_roi = image[y:y+bh, x:x+bw]
                if face_roi.size > 0:
                    face_resized = cv2.resize(face_roi, (100, 100))
                    gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
                    encoding = gray.flatten().tolist()
                    return encoding
            return None
        else:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
            
            if len(faces) > 0:
                x, y, w, h = faces[0]
                face_roi = gray[y:y+h, x:x+w]
                face_resized = cv2.resize(face_roi, (100, 100))
                encoding = face_resized.flatten().tolist()
                return encoding
            return None
    
    def compare_faces(self, encoding1, encoding2, tolerance=5000):
        """比较两个人脸编码"""
        if encoding1 is None or encoding2 is None:
            return False, 1.0
        
        distance = np.linalg.norm(np.array(encoding1) - np.array(encoding2))
        match = distance < tolerance
        
        return match, float(distance)
    
    def load_known_faces(self, students):
        """加载已知人脸库"""
        self.known_encodings = []
        self.known_names = []
        
        for student in students:
            if student.face_encoding:
                self.known_encodings.append(np.array(student.face_encoding))
                self.known_names.append({
                    'id': student.id,
                    'name': student.name,
                    'student_no': student.student_no
                })
    
    def recognize_face(self, encoding):
        """识别人脸"""
        if encoding is None or len(self.known_encodings) == 0:
            return {'match': False, 'student': None, 'distance': 1.0}
        
        min_distance = float('inf')
        best_match = None
        
        encoding_array = np.array(encoding)
        
        for i, known_encoding in enumerate(self.known_encodings):
            try:
                if known_encoding is None or len(known_encoding) != len(encoding):
                    continue
                distance = np.linalg.norm(encoding_array - known_encoding)
                if distance < min_distance:
                    min_distance = distance
                    best_match = self.known_names[i]
            except Exception as e:
                print(f"比较人脸编码时出错: {e}")
                continue
        
        tolerance = 6000
        
        print(f"最小距离: {min_distance}, 阈值: {tolerance}, 匹配结果: {min_distance < tolerance}")
        
        match = min_distance < tolerance
        
        return {
            'match': bool(match),
            'student': best_match if match else None,
            'distance': float(min_distance)
        }


def save_face_image(image, save_path):
    """保存人脸图像"""
    if image is None or save_path is None:
        return False
    
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    cv2.imwrite(save_path, image)
    return True


def detect_face_in_image(image):
    """检测图像中的人脸"""
    if image is None:
        return None, None
    
    if len(image.shape) == 3:
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    else:
        rgb_image = image
    
    if HAS_MEDIAIPE:
        try:
            mp_face_detection = mp.solutions.face_detection
            face_detection = mp_face_detection.FaceDetection(
                model_selection=0,
                min_detection_confidence=0.5
            )
            results = face_detection.process(rgb_image)
            if results.detections:
                h, w = image.shape[:2]
                detection = results.detections[0]
                bbox = detection.location_data.relative_bounding_box
                x = int(bbox.xmin * w)
                y = int(bbox.ymin * h)
                bw = int(bbox.width * w)
                bh = int(bbox.height * h)
                
                x, y = max(0, x), max(0, y)
                bw = min(w - x, bw)
                bh = min(h - y, bh)
                
                face_roi = image[y:y+bh, x:x+bw] if len(image.shape) == 3 else rgb_image[y:y+bh, x:x+bw]
                return face_roi, (x, y, bw, bh)
        except Exception as e:
            print(f"MediaPipe face detection error: {e}")
    
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    face_cascade = cv2.CascadeClassifier(cascade_path)
    
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)
    
    if len(faces) > 0:
        x, y, w, h = faces[0]
        face_roi = image[y:y+h, x:x+w] if len(image.shape) == 3 else gray[y:y+h, x:x+w]
        return face_roi, (x, y, w, h)
    
    return None, None


def validate_face_quality(image):
    """验证人脸图像质量"""
    if image is None:
        return False, "图像无效"
    
    h, w = image.shape[:2] if len(image.shape) == 2 else image.shape[:2]
    
    if h < 100 or w < 100:
        return False, "图像分辨率过低，请提供更清晰的照片"
    
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    
    brightness = np.mean(gray)
    
    if brightness < 50:
        return False, "图像过暗，请改善光线条件"
    if brightness > 200:
        return False, "图像过亮，请改善光线条件"
    
    return True, "人脸图像质量合格"
