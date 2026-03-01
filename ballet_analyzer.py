"""Ballet pose estimation and feedback using MediaPipe."""

import math
import cv2
import mediapipe as mp
import numpy as np


class BalletAnalyzer:
    def __init__(self):
        self.mp_pose = mp.solutions.pose

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze_image(self, filepath: str) -> dict:
        """Analyze a single image file and return pose feedback."""
        image = cv2.imread(filepath)
        if image is None:
            return self._no_detection_response()

        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        with self.mp_pose.Pose(
            static_image_mode=True,
            model_complexity=2,
            min_detection_confidence=0.5,
        ) as pose:
            results = pose.process(rgb)

        if not results.pose_landmarks:
            return self._no_detection_response()

        landmarks = results.pose_landmarks.landmark
        feedback = self.generate_feedback(landmarks)
        score, grade = self._compute_score(feedback)
        suggestions = self._collect_suggestions(feedback)

        return {
            "detected": True,
            "landmarks_summary": self._landmark_summary(landmarks),
            "feedback": feedback,
            "suggestions": suggestions,
            "score": score,
            "grade": grade,
        }

    def analyze_video(self, filepath: str) -> dict:
        """Analyze a video file by sampling up to 30 frames."""
        cap = cv2.VideoCapture(filepath)
        if not cap.isOpened():
            return self._no_detection_response(is_video=True)

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        sample_count = min(30, total_frames)

        if total_frames <= 0:
            cap.release()
            return self._no_detection_response(is_video=True)

        indices = [int(i * total_frames / sample_count) for i in range(sample_count)]

        all_feedback = []
        frames_with_pose = 0

        with self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=2,
            min_detection_confidence=0.5,
        ) as pose:
            for idx in indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ret, frame = cap.read()
                if not ret:
                    continue
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = pose.process(rgb)
                if results.pose_landmarks:
                    frames_with_pose += 1
                    fb = self.generate_feedback(results.pose_landmarks.landmark)
                    all_feedback.append(fb)

        cap.release()

        if not all_feedback:
            return self._no_detection_response(is_video=True)

        aggregated = self._aggregate_video_feedback(all_feedback)
        score, grade = self._compute_score(aggregated)
        suggestions = self._collect_suggestions(aggregated)
        consistency = self._consistency_score(all_feedback)

        return {
            "detected": True,
            "frame_count": total_frames,
            "frames_analyzed": frames_with_pose,
            "feedback": aggregated,
            "suggestions": suggestions,
            "score": score,
            "grade": grade,
            "consistency": consistency,
        }

    def generate_feedback(self, landmarks) -> dict:
        """Evaluate ballet-specific metrics from MediaPipe landmarks."""
        lm = landmarks  # shorthand

        feedback = {}
        feedback["posture"] = self._check_posture(lm)
        feedback["turnout"] = self._check_turnout(lm)
        feedback["arm_position"] = self._check_arms(lm)
        feedback["leg_extension"] = self._check_legs(lm)
        feedback["head_position"] = self._check_head(lm)
        feedback["balance"] = self._check_balance(lm)

        return feedback

    # ------------------------------------------------------------------
    # Ballet metric checks
    # ------------------------------------------------------------------

    def _check_posture(self, lm) -> dict:
        """Check vertical alignment of shoulders → hips → ankles."""
        try:
            l_sh = lm[11]
            r_sh = lm[12]
            l_hip = lm[23]
            r_hip = lm[24]
            l_ank = lm[27]
            r_ank = lm[28]

            sh_cx = (l_sh.x + r_sh.x) / 2
            hip_cx = (l_hip.x + r_hip.x) / 2
            ank_cx = (l_ank.x + r_ank.x) / 2

            lateral_dev = max(
                abs(sh_cx - hip_cx),
                abs(hip_cx - ank_cx),
                abs(sh_cx - ank_cx),
            )

            # Check shoulder level
            sh_level_diff = abs(l_sh.y - r_sh.y)

            if lateral_dev < 0.04 and sh_level_diff < 0.03:
                return {
                    "status": "good",
                    "score": 90,
                    "comment": "Excellent vertical alignment through shoulders, hips, and ankles.",
                    "suggestion": "Maintain this upright posture and engage your core.",
                }
            elif lateral_dev < 0.08:
                return {
                    "status": "needs_improvement",
                    "score": 65,
                    "comment": "Slight lateral shift detected in your vertical alignment.",
                    "suggestion": "Imagine a plumb line from the crown of your head to the floor and stack each body segment beneath it.",
                }
            else:
                return {
                    "status": "needs_improvement",
                    "score": 40,
                    "comment": "Significant forward lean or lateral tilt in your alignment.",
                    "suggestion": "Engage your abdominals, lengthen through the spine, and check that your weight is evenly distributed.",
                }
        except Exception:
            return self._not_detected("posture")

    def _check_turnout(self, lm) -> dict:
        """Estimate hip-to-ankle lateral spread as a turnout proxy."""
        try:
            l_hip = lm[23]
            r_hip = lm[24]
            l_ank = lm[27]
            r_ank = lm[28]

            hip_width = abs(r_hip.x - l_hip.x)
            ank_width = abs(r_ank.x - l_ank.x)

            ratio = ank_width / hip_width if hip_width > 0 else 0

            if ratio >= 1.1:
                return {
                    "status": "good",
                    "score": 88,
                    "comment": "Good turnout: ankle width exceeds hip width indicating open rotation.",
                    "suggestion": "Ensure turnout originates from the hip joint, not the knee or ankle.",
                }
            elif ratio >= 0.85:
                return {
                    "status": "needs_improvement",
                    "score": 60,
                    "comment": "Moderate turnout detected; feet could be more open.",
                    "suggestion": "Focus on external hip rotation exercises (e.g., frog stretch) to improve hip turnout safely.",
                }
            else:
                return {
                    "status": "needs_improvement",
                    "score": 35,
                    "comment": "Limited turnout: ankles are close together relative to hips.",
                    "suggestion": "Work on external hip rotator strength. Avoid forcing turnout from the knee or ankle.",
                }
        except Exception:
            return self._not_detected("turnout")

    def _check_arms(self, lm) -> dict:
        """Check arm symmetry and curvature (port de bras)."""
        try:
            l_sh = lm[11]
            r_sh = lm[12]
            l_el = lm[13]
            r_el = lm[14]
            l_wr = lm[15]
            r_wr = lm[16]

            # Measure arm curvature: elbow should be slightly lower than shoulder mid
            l_curve = l_el.y - l_sh.y  # positive = elbow below shoulder (good)
            r_curve = r_el.y - r_sh.y

            # Symmetry between left and right arm position
            l_arm_height = l_sh.y - l_wr.y  # negative if wrist above shoulder
            r_arm_height = r_sh.y - r_wr.y
            asymmetry = abs(l_arm_height - r_arm_height)

            if asymmetry < 0.05 and l_curve > -0.02 and r_curve > -0.02:
                return {
                    "status": "good",
                    "score": 85,
                    "comment": "Arms are symmetrical with a soft, rounded port de bras shape.",
                    "suggestion": "Keep fingertips soft and gaze directed over the leading hand.",
                }
            elif asymmetry < 0.12:
                return {
                    "status": "needs_improvement",
                    "score": 62,
                    "comment": "Slight arm asymmetry detected.",
                    "suggestion": "Check that both elbows are lifted at the same height and that wrists follow a curved, not angular, line.",
                }
            else:
                return {
                    "status": "needs_improvement",
                    "score": 38,
                    "comment": "Significant arm asymmetry or dropped elbows observed.",
                    "suggestion": "Practice port de bras in front of a mirror. Think of holding a large beach ball between your arms.",
                }
        except Exception:
            return self._not_detected("arm_position")

    def _check_legs(self, lm) -> dict:
        """Check leg straightness and extension using hip-knee-ankle angle."""
        try:
            scores = []
            comments = []

            for side, hip_i, knee_i, ank_i in [
                ("left", 23, 25, 27),
                ("right", 24, 26, 28),
            ]:
                hip = lm[hip_i]
                knee = lm[knee_i]
                ank = lm[ank_i]
                angle = self._angle_3pts(
                    (hip.x, hip.y),
                    (knee.x, knee.y),
                    (ank.x, ank.y),
                )
                if angle >= 165:
                    scores.append(90)
                elif angle >= 145:
                    scores.append(68)
                    comments.append(f"{side} knee slightly bent ({angle:.0f}°)")
                else:
                    scores.append(40)
                    comments.append(f"{side} knee noticeably bent ({angle:.0f}°)")

            avg_score = sum(scores) / len(scores)
            if not comments:
                return {
                    "status": "good",
                    "score": avg_score,
                    "comment": "Legs appear straight and well-extended.",
                    "suggestion": "Maintain length through the legs by engaging the quadriceps.",
                }
            else:
                return {
                    "status": "needs_improvement",
                    "score": avg_score,
                    "comment": " | ".join(comments),
                    "suggestion": "Focus on straightening the supporting leg completely. Engage the thigh muscles to lock the knee.",
                }
        except Exception:
            return self._not_detected("leg_extension")

    def _check_head(self, lm) -> dict:
        """Check head position relative to shoulder center."""
        try:
            nose = lm[0]
            l_sh = lm[11]
            r_sh = lm[12]

            sh_cx = (l_sh.x + r_sh.x) / 2
            lateral_offset = abs(nose.x - sh_cx)

            # How far forward/backward (z axis, if available)
            nose_above = (l_sh.y + r_sh.y) / 2 - nose.y  # positive = nose above shoulders

            if lateral_offset < 0.04 and nose_above > 0.05:
                return {
                    "status": "good",
                    "score": 88,
                    "comment": "Head is centered over shoulders with good lift.",
                    "suggestion": "Lengthen the back of the neck and keep chin level.",
                }
            elif lateral_offset < 0.08:
                return {
                    "status": "needs_improvement",
                    "score": 65,
                    "comment": "Head tilted slightly to one side.",
                    "suggestion": "Imagine a thread pulling the crown of your head straight up to the ceiling.",
                }
            else:
                return {
                    "status": "needs_improvement",
                    "score": 40,
                    "comment": "Head is noticeably off-center or dropped forward.",
                    "suggestion": "Keep your chin parallel to the floor and your gaze forward. Avoid collapsing the chest.",
                }
        except Exception:
            return self._not_detected("head_position")

    def _check_balance(self, lm) -> dict:
        """Check lateral balance: hip center of mass vs ankle center."""
        try:
            l_hip = lm[23]
            r_hip = lm[24]
            l_ank = lm[27]
            r_ank = lm[28]

            hip_cx = (l_hip.x + r_hip.x) / 2
            ank_cx = (l_ank.x + r_ank.x) / 2

            offset = abs(hip_cx - ank_cx)

            if offset < 0.03:
                return {
                    "status": "good",
                    "score": 90,
                    "comment": "Weight is evenly distributed; excellent lateral balance.",
                    "suggestion": "Continue building proprioception with single-leg balance exercises.",
                }
            elif offset < 0.07:
                return {
                    "status": "needs_improvement",
                    "score": 65,
                    "comment": "Slight lateral weight shift detected.",
                    "suggestion": "Press evenly through all four corners of each foot and engage the core to center your pelvis.",
                }
            else:
                return {
                    "status": "needs_improvement",
                    "score": 38,
                    "comment": "Significant weight shift to one side.",
                    "suggestion": "Practice relevés and balances on each leg separately to equalize strength.",
                }
        except Exception:
            return self._not_detected("balance")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _not_detected(self, metric: str) -> dict:
        return {
            "status": "not_detected",
            "score": None,
            "comment": f"Could not evaluate {metric.replace('_', ' ')} — landmark(s) not visible.",
            "suggestion": f"Ensure your full body is visible in the frame for {metric.replace('_', ' ')} analysis.",
        }

    def _no_detection_response(self, is_video: bool = False) -> dict:
        base = {
            "detected": False,
            "feedback": {},
            "suggestions": ["Ensure the dancer's full body is visible in good lighting."],
            "score": 0,
            "grade": "N/A",
        }
        if is_video:
            base.update({"frame_count": 0, "frames_analyzed": 0, "consistency": 0})
        else:
            base["landmarks_summary"] = {}
        return base

    def _compute_score(self, feedback: dict) -> tuple:
        scores = [
            v["score"]
            for v in feedback.values()
            if isinstance(v, dict) and v.get("score") is not None
        ]
        if not scores:
            return 0, "N/A"
        avg = sum(scores) / len(scores)
        grade = "A" if avg >= 90 else "B" if avg >= 75 else "C" if avg >= 60 else "D"
        return round(avg, 1), grade

    def _collect_suggestions(self, feedback: dict) -> list:
        suggestions = []
        for v in feedback.values():
            if isinstance(v, dict) and v.get("suggestion") and v.get("status") != "good":
                suggestions.append(v["suggestion"])
        return suggestions

    def _landmark_summary(self, landmarks) -> dict:
        """Return a compact dict of key landmark positions."""
        key_indices = {
            "nose": 0,
            "left_shoulder": 11,
            "right_shoulder": 12,
            "left_elbow": 13,
            "right_elbow": 14,
            "left_wrist": 15,
            "right_wrist": 16,
            "left_hip": 23,
            "right_hip": 24,
            "left_knee": 25,
            "right_knee": 26,
            "left_ankle": 27,
            "right_ankle": 28,
        }
        summary = {}
        for name, idx in key_indices.items():
            lm = landmarks[idx]
            summary[name] = {
                "x": round(lm.x, 4),
                "y": round(lm.y, 4),
                "visibility": round(lm.visibility, 3),
            }
        return summary

    def _aggregate_video_feedback(self, all_feedback: list) -> dict:
        """Average scores and pick the most common status per metric."""
        if not all_feedback:
            return {}

        metrics = all_feedback[0].keys()
        aggregated = {}

        for metric in metrics:
            metric_results = [fb[metric] for fb in all_feedback if metric in fb]
            detected = [r for r in metric_results if r["status"] != "not_detected"]

            if not detected:
                aggregated[metric] = metric_results[0]
                continue

            avg_score = sum(r["score"] for r in detected) / len(detected)
            good_count = sum(1 for r in detected if r["status"] == "good")
            status = "good" if good_count >= len(detected) / 2 else "needs_improvement"

            # Use the most recent comment/suggestion
            aggregated[metric] = {
                "status": status,
                "score": round(avg_score, 1),
                "comment": detected[-1]["comment"],
                "suggestion": detected[-1]["suggestion"],
            }

        return aggregated

    def _consistency_score(self, all_feedback: list) -> float:
        """Return a 0-100 consistency score based on score variance across frames."""
        if len(all_feedback) < 2:
            return 100.0

        frame_scores = []
        for fb in all_feedback:
            scores = [
                v["score"]
                for v in fb.values()
                if isinstance(v, dict) and v.get("score") is not None
            ]
            if scores:
                frame_scores.append(sum(scores) / len(scores))

        if not frame_scores:
            return 0.0

        std = float(np.std(frame_scores))
        consistency = max(0.0, 100.0 - std * 3)
        return round(consistency, 1)

    @staticmethod
    def _angle_3pts(a, b, c) -> float:
        """Return the angle at point b (in degrees) formed by a-b-c."""
        ba = (a[0] - b[0], a[1] - b[1])
        bc = (c[0] - b[0], c[1] - b[1])
        dot = ba[0] * bc[0] + ba[1] * bc[1]
        mag_ba = math.hypot(*ba)
        mag_bc = math.hypot(*bc)
        if mag_ba == 0 or mag_bc == 0:
            return 180.0
        cos_angle = max(-1.0, min(1.0, dot / (mag_ba * mag_bc)))
        return math.degrees(math.acos(cos_angle))
