# -*- coding: utf-8 -*-
"""Mô hình học sâu (mạng nơ-ron nhiều lớp - MLP) cho phát hiện dấu hiệu lừa đảo.

- Đầu vào: cùng đặc trưng TF-IDF từ + ký tự như mô hình Logistic Regression.
- Kiến trúc: Dense(64, ReLU) -> Dropout(0.3) -> Dense(32, ReLU) -> Dropout(0.2)
  -> Dense(1, sigmoid).
- Huấn luyện bằng TensorFlow/Keras, cân bằng hai lớp, dừng sớm theo val_loss.
- Lưu mô hình: models/deep_model.weights.h5 và models/deep_vectorizer.joblib.
"""

import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

import joblib
import numpy as np

from scam_detector import build_features

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models"
DEEP_WEIGHTS_PATH = MODEL_DIR / "deep_model.weights.h5"
DEEP_VECTORIZER_PATH = MODEL_DIR / "deep_vectorizer.joblib"

HIDDEN_UNITS = (64, 32)
DROPOUT = (0.3, 0.2)
LEARNING_RATE = 1e-3
EPOCHS = 100
BATCH_SIZE = 16
VALIDATION_SIZE = 0.15
RANDOM_SEED = 42


def _as_list(texts):
    if isinstance(texts, (str, bytes)):
        return [texts]
    return list(texts)


class DeepScamDetector:
    """Mạng nơ-ron MLP trên đặc trưng TF-IDF, có giao diện giống Pipeline scikit-learn."""

    def __init__(self, vectorizer=None, model=None):
        self.vectorizer = vectorizer
        self.model = model

    @staticmethod
    def _build_keras_model(input_dim, compile_model=True):
        import tensorflow as tf

        tf.keras.utils.set_random_seed(RANDOM_SEED)
        inputs = tf.keras.Input(shape=(input_dim,), name="tfidf")
        x = tf.keras.layers.Dense(HIDDEN_UNITS[0], activation="relu", name="hidden_1")(inputs)
        x = tf.keras.layers.Dropout(DROPOUT[0])(x)
        x = tf.keras.layers.Dense(HIDDEN_UNITS[1], activation="relu", name="hidden_2")(x)
        x = tf.keras.layers.Dropout(DROPOUT[1])(x)
        outputs = tf.keras.layers.Dense(1, activation="sigmoid", name="scam_prob")(x)
        model = tf.keras.Model(inputs, outputs, name="scam_mlp")
        if compile_model:
            model.compile(
                optimizer=tf.keras.optimizers.Adam(LEARNING_RATE),
                loss="binary_crossentropy",
                metrics=["accuracy"],
            )
        return model

    def _to_dense(self, texts):
        return self.vectorizer.transform(texts).toarray().astype("float32")

    def fit(self, texts, labels, verbose=0):
        import tensorflow as tf
        from sklearn.model_selection import train_test_split
        from sklearn.utils.class_weight import compute_class_weight

        texts = [str(t) for t in _as_list(texts)]
        y = np.asarray(labels).astype("float32")
        self.vectorizer = build_features()
        X = self.vectorizer.fit_transform(texts).toarray().astype("float32")
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=VALIDATION_SIZE, random_state=RANDOM_SEED, stratify=y
        )
        classes = np.unique(y_train)
        weights = compute_class_weight("balanced", classes=classes, y=y_train)
        class_weight = {int(c): float(w) for c, w in zip(classes, weights)}
        self.model = self._build_keras_model(X.shape[1])
        early = tf.keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=12, restore_best_weights=True
        )
        self.model.fit(
            X_train,
            y_train,
            validation_data=(X_val, y_val),
            epochs=EPOCHS,
            batch_size=BATCH_SIZE,
            class_weight=class_weight,
            verbose=verbose,
            callbacks=[early],
        )
        return self

    def predict_proba(self, texts):
        items = _as_list(texts)
        X = self._to_dense(items)
        proba = self.model.predict(X, verbose=0).ravel()
        proba = np.clip(proba, 0.0, 1.0)
        return np.column_stack([1.0 - proba, proba])

    def predict(self, texts):
        return (self.predict_proba(texts)[:, 1] >= 0.5).astype(int)


class EnsembleScamDetector:
    """Trung bình xác suất của hai mô hình cục bộ: Logistic Regression + MLP."""

    def __init__(self, baseline, deep):
        self.baseline = baseline
        self.deep = deep

    def predict_proba(self, texts):
        items = _as_list(texts)
        p_base = self.baseline.predict_proba(items)[:, 1]
        p_deep = self.deep.predict_proba(items)[:, 1]
        proba = np.clip((p_base + p_deep) / 2.0, 0.0, 1.0)
        return np.column_stack([1.0 - proba, proba])

    def predict(self, texts):
        return (self.predict_proba(texts)[:, 1] >= 0.5).astype(int)


def save_deep_model(detector, model_dir=MODEL_DIR):
    model_dir = Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    weights_path = model_dir / DEEP_WEIGHTS_PATH.name
    vectorizer_path = model_dir / DEEP_VECTORIZER_PATH.name
    lean = DeepScamDetector._build_keras_model(len(detector.model.get_weights()[0]), compile_model=False)
    lean.set_weights(detector.model.get_weights())
    lean.save_weights(weights_path)
    joblib.dump(detector.vectorizer, vectorizer_path)
    legacy = model_dir / "deep_model.keras"
    if legacy.exists():
        legacy.unlink()
    return weights_path


def load_deep_model(model_dir=MODEL_DIR):
    model_dir = Path(model_dir)
    weights_path = model_dir / DEEP_WEIGHTS_PATH.name
    vectorizer_path = model_dir / DEEP_VECTORIZER_PATH.name
    if not weights_path.is_file() or not vectorizer_path.is_file():
        raise FileNotFoundError(
            f"Chưa có mô hình học sâu tại {model_dir}. Hãy chạy: python train.py"
        )
    vectorizer = joblib.load(vectorizer_path)
    input_dim = vectorizer.transform(["x"]).shape[1]
    model = DeepScamDetector._build_keras_model(input_dim, compile_model=False)
    model.load_weights(weights_path)
    return DeepScamDetector(vectorizer=vectorizer, model=model)
