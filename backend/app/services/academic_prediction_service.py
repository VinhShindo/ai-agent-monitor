import os
import logging
import gc
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.academic import CourseSection, Term
from app.models.student import Enrollment, Grade, Student


@dataclass
class _ModelCache:
    gpa_model: Any = None
    gpa_scalers: Any = None
    risk_bundle: Any = None
    subject_bundle: Any = None
    career_bundle: Any = None


_CACHE = _ModelCache()
logger = logging.getLogger(__name__)


class AcademicPredictionService:
    """Inference-only service that reuses trained artifacts from AI_Monitor/models."""

    FEATURE_MAP = {
        "X1_KHOA_HOC_MAY_TINH": ["FIT4011", "FIT3001", "FIT3002", "FIT3003", "FIT3004"],
        "X2_PHAT_TRIEN_PHAN_MEM": ["FIT4015", "FIT4016", "FIT4007", "FIT4003", "FIT4014"],
        "X3_HE_THONG_NHUNG_IOT": ["FIT4013", "FIT4002", "FIT4006", "FIT4012", "FIT4018"],
        "X4_HE_THONG_THONG_TIN": ["FIT4005", "FIT4008", "FIT4009"],
    }

    LABEL_TO_KEY = {
        "Khoa học Máy tính": "X1_KHOA_HOC_MAY_TINH",
        "Phát triển Phần mềm": "X2_PHAT_TRIEN_PHAN_MEM",
        "Hệ thống Nhúng & IoT": "X3_HE_THONG_NHUNG_IOT",
        "Hệ thống Thông tin": "X4_HE_THONG_THONG_TIN",
    }

    WEIGHT_MAP = {
        "FIT4013": 5.0,
        "FIT4002": 4.0,
        "FIT4006": 4.0,
        "FIT4018": 3.0,
        "FIT4011": 2.5,
        "FIT4005": 2.0,
        "FIT4008": 2.0,
    }

    SUBJECT_NUMERICAL_COLS = [
        "Attendance_Score",
        "Midterm_Score_1",
        "Midterm_Score_2",
        "Weight_Midterm_Total",
        "Weight_Final_Exam",
    ]

    def __init__(self, db: Session):
        self.db = db
        root = Path(__file__).resolve().parents[3]
        self.ai_monitor_dir = Path(os.getenv("AI_MONITOR_DIR", str(root / "AI_Monitor")))
        self.model_dir = self.ai_monitor_dir / "models"

    def run_full_ai_analysis(self, student_id: int, term_id: Optional[int] = None) -> Dict[str, Any]:
        student = self._get_student(student_id)

        return {
            "student_id": student.id,
            "student_code": student.student_code,
            "gpa_forecast": self.analyze_gpa(student),
            "academic_risk": self.analyze_academic_risk(student),
            "subject_analysis": self.analyze_subject_risks(student, term_id=term_id),
            "final_exam_projection": self.analyze_final_exam_projection(student, term_id=term_id),
            "career_advice": self.analyze_career(student),
        }

    def analyze_final_exam_projection(self, student: Student, term_id: Optional[int] = None) -> Dict[str, Any]:
        resolved_term_id = self._resolve_subject_term(student.id, term_id)
        if not resolved_term_id:
            return {
                "term_id": None,
                "courses": [],
                "summary": "Không tìm thấy học kỳ để dự đoán điểm cuối kỳ.",
            }

        rows = (
            self.db.query(Enrollment)
            .join(CourseSection, Enrollment.section_id == CourseSection.id)
            .filter(Enrollment.student_id == student.id, CourseSection.term_id == resolved_term_id)
            .all()
        )
        if not rows:
            return {
                "term_id": resolved_term_id,
                "courses": [],
                "summary": "Sinh viên chưa có môn học trong học kỳ được chọn.",
            }

        baseline = self._student_subject_component_baseline(student.id)
        historical_delta = self._historical_final_midterm_delta(student.id)

        courses: List[Dict[str, Any]] = []
        for enrollment in rows:
            section = enrollment.section
            course = section.course if section else None
            if not section or not course:
                continue

            grade = enrollment.grade
            attendance_score = (
                float(grade.attendance_score)
                if grade and grade.attendance_score is not None
                else float(baseline["attendance"])
            )

            midterm_values = []
            if grade and grade.midterm1_score is not None:
                midterm_values.append(float(grade.midterm1_score))
            if grade and grade.midterm2_score is not None:
                midterm_values.append(float(grade.midterm2_score))
            if grade and grade.midterm3_score is not None:
                midterm_values.append(float(grade.midterm3_score))

            midterm_avg = (
                round(sum(midterm_values) / len(midterm_values), 2)
                if midterm_values
                else float(baseline["midterm1"])
            )

            if grade and grade.final_score is not None:
                predicted_final = round(float(grade.final_score), 2)
                confidence = "actual"
            else:
                predicted_final, confidence = self._estimate_final_score(
                    attendance_score=attendance_score,
                    midterm_avg=midterm_avg,
                    historical_delta=historical_delta,
                    observed_midterm_count=len(midterm_values),
                )

            predicted_total = round(
                attendance_score * 0.1 + midterm_avg * 0.3 + predicted_final * 0.6,
                2,
            )

            required_for_pass = self._required_final_for_target(attendance_score, midterm_avg, 4.0)
            required_for_kha = self._required_final_for_target(attendance_score, midterm_avg, 7.0)
            required_for_gioi = self._required_final_for_target(attendance_score, midterm_avg, 8.5)

            if predicted_total < 4.0:
                risk_level = "CAO"
            elif predicted_total < 5.5:
                risk_level = "TRUNG_BINH"
            else:
                risk_level = "THAP"

            advice = self._build_final_exam_advice(
                attendance_score=attendance_score,
                midterm_avg=midterm_avg,
                predicted_total=predicted_total,
                required_for_pass=required_for_pass,
            )
            roadmap = self._build_final_exam_roadmap(
                attendance_score=attendance_score,
                midterm_avg=midterm_avg,
                predicted_total=predicted_total,
                required_for_pass=required_for_pass,
            )

            courses.append(
                {
                    "section_id": section.id,
                    "course_code": course.code,
                    "course_name": course.name,
                    "attendance_score": round(attendance_score, 2),
                    "midterm_avg": round(midterm_avg, 2),
                    "predicted_final_score": predicted_final,
                    "predicted_total_score": predicted_total,
                    "required_final_for_pass": required_for_pass,
                    "required_final_for_kha": required_for_kha,
                    "required_final_for_gioi": required_for_gioi,
                    "confidence": confidence,
                    "risk_level": risk_level,
                    "advice": advice,
                    "roadmap": roadmap,
                }
            )

        courses = sorted(courses, key=lambda c: (0 if c["risk_level"] == "CAO" else 1, c["predicted_total_score"]))
        high_risk_count = sum(1 for c in courses if c["risk_level"] == "CAO")
        medium_risk_count = sum(1 for c in courses if c["risk_level"] == "TRUNG_BINH")

        summary = (
            f"Học kỳ {resolved_term_id}: {len(courses)} môn. "
            f"Nguy cơ cao: {high_risk_count}, trung bình: {medium_risk_count}."
        )

        return {
            "term_id": resolved_term_id,
            "courses": courses,
            "summary": summary,
        }

    def analyze_gpa(self, student: Student) -> Optional[float]:
        features = self._prepare_gpa_input(student)
        if not features:
            if student.gpa_10 is not None:
                # Legacy imported grades may miss enrollment/term links; fallback to current cumulative GPA.
                return round(float(student.gpa_10), 2)
            return None
        try:
            np, pd, joblib, _, _ = self._deps()
            self._load_gpa_assets(joblib)

            gpa_scaler = _CACHE.gpa_scalers["gpa_scaler"]
            ctx_scaler = _CACHE.gpa_scalers["ctx_scaler"]

            df_new = pd.DataFrame([features])

            dummy_gpa = np.zeros((1, 5))
            dummy_gpa[0, :4] = df_new[[f"GPA_K{i}" for i in range(1, 5)]].values
            scaled_gpa = gpa_scaler.transform(dummy_gpa)[:, :4].reshape(-1, 4, 1)

            ctx_cols = ["Credit_K5", "Core_Ratio_K5", "Attendance_Avg_K1_K4", "Core_Subj_Failed_Count"]
            scaled_ctx = ctx_scaler.transform(df_new[ctx_cols])

            pred_scaled = _CACHE.gpa_model.predict([scaled_gpa, scaled_ctx], verbose=0)
            dummy_res = np.zeros((1, 5))
            dummy_res[0, -1] = pred_scaled.flatten()[0]
            forecast = gpa_scaler.inverse_transform(dummy_res)[0, -1]
            forecast = min(max(float(forecast), 0.0), 10.0)

            return round(forecast, 2)
        except Exception:
            return None
        finally:
            self._release_gpa_assets()

    def analyze_academic_risk(self, student: Student) -> Optional[Dict[str, Any]]:
        features = self._prepare_risk_input(student)
        if not features:
            return None
        try:
            np, pd, joblib, _, _ = self._deps()
            self._load_risk_assets(joblib)

            bundle = _CACHE.risk_bundle
            model = bundle["model"]
            scaler = bundle["scaler"]
            feature_names = bundle["feature_names"]

            df_new = pd.DataFrame([features])
            missing = [c for c in feature_names if c not in df_new.columns]
            for col in missing:
                df_new[col] = 0.0
            df_new = df_new[feature_names]

            x_scaled = scaler.transform(df_new)
            x_array = np.ascontiguousarray(x_scaled)
            prob = float(model.predict_proba(x_array)[0, 1])
            threshold = 0.6
            is_alert = prob >= threshold

            return {
                "risk_probability": round(prob, 4),
                "risk_level": "CAO" if is_alert else "THAP",
                "is_alert": is_alert,
                "recommendation": self._risk_recommendation(features, prob, threshold),
            }
        finally:
            self._release_risk_assets()

    def analyze_subject_risks(self, student: Student, term_id: Optional[int] = None) -> List[Dict[str, Any]]:
        subject_inputs, resolved_term_id = self._prepare_subject_risk_input(student, term_id)
        if not subject_inputs:
            return []
        try:
            _, pd, joblib, _, _ = self._deps()
            self._load_subject_assets(joblib)

            bundle = _CACHE.subject_bundle
            model = bundle["model"]
            scaler = bundle["scaler"]
            feature_names = bundle["feature_names"]
            threshold = 0.4

            results: List[Dict[str, Any]] = []
            for subject_name, data in subject_inputs.items():
                df_new = pd.DataFrame([data])
                df_new["Midterm_Score_2"] = df_new["Midterm_Score_2"].fillna(0.0)

                df_encoded = pd.get_dummies(df_new, columns=["Subject_Category"], drop_first=True)
                df_encoded = df_encoded.reindex(columns=feature_names, fill_value=0)
                df_encoded[self.SUBJECT_NUMERICAL_COLS] = scaler.transform(df_encoded[self.SUBJECT_NUMERICAL_COLS])

                prob = float(model.predict_proba(df_encoded.values)[0, 1])
                is_risk = prob >= threshold

                results.append(
                    {
                        "term_id": resolved_term_id,
                        "subject_name": subject_name,
                        "fail_probability": round(prob, 4),
                        "risk_level": "CAO" if is_risk else "THAP",
                        "recommendation": self._subject_recommendation(data, prob, threshold),
                    }
                )

            return results
        finally:
            self._release_subject_assets()

    def analyze_career(self, student: Student) -> Optional[Dict[str, Any]]:
        scores = self._get_career_scores_raw(student)
        if not scores:
            return None
        try:
            np, pd, joblib, _, _ = self._deps()
            self._load_career_assets(joblib)

            bundle = _CACHE.career_bundle
            model = bundle["model"]
            scaler = bundle["scaler"]

            df_input = pd.DataFrame([scores])
            all_subjects = [s for sublist in self.FEATURE_MAP.values() for s in sublist]
            for code in set(all_subjects):
                if code not in df_input.columns:
                    df_input[code] = 0.0

            stats = self._career_feature_row(pd, np, df_input.iloc[0].to_dict())
            feature_cols = list(self.FEATURE_MAP.keys()) + [f"STD_{k}" for k in self.FEATURE_MAP.keys()]
            x_scaled = scaler.transform(pd.DataFrame([stats])[feature_cols])

            y_proba = model.predict_proba(x_scaled)[0]
            classes = model.classes_
            sorted_indices = np.argsort(y_proba)[::-1]
            ranked = [(str(classes[i]), float(y_proba[i])) for i in sorted_indices]

            return {
                "recommended_major": ranked[0][0],
                "probabilities": {name: round(prob, 4) for name, prob in ranked},
                "analysis": self._career_analysis(stats, ranked),
            }
        finally:
            self._release_career_assets()

    def _deps(self):
        try:
            os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

            import numpy as np
            import pandas as pd
            import joblib
            import tensorflow as tf  # noqa: F401

            # Keep TensorFlow on CPU by default to avoid CUDA/cuDNN mismatch,
            # while leaving GPU available for non-TF services (e.g., RAG/PyTorch).
            if os.getenv("AI_PREDICT_TF_DEVICE", "cpu").lower() != "gpu":
                try:
                    tf.config.set_visible_devices([], "GPU")
                except Exception:
                    pass

            try:
                from tensorflow.keras.models import load_model
            except Exception:
                from keras.models import load_model

            os.environ.setdefault("KERAS_BACKEND", "tensorflow")
            return np, pd, joblib, load_model, tf
        except Exception as exc:
            raise RuntimeError(
                "Missing ML dependencies. Install tensorflow, keras, xgboost, scikit-learn, pandas, joblib."
            ) from exc

    def _load_gpa_assets(self, joblib_module) -> None:
        if _CACHE.gpa_model is not None and _CACHE.gpa_scalers is not None:
            return
        _, _, _, load_model, _ = self._deps()

        fallback_model_path = self.model_dir / "gpa_lstm_model_runtime.keras"
        fallback_scaler_path = self.model_dir / "gpa_scalers_runtime.pkl"
        if fallback_model_path.exists() and fallback_scaler_path.exists():
            try:
                _CACHE.gpa_model = load_model(str(fallback_model_path), compile=False)
                _CACHE.gpa_scalers = joblib_module.load(fallback_scaler_path)
                return
            except Exception:
                logger.warning("Runtime GPA artifact incompatible, rebuilding fallback from training data", exc_info=True)
                self._train_gpa_fallback(joblib_module)
                return

        model_path = self.model_dir / "gpa_lstm_model.keras"
        scaler_path = self.model_dir / "gpa_scalers.pkl"
        self._ensure_file(model_path)
        self._ensure_file(scaler_path)
        try:
            _CACHE.gpa_model = load_model(str(model_path), compile=False)
            _CACHE.gpa_scalers = joblib_module.load(scaler_path)
            return
        except Exception:
            logger.warning("Primary GPA artifact incompatible, rebuilding fallback from training data", exc_info=True)
            self._train_gpa_fallback(joblib_module)

    def _train_gpa_fallback(self, joblib_module) -> None:
        np, pd, _, _, tf = self._deps()
        from sklearn.preprocessing import MinMaxScaler

        data_path = self.ai_monitor_dir / "training_data" / "gpa_data" / "data.csv"
        if not data_path.exists():
            raise RuntimeError(
                f"GPA model incompatible and fallback training data not found: {data_path}"
            )

        df = pd.read_csv(data_path)
        gpa_cols = [f"GPA_K{i}" for i in range(1, 5)]
        ctx_cols = ["Credit_K5", "Core_Ratio_K5", "Attendance_Avg_K1_K4", "Core_Subj_Failed_Count"]
        target = "GPA_K5_Target"

        required_cols = gpa_cols + ctx_cols + [target]
        for col in required_cols:
            if col not in df.columns:
                raise RuntimeError(f"Missing column in GPA training data: {col}")

        gpa_scaler = MinMaxScaler()
        ctx_scaler = MinMaxScaler()

        gpa_scaler.fit(df[gpa_cols + [target]])
        ctx_scaler.fit(df[ctx_cols])

        x_gpa = gpa_scaler.transform(df[gpa_cols + [target]])[:, :4].reshape(-1, 4, 1)
        x_ctx = ctx_scaler.transform(df[ctx_cols])
        y = gpa_scaler.transform(df[gpa_cols + [target]])[:, -1]

        gpa_in = tf.keras.Input(shape=(4, 1))
        lstm_out = tf.keras.layers.LSTM(64, activation="relu")(gpa_in)
        ctx_in = tf.keras.Input(shape=(len(ctx_cols),))
        merged = tf.keras.layers.Concatenate()([lstm_out, ctx_in])
        dense = tf.keras.layers.Dense(32, activation="relu")(merged)
        out = tf.keras.layers.Dense(1, activation="linear")(dense)

        model = tf.keras.Model(inputs=[gpa_in, ctx_in], outputs=out)
        model.compile(optimizer="adam", loss="mse")
        model.fit([x_gpa, x_ctx], y, epochs=20, batch_size=32, verbose=0)

        _CACHE.gpa_model = model
        _CACHE.gpa_scalers = {
            "gpa_scaler": gpa_scaler,
            "ctx_scaler": ctx_scaler,
        }

        # Save a runtime-compatible copy to avoid retraining every restart.
        fallback_model_path = self.model_dir / "gpa_lstm_model_runtime.keras"
        fallback_scaler_path = self.model_dir / "gpa_scalers_runtime.pkl"
        model.save(str(fallback_model_path))
        joblib_module.dump(_CACHE.gpa_scalers, fallback_scaler_path)

    def _load_risk_assets(self, joblib_module) -> None:
        if _CACHE.risk_bundle is not None:
            return
        model_path = self.model_dir / "risk_xgb_model.pkl"
        self._ensure_file(model_path)
        _CACHE.risk_bundle = joblib_module.load(model_path)

    def _load_subject_assets(self, joblib_module) -> None:
        if _CACHE.subject_bundle is not None:
            return
        model_path = self.model_dir / "sub_risk_xgb_model.pkl"
        self._ensure_file(model_path)
        _CACHE.subject_bundle = joblib_module.load(model_path)

    def _load_career_assets(self, joblib_module) -> None:
        if _CACHE.career_bundle is not None:
            return
        model_path = self.model_dir / "career_rf_model.pkl"
        self._ensure_file(model_path)
        _CACHE.career_bundle = joblib_module.load(model_path)

    def _release_gpa_assets(self) -> None:
        if _CACHE.gpa_model is not None:
            try:
                _, _, _, _, tf = self._deps()
                tf.keras.backend.clear_session()
            except Exception:
                pass
        _CACHE.gpa_model = None
        _CACHE.gpa_scalers = None
        gc.collect()

    def _release_risk_assets(self) -> None:
        _CACHE.risk_bundle = None
        gc.collect()

    def _release_subject_assets(self) -> None:
        _CACHE.subject_bundle = None
        gc.collect()

    def _release_career_assets(self) -> None:
        _CACHE.career_bundle = None
        gc.collect()

    def _ensure_file(self, path: Path) -> None:
        if not path.exists():
            raise RuntimeError(f"Model artifact not found: {path}")

    def _get_student(self, student_id: int) -> Student:
        student = self.db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise ValueError(f"Student {student_id} not found")
        return student

    def _get_current_term(self) -> Optional[Term]:
        current = self.db.query(Term).filter(Term.is_current.is_(True)).first()
        if current:
            return current
        return self.db.query(Term).order_by(Term.start_date.desc(), Term.id.desc()).first()

    def _prepare_gpa_input(self, student: Student) -> Dict[str, Any]:
        grades = (
            self.db.query(Grade, Enrollment, CourseSection, Term)
            .join(Enrollment, Grade.enrollment_id == Enrollment.id)
            .join(CourseSection, Enrollment.section_id == CourseSection.id)
            .join(Term, CourseSection.term_id == Term.id)
            .filter(Grade.student_id == student.id, Grade.total_score_10.isnot(None))
            .all()
        )
        if not grades:
            return {}

        term_scores: Dict[int, List[float]] = {}
        term_order_meta: Dict[int, Tuple[Any, int]] = {}
        first4_attendance_scores: List[float] = []

        for grade, _, _, term in grades:
            term_scores.setdefault(term.id, []).append(float(grade.total_score_10))
            term_order_meta[term.id] = (term.start_date, term.id)

        term_sequence = sorted(term_scores.keys(), key=lambda t: (term_order_meta[t][0] or 0, term_order_meta[t][1]))
        term_avg_scores = [sum(term_scores[t]) / len(term_scores[t]) for t in term_sequence[:4]]
        while len(term_avg_scores) < 4:
            term_avg_scores.append(0.0)

        selected_terms = set(term_sequence[:4])
        for grade, _, _, term in grades:
            if term.id in selected_terms and grade.attendance_score is not None:
                first4_attendance_scores.append(float(grade.attendance_score) / 10.0)

        attendance_avg = (
            sum(first4_attendance_scores) / len(first4_attendance_scores)
            if first4_attendance_scores
            else 0.9
        )

        current_term = self._get_current_term()
        credit_k5 = 18
        core_ratio_k5 = 0.8
        if current_term:
            current_rows = (
                self.db.query(Enrollment, CourseSection)
                .join(CourseSection, Enrollment.section_id == CourseSection.id)
                .filter(Enrollment.student_id == student.id, CourseSection.term_id == current_term.id)
                .all()
            )
            if current_rows:
                credits = []
                core_count = 0
                for _, section in current_rows:
                    c = section.course
                    if not c:
                        continue
                    credits.append(c.credits or 0)
                    if (c.code or "").upper().startswith("FIT"):
                        core_count += 1
                if credits:
                    raw_credit = float(sum(credits))
                    credit_k5 = int(min(max(raw_credit, 12.0), 30.0))
                else:
                    credit_k5 = 18
                core_ratio_k5 = (core_count / len(current_rows)) if current_rows else 0.8

        core_subj_failed_count = self._count_failed_core_courses(student.id)

        return {
            "GPA_K1": round(term_avg_scores[0], 2),
            "GPA_K2": round(term_avg_scores[1], 2),
            "GPA_K3": round(term_avg_scores[2], 2),
            "GPA_K4": round(term_avg_scores[3], 2),
            "Credit_K5": float(credit_k5),
            "Core_Ratio_K5": round(float(core_ratio_k5), 4),
            "Attendance_Avg_K1_K4": round(float(attendance_avg), 4),
            "Core_Subj_Failed_Count": float(core_subj_failed_count),
        }

    def _prepare_risk_input(self, student: Student) -> Dict[str, Any]:
        gpa_10 = float(student.gpa_10 or 0.0)

        recent_rows = (
            self.db.query(Grade)
            .filter(Grade.student_id == student.id, Grade.total_score_10.isnot(None))
            .order_by(Grade.updated_at.desc(), Grade.id.desc())
            .limit(5)
            .all()
        )
        recent_scores = [float(r.total_score_10) for r in recent_rows if r.total_score_10 is not None]
        avg_recent = (sum(recent_scores) / len(recent_scores)) if recent_scores else gpa_10

        failed_core_credits, total_core_credits = self._core_credit_stats(student.id)
        core_fail_rate = (failed_core_credits / total_core_credits) if total_core_credits > 0 else 0.0

        att_rows = (
            self.db.query(Grade.attendance_score)
            .filter(Grade.student_id == student.id, Grade.attendance_score.isnot(None))
            .all()
        )
        attendance_rate = (
            sum(float(r[0]) for r in att_rows) / (len(att_rows) * 10.0)
            if att_rows
            else 0.95
        )

        current_term = self._get_current_term()
        taught_credits = 18
        if current_term:
            term_credits = (
                self.db.query(Enrollment)
                .join(CourseSection, Enrollment.section_id == CourseSection.id)
                .filter(Enrollment.student_id == student.id, CourseSection.term_id == current_term.id)
                .all()
            )
            credits = [e.section.course.credits for e in term_credits if e.section and e.section.course and e.section.course.credits]
            if credits:
                taught_credits = int(sum(credits))

        return {
            "GPA_Accum": round(gpa_10, 2),
            "Core_Fail_Rate": round(core_fail_rate, 4),
            "Delta_GPA": round(avg_recent - gpa_10, 2),
            "Attendance_Rate": round(attendance_rate, 4),
            "Taught_Credits_K5": float(taught_credits),
        }

    def _prepare_subject_risk_input(
        self,
        student: Student,
        term_id: Optional[int],
    ) -> Tuple[Dict[str, Dict[str, Any]], Optional[int]]:
        resolved_term_id = self._resolve_subject_term(student.id, term_id)
        if not resolved_term_id:
            return {}, None

        rows = (
            self.db.query(Enrollment)
            .join(CourseSection, Enrollment.section_id == CourseSection.id)
            .filter(Enrollment.student_id == student.id, CourseSection.term_id == resolved_term_id)
            .all()
        )
        if not rows:
            return {}, resolved_term_id

        baseline = self._student_subject_component_baseline(student.id)

        subject_inputs: Dict[str, Dict[str, Any]] = {}
        for enrollment in rows:
            section = enrollment.section
            if not section or not section.course:
                continue
            grade = enrollment.grade
            course = section.course

            has_component_data = (
                grade is not None
                and any(
                    v is not None
                    for v in (
                        grade.attendance_score,
                        grade.midterm1_score,
                        grade.midterm2_score,
                        grade.final_score,
                        grade.total_score_10,
                    )
                )
            )
            if not has_component_data:
                continue

            key = f"{course.code} - {course.name}"
            subject_inputs[key] = {
                "Attendance_Score": float(grade.attendance_score)
                if grade and grade.attendance_score is not None
                else baseline["attendance"],
                "Midterm_Score_1": float(grade.midterm1_score)
                if grade and grade.midterm1_score is not None
                else baseline["midterm1"],
                "Midterm_Score_2": float(grade.midterm2_score)
                if grade and grade.midterm2_score is not None
                else baseline["midterm2"],
                "Weight_Midterm_Total": 0.4,
                "Weight_Final_Exam": 0.6,
                "Subject_Category": "Chuyen_Nganh" if (course.code or "").upper().startswith("FIT") else "Dai_Cuong",
            }

        return subject_inputs, resolved_term_id

    def _resolve_subject_term(self, student_id: int, explicit_term_id: Optional[int]) -> Optional[int]:
        if explicit_term_id:
            return explicit_term_id

        rows = (
            self.db.query(Enrollment, CourseSection, Term)
            .join(CourseSection, Enrollment.section_id == CourseSection.id)
            .join(Term, CourseSection.term_id == Term.id)
            .filter(Enrollment.student_id == student_id)
            .all()
        )
        if not rows:
            current = self._get_current_term()
            return current.id if current else None

        term_meta: Dict[int, Tuple[Any, int]] = {}
        term_has_components: Dict[int, int] = {}
        for enrollment, _, term in rows:
            grade = enrollment.grade
            if term.id not in term_meta:
                term_meta[term.id] = (term.start_date, term.id)

            has_component_data = (
                grade is not None
                and any(
                    v is not None
                    for v in (
                        grade.attendance_score,
                        grade.midterm1_score,
                        grade.midterm2_score,
                        grade.final_score,
                        grade.total_score_10,
                    )
                )
            )
            if has_component_data:
                term_has_components[term.id] = term_has_components.get(term.id, 0) + 1

        if term_has_components:
            return max(
                term_has_components.keys(),
                key=lambda tid: (term_meta[tid][0] or 0, term_meta[tid][1]),
            )

        current = self._get_current_term()
        if current:
            return current.id
        return max(term_meta.keys(), key=lambda tid: (term_meta[tid][0] or 0, term_meta[tid][1]))

    def _student_subject_component_baseline(self, student_id: int) -> Dict[str, float]:
        rows = self.db.query(Grade).filter(Grade.student_id == student_id).all()

        attendance = [float(r.attendance_score) for r in rows if r.attendance_score is not None]
        midterm1 = [float(r.midterm1_score) for r in rows if r.midterm1_score is not None]
        midterm2 = [float(r.midterm2_score) for r in rows if r.midterm2_score is not None]

        def _avg(values: List[float], default: float) -> float:
            return round(sum(values) / len(values), 2) if values else default

        return {
            "attendance": _avg(attendance, 8.0),
            "midterm1": _avg(midterm1, 6.0),
            "midterm2": _avg(midterm2, 6.0),
        }

    def _historical_final_midterm_delta(self, student_id: int) -> Optional[float]:
        rows = self.db.query(Grade).filter(Grade.student_id == student_id).all()

        deltas: List[float] = []
        for grade in rows:
            if grade.final_score is None:
                continue

            mids: List[float] = []
            if grade.midterm1_score is not None:
                mids.append(float(grade.midterm1_score))
            if grade.midterm2_score is not None:
                mids.append(float(grade.midterm2_score))
            if grade.midterm3_score is not None:
                mids.append(float(grade.midterm3_score))

            if not mids:
                continue
            deltas.append(float(grade.final_score) - (sum(mids) / len(mids)))

        if not deltas:
            return None
        return round(sum(deltas) / len(deltas), 3)

    def _estimate_final_score(
        self,
        attendance_score: float,
        midterm_avg: float,
        historical_delta: Optional[float],
        observed_midterm_count: int,
    ) -> Tuple[float, str]:
        if historical_delta is not None:
            predicted = midterm_avg + historical_delta + (attendance_score - 7.0) * 0.12
            confidence = "medium" if observed_midterm_count >= 2 else "low"
        else:
            predicted = midterm_avg * 0.82 + attendance_score * 0.18
            confidence = "low"

        predicted = round(min(max(predicted, 0.0), 10.0), 2)
        return predicted, confidence

    def _required_final_for_target(self, attendance_score: float, midterm_avg: float, target_total: float) -> Optional[float]:
        required = (target_total - attendance_score * 0.1 - midterm_avg * 0.3) / 0.6
        if required > 10.0:
            return None
        return round(max(0.0, required), 2)

    def _build_final_exam_advice(
        self,
        attendance_score: float,
        midterm_avg: float,
        predicted_total: float,
        required_for_pass: Optional[float],
    ) -> str:
        if predicted_total >= 7.0:
            return "Nên tập trung giữ phong độ: làm đề tổng hợp và ôn theo chủ đề nâng cao để đạt điểm cao ổn định."

        notes: List[str] = []
        if attendance_score < 7.0:
            notes.append("cần cải thiện chuyên cần và nộp bài đầy đủ")
        if midterm_avg < 6.0:
            notes.append("cần ôn lại kiến thức nền từ giữa kỳ")

        if required_for_pass is None:
            return "Qua môn rất khó trong khung điểm hiện tại. Cần gặp giảng viên cố vấn để xin chiến lược cứu điểm và ưu tiên môn nguy cấp."

        reason_text = f" ({'; '.join(notes)})" if notes else ""
        return (
            f"Mức dự đoán hiện tại chưa an toàn{reason_text}. "
            f"Mục tiêu tối thiểu: đạt {required_for_pass:.2f} điểm cuối kỳ trở lên để qua môn."
        )

    def _build_final_exam_roadmap(
        self,
        attendance_score: float,
        midterm_avg: float,
        predicted_total: float,
        required_for_pass: Optional[float],
    ) -> List[Dict[str, str]]:
        target_final = required_for_pass if required_for_pass is not None else 9.0
        weakness_focus = "nên tăng tốc" if predicted_total < 5.5 else "duy trì và tối ưu"

        return [
            {
                "week": "Tuần 1",
                "focus": "Chẩn đoán lỗ hổng kiến thức",
                "actions": "Tổng hợp 3 chủ đề yếu nhất, mỗi chủ đề làm tối thiểu 20 câu có đáp án giải thích.",
                "target": "Đạt >=60% độ đúng cho mỗi chủ đề.",
            },
            {
                "week": "Tuần 2",
                "focus": f"Ôn tập có trọng tâm ({weakness_focus})",
                "actions": "Học theo chu kỳ 90 phút/ngày, 5 ngày/tuần; mỗi buổi gồm 60 phút lý thuyết + 30 phút bài tập vận dụng.",
                "target": "Điểm trung bình đề luyện tập >=7.0.",
            },
            {
                "week": "Tuần 3",
                "focus": "Đề tổng hợp và sửa lỗi",
                "actions": "Làm ít nhất 3 đề mô phỏng điều kiện thi thật, sau mỗi đề viết lại danh sách lỗi sai và cách tránh lặp lại.",
                "target": "Mỗi đề đạt >=6.5 và giảm lỗi lặp lại <20%.",
            },
            {
                "week": "Tuần 4",
                "focus": "Nước rút trước kỳ thi",
                "actions": "Ôn công thức/chú ý nhanh, ngủ đủ 7-8 giờ, giữ lịch học ổn định; nếu có thể tham gia 1 buổi giải đáp với giảng viên/Trợ giảng.",
                "target": f"Sẵn sàng để đạt >= {target_final:.2f} điểm cuối kỳ.",
            },
        ]

    def _get_career_scores_raw(self, student: Student) -> Dict[str, float]:
        rows = (
            self.db.query(Grade, Enrollment, CourseSection)
            .join(Enrollment, Grade.enrollment_id == Enrollment.id)
            .join(CourseSection, Enrollment.section_id == CourseSection.id)
            .filter(Grade.student_id == student.id)
            .all()
        )
        scores: Dict[str, float] = {}
        for grade, _, section in rows:
            if not section or not section.course:
                continue
            code = section.course.code
            score = grade.total_score_10
            if not code or score is None:
                continue
            score_f = float(score)
            if code not in scores or score_f > scores[code]:
                scores[code] = score_f
        return scores

    def _career_feature_row(self, pd_module, np_module, row_data: Dict[str, Any]) -> Dict[str, float]:
        stats: Dict[str, float] = {}
        for feature_name, subject_list in self.FEATURE_MAP.items():
            valid_scores: List[float] = []
            valid_weights: List[float] = []
            for code in subject_list:
                val = pd_module.to_numeric(row_data.get(code, 0), errors="coerce")
                if pd_module.notna(val) and float(val) > 0:
                    valid_scores.append(float(val))
                    valid_weights.append(float(self.WEIGHT_MAP.get(code, 1.0)))

            if valid_scores:
                stats[feature_name] = float(np_module.average(valid_scores, weights=valid_weights))
                stats[f"STD_{feature_name}"] = float(np_module.std(valid_scores))
            else:
                stats[feature_name] = 0.0
                stats[f"STD_{feature_name}"] = 0.0
        return stats

    def _core_credit_stats(self, student_id: int) -> Tuple[float, float]:
        rows = (
            self.db.query(Grade, Enrollment, CourseSection)
            .join(Enrollment, Grade.enrollment_id == Enrollment.id)
            .join(CourseSection, Enrollment.section_id == CourseSection.id)
            .filter(Grade.student_id == student_id)
            .all()
        )

        failed = 0.0
        total = 0.0
        for grade, _, section in rows:
            course = section.course if section else None
            if not course or not (course.code or "").upper().startswith("FIT"):
                continue
            credits = float(course.credits or 0)
            total += credits
            is_failed = (grade.is_passed is False) or (
                grade.total_score_10 is not None and float(grade.total_score_10) < 4.0
            )
            if is_failed:
                failed += credits
        return failed, total

    def _count_failed_core_courses(self, student_id: int) -> int:
        rows = (
            self.db.query(Grade, Enrollment, CourseSection)
            .join(Enrollment, Grade.enrollment_id == Enrollment.id)
            .join(CourseSection, Enrollment.section_id == CourseSection.id)
            .filter(Grade.student_id == student_id)
            .all()
        )
        count = 0
        for grade, _, section in rows:
            course = section.course if section else None
            if not course or not (course.code or "").upper().startswith("FIT"):
                continue
            is_failed = (grade.is_passed is False) or (
                grade.total_score_10 is not None and float(grade.total_score_10) < 4.0
            )
            if is_failed:
                count += 1
        return count

    def _risk_recommendation(self, features: Dict[str, Any], prob: float, threshold: float) -> str:
        if prob < threshold:
            return "An toàn. Tiếp tục duy trì phong độ hiện tại."

        reasons = []
        if features.get("GPA_Accum", 10) < 6.0:
            reasons.append("GPA tích lũy thấp")
        if features.get("Core_Fail_Rate", 0) > 0.15:
            reasons.append("tỷ lệ trượt môn chuyên ngành cao")
        if features.get("Delta_GPA", 0) < -0.5:
            reasons.append("điểm số đang giảm mạnh")

        reason_text = f" ({'; '.join(reasons)})" if reasons else ""
        return f"Cần can thiệp sớm. Xác suất rủi ro {prob * 100:.1f}%{reason_text}."

    def _subject_recommendation(self, data: Dict[str, Any], prob: float, threshold: float) -> str:
        if prob < threshold:
            return "An toàn. Tiếp tục duy trì tiến độ học tập."

        m1 = float(data.get("Midterm_Score_1", 0) or 0)
        m2 = float(data.get("Midterm_Score_2", 0) or 0)
        attendance = float(data.get("Attendance_Score", 0) or 0)
        in_progress = (m1 * 0.6 + m2 * 0.4) if m2 > 0 else m1

        reasons = []
        if in_progress < 5.0:
            reasons.append(f"điểm thành phần thấp ({in_progress:.1f})")
        if attendance < 7.0:
            reasons.append("chuyên cần chưa tốt")

        reason_text = f" ({'; '.join(reasons)})" if reasons else ""
        return f"Cần bổ sung ôn tập ngay. Xác suất trượt môn {prob * 100:.1f}%{reason_text}."

    def _career_analysis(self, stats: Dict[str, float], ranked: List[Tuple[str, float]]) -> str:
        top_major, top_prob = ranked[0]
        top_key = self.LABEL_TO_KEY.get(top_major)
        top_score = stats.get(top_key, 0.0) if top_key else 0.0

        msg = f"Chuyên ngành phù hợp nhất: {top_major} (tin cậy {top_prob * 100:.1f}%)."
        non_zero = [stats[k] for k in self.FEATURE_MAP.keys() if stats.get(k, 0) > 0]
        if not non_zero:
            return "Không đủ dữ liệu điểm để phân tích hướng chuyên ngành."

        spread = max(non_zero) - min(non_zero) if len(non_zero) > 1 else 0.0
        if spread < 1.0:
            return msg + " Năng lực khá đồng đều, có thể cân nhắc nhiều hướng liên quan."
        return msg + f" Thế mạnh nổi bật nằm ở nhóm điểm quy đổi {top_score:.2f}."